from django.db import transaction
from django.db.models import F

from catalog.models import Variant

from .models import Order
from .notifications import notify_sellers_of_cancelled_order

# Stock is only deducted once an order is paid (or confirmed as cash on delivery).
STOCK_DEDUCTED_STATUSES = ('paid', 'processing')


def can_buyer_cancel(order):
    """
    A buyer may cancel until a seller starts working on any item.
    Unpaid orders can always be cancelled.
    """
    if order.status == 'pending':
        return True
    if order.status in STOCK_DEDUCTED_STATUSES:
        return not order.items.exclude(item_status='pending').exists()
    return False


@transaction.atomic
def cancel_order_by_buyer(order_id, user):
    """
    Cancel an order for its buyer and put the stock back if it had been deducted.
    Returns (ok, message).
    """
    order = Order.objects.select_for_update().select_related('payment').get(pk=order_id, buyer=user)

    if not can_buyer_cancel(order):
        if order.status == 'cancelled':
            return False, f'Order {order.order_number} is already cancelled.'
        return False, (
            f'Order {order.order_number} can no longer be cancelled because a seller has already started on it. '
            'Please open a support ticket if there is a problem.'
        )

    was_paid_online = False
    payment = getattr(order, 'payment', None)
    if payment is not None and payment.status == 'successful' and payment.method != 'cash_on_delivery':
        was_paid_online = True

    if order.status in STOCK_DEDUCTED_STATUSES:
        for item in order.items.all():
            if item.variant_id and item.quantity > 0:
                Variant.objects.filter(pk=item.variant_id).update(
                    stock_qty=F('stock_qty') + item.quantity
                )

    was_confirmed = order.status in STOCK_DEDUCTED_STATUSES
    order.status = 'cancelled'
    if was_paid_online:
        refund_note = (
            f'REFUND DUE: UGX {order.total:,.0f} to {payment.get_method_display()} '
            f'{payment.phone_number or "(no phone on record)"}'
        )
        order.notes = '\n'.join(filter(None, [order.notes, refund_note]))
        order.save(update_fields=['status', 'notes', 'updated_at'])
    else:
        order.save(update_fields=['status', 'updated_at'])

    if was_confirmed:
        notify_sellers_of_cancelled_order(order)

    if was_paid_online:
        return True, (
            f'Order {order.order_number} cancelled. Your payment of UGX {order.total:,.0f} will be refunded by our team.'
        )
    return True, f'Order {order.order_number} cancelled.'
