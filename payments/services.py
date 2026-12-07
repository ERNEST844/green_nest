from django.db import transaction
from django.db.models import F

from catalog.models import Variant
from orders.models import Order
from orders.notifications import notify_sellers_of_new_order

from .models import PaymentRecord


class InsufficientStockError(Exception):
    pass


def _deduct_stock(order):
    """Take the ordered quantities out of stock. Must run inside a transaction."""
    items = list(order.items.order_by('variant_id', 'pk'))
    if not items:
        raise InsufficientStockError('The order has no items to fulfill.')

    for item in items:
        if item.variant_id is None or item.quantity <= 0:
            raise InsufficientStockError(f'Invalid stock quantity for {item.product_name}.')

        updated = Variant.objects.filter(
            pk=item.variant_id,
            stock_qty__gte=item.quantity,
        ).update(stock_qty=F('stock_qty') - item.quantity)
        if not updated:
            available = Variant.objects.filter(pk=item.variant_id).values_list(
                'stock_qty', flat=True
            ).first() or 0
            raise InsufficientStockError(
                f'Only {available} item(s) remain for {item.product_name}; '
                f'the order requires {item.quantity}.'
            )


@transaction.atomic
def mark_payment_success(payment_id):
    """Confirm an online (MoMo/Airtel) payment and deduct stock exactly once."""
    payment = PaymentRecord.objects.select_for_update().get(pk=payment_id)
    if payment.status == PaymentRecord.STATUS_SUCCESS:
        return False

    order = Order.objects.select_for_update().get(pk=payment.order_id)
    if order.status != 'pending':
        # Already confirmed some other way (e.g. cash on delivery) or cancelled.
        return False

    _deduct_stock(order)

    payment.status = PaymentRecord.STATUS_SUCCESS
    payment.save(update_fields=['status', 'updated_at'])
    order.status = 'paid'
    order.save(update_fields=['status', 'updated_at'])
    notify_sellers_of_new_order(order)
    return True


@transaction.atomic
def confirm_cash_on_delivery(order_id):
    """Place a cash-on-delivery order: reserve stock exactly once."""
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status != 'pending':
        return False

    _deduct_stock(order)

    order.status = 'processing'
    order.save(update_fields=['status', 'updated_at'])
    notify_sellers_of_new_order(order)
    return True
