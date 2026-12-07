from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from cart.cart import Cart
from catalog.models import Variant
from .models import Order, OrderItem, UNCONFIRMED_ORDER_STATUSES
from .forms import CheckoutForm
from .services import can_buyer_cancel, cancel_order_by_buyer
from django.views.decorators.http import require_POST
from delivery.models import DeliveryZone

# The order a seller moves an item through. Items only ever move forward.
ITEM_FLOW = ['pending', 'accepted', 'preparing', 'dispatched', 'delivered']


def sync_order_status(order):
    """
    Recalculate the overall order status from its items.
    Called only when an item's status changes (not on every page view), and
    it never touches unpaid, cancelled or refunded orders.
    """
    if order.status in ('pending', 'cancelled', 'refunded'):
        return order

    statuses = set(order.items.values_list('item_status', flat=True))
    if not statuses:
        return order

    if statuses == {'delivered'}:
        new_status = 'delivered'
    elif statuses <= {'dispatched', 'delivered'}:
        new_status = 'dispatched'
    elif statuses - {'pending'}:
        new_status = 'processing'
    else:
        new_status = order.status

    if new_status != order.status:
        order.status = new_status
        order.save(update_fields=['status', 'updated_at'])
    return order


def _checkout_error(request, form, cart):
    return render(request, 'orders/checkout.html', {
        'form': form,
        'cart': cart,
        'zones': DeliveryZone.objects.filter(is_active=True),
    })


@login_required
def checkout_view(request):
    cart = Cart(request)
    removed = cart.prune()
    if removed:
        messages.warning(
            request,
            'Removed from your cart because it is no longer available: ' + ', '.join(removed) + '.',
        )

    if len(cart) == 0:
        messages.warning(request, 'Your cart is empty.')
        return redirect('catalog:product-list')

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                cart_items = list(cart)
                # Lock the variants and re-read everything from the database:
                # price, stock and whether the product can still be bought.
                variants = Variant.objects.select_for_update(of=('self',)).select_related(
                    'product__seller'
                ).filter(pk__in=[item['variant'].pk for item in cart_items]).in_bulk()

                lines = []
                subtotal = Decimal('0')
                for item in cart_items:
                    variant = variants.get(item['variant'].pk)
                    quantity = item['quantity']
                    if variant is None or not variant.product.is_purchasable:
                        messages.error(request, 'An item in your cart is no longer available. Please review your cart.')
                        return _checkout_error(request, form, cart)
                    if quantity <= 0 or variant.stock_qty < quantity:
                        messages.error(
                            request,
                            f'{variant.name}: only {variant.stock_qty} item(s) remain in stock.',
                        )
                        return _checkout_error(request, form, cart)
                    lines.append((variant, quantity))
                    subtotal += variant.price * quantity

                zone = form.cleaned_data.get('delivery_zone')
                delivery_fee = zone.fee if zone else Decimal('0')
                total = subtotal + delivery_fee

                # The order has no name/phone/method columns, so keep them in the notes
                # where the seller can see them.
                method = 'Pickup from seller' if form.cleaned_data.get('fulfillment_method') == 'pickup' else 'Delivery'
                notes = '\n'.join(filter(None, [
                    f"Recipient: {form.cleaned_data['full_name']} - Phone: {form.cleaned_data['phone']}",
                    f'Fulfillment: {method}',
                    form.cleaned_data.get('notes', '').strip(),
                ]))

                order = Order.objects.create(
                    buyer=request.user,
                    status='pending',
                    delivery_address=form.cleaned_data['delivery_address'],
                    delivery_district=form.cleaned_data['delivery_district'],
                    delivery_zone=zone,
                    delivery_fee=delivery_fee,
                    subtotal=subtotal,
                    total=total,
                    notes=notes,
                )

                for variant, quantity in lines:
                    OrderItem.objects.create(
                        order=order,
                        seller=variant.product.seller,
                        variant=variant,
                        product_name=variant.product.name,
                        variant_name=variant.name,
                        unit_price=variant.price,
                        quantity=quantity,
                        item_status='pending',
                    )

                cart.clear()
                return redirect(f'/payments/initiate/?order_id={order.id}')
    else:
        initial_data = {
            'full_name': request.user.get_full_name() or request.user.username,
            'phone': getattr(request.user, 'phone', ''),
            'delivery_district': getattr(request.user, 'district', ''),
        }
        form = CheckoutForm(initial=initial_data)

    zones = DeliveryZone.objects.filter(is_active=True)
    return render(request, 'orders/checkout.html', {
        'form': form,
        'cart': cart,
        'zones': zones,
    })


