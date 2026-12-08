from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from catalog.models import Variant
from .cart import Cart

MAX_PER_LINE = 99


def _get_variant(request):
    """Fetch the variant named in the POST, or 404 if the id is missing/garbage."""
    try:
        variant_id = int(request.POST.get('variant_id', ''))
    except (TypeError, ValueError):
        variant_id = 0
    return get_object_or_404(Variant.objects.select_related('product__seller'), id=variant_id)


def _get_quantity(request):
    """Whole number of at least 1, or None if the input is not usable."""
    try:
        qty = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        return None
    return qty if qty >= 1 else None


def cart_detail_view(request):
    cart = Cart(request)
    removed = cart.prune()
    if removed:
        messages.warning(
            request,
            'Removed from your cart because it is no longer available: ' + ', '.join(removed) + '.',
        )
    return render(request, 'cart/cart.html', {'cart': cart})


@require_POST
def cart_add_view(request):
    cart = Cart(request)
    variant = _get_variant(request)
    qty = _get_quantity(request)

    if not variant.product.is_purchasable:
        messages.error(request, 'Sorry, that product is not available right now.')
        return redirect('catalog:product-list')
    if qty is None:
        messages.error(request, 'Please enter a quantity of 1 or more.')
        return redirect('catalog:product-detail', slug=variant.product.slug)

    wanted = cart.quantity_of(variant) + qty
    if wanted > variant.stock_qty:
        messages.error(
            request,
            f'Only {variant.stock_qty} of "{variant.product.name} - {variant.name}" in stock '
            f'(you already have {cart.quantity_of(variant)} in your cart).',
        )
        return redirect('catalog:product-detail', slug=variant.product.slug)
    if wanted > MAX_PER_LINE:
        messages.error(request, f'You can order at most {MAX_PER_LINE} of one item at a time. For more, request a bulk quote.')
        return redirect('catalog:product-detail', slug=variant.product.slug)

    cart.add(variant=variant, qty=qty)
    messages.success(request, f'Added "{variant.product.name} - {variant.name}" to your cart.')
    return redirect('cart:cart-detail')


@require_POST
def cart_update_view(request):
    cart = Cart(request)
    variant = _get_variant(request)
    qty = _get_quantity(request)

    if qty is None:
        messages.error(request, 'Please enter a quantity of 1 or more, or use the bin icon to remove the item.')
        return redirect('cart:cart-detail')
    if qty > variant.stock_qty:
        messages.error(request, f'Only {variant.stock_qty} of "{variant.name}" in stock.')
        return redirect('cart:cart-detail')
    if qty > MAX_PER_LINE:
        messages.error(request, f'You can order at most {MAX_PER_LINE} of one item at a time.')
        return redirect('cart:cart-detail')

    cart.update(variant=variant, qty=qty)
    return redirect('cart:cart-detail')


@require_POST
def cart_remove_view(request):
    cart = Cart(request)
    variant = _get_variant(request)
    cart.remove(variant)
    return redirect('cart:cart-detail')


@require_POST
def cart_clear_view(request):
    Cart(request).clear()
    messages.info(request, 'Your cart is now empty.')
    return redirect('cart:cart-detail')