@login_required
def order_list_view(request):
    orders = Order.objects.filter(buyer=request.user).prefetch_related('items').order_by('-created_at')
    return render(request, 'orders/order_list.html', {'orders': orders})


@login_required
def order_detail_view(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related('items', 'payment'), pk=pk)
    # Allow buyer, or seller of any item, or admin
    is_buyer = order.buyer == request.user
    is_seller = order.items.filter(seller__user=request.user).exists()
    is_admin = request.user.is_staff or getattr(request.user, 'is_platform_admin', False)

    if not (is_buyer or is_seller or is_admin):
        messages.error(request, 'Permission denied.')
        return redirect('orders:order-list')

    # A seller who is neither the buyer nor an admin only sees their own part of the order.
    seller_only_view = is_seller and not (is_buyer or is_admin)
    if seller_only_view:
        items = list(order.items.filter(seller__user=request.user))
        visible_notes = '\n'.join(
            line for line in order.notes.splitlines() if not line.startswith('REFUND DUE')
        )
    else:
        items = list(order.items.all())
        visible_notes = order.notes

    return render(request, 'orders/order_detail.html', {
        'order': order,
        'items': items,
        'items_subtotal': sum(item.subtotal for item in items),
        'visible_notes': visible_notes,
        'seller_only_view': seller_only_view,
        'can_cancel': is_buyer and can_buyer_cancel(order),
    })


@login_required
@require_POST
def cancel_order_view(request, pk):
    get_object_or_404(Order, pk=pk, buyer=request.user)
    ok, message = cancel_order_by_buyer(pk, request.user)
    (messages.success if ok else messages.error)(request, message)
    return redirect('orders:order-detail', pk=pk)


@login_required
def seller_orders_view(request):
    if not hasattr(request.user, 'seller_profile'):
        messages.error(request, 'You need a seller profile to view seller orders.')
        return redirect('sellers:seller-register')

    seller = request.user.seller_profile
    items = OrderItem.objects.filter(seller=seller).exclude(
        order__status__in=UNCONFIRMED_ORDER_STATUSES
    ).select_related('order', 'variant').order_by('-order__created_at')
    return render(request, 'orders/seller_orders.html', {
        'items': items,
        'item_status_choices': OrderItem.ITEM_STATUS,
    })


@login_required
def seller_update_item_status_view(request, pk):
    item = get_object_or_404(OrderItem.objects.select_related('order'), pk=pk, seller__user=request.user)
    if request.method == 'POST':
        new_status = request.POST.get('item_status')
        order = item.order

        if order.status in ('pending', 'cancelled', 'refunded'):
            messages.error(
                request,
                f'Order {order.order_number} is not paid or confirmed, so its items cannot be processed yet.',
            )
        elif new_status not in ITEM_FLOW:
            messages.error(request, 'Unknown status.')
        elif ITEM_FLOW.index(new_status) <= ITEM_FLOW.index(item.item_status):
            messages.error(request, 'An item can only move forward (for example Accepted, then Preparing, then Dispatched).')
        else:
            item.item_status = new_status
            item.save(update_fields=['item_status'])
            sync_order_status(order)
            messages.success(request, f'Status for item "{item.product_name}" updated to {item.get_item_status_display()}.')
    return redirect('orders:seller-orders')


@login_required
def admin_orders_view(request):
    if not (request.user.is_staff or getattr(request.user, 'is_platform_admin', False)):
        messages.error(request, 'Admin access required.')
        return redirect('catalog:home')
    orders = Order.objects.all().prefetch_related('items').order_by('-created_at')
    return render(request, 'orders/admin_orders.html', {'orders': orders})
