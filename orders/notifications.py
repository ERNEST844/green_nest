from sellers.models import SellerNotification


def notify_sellers_of_new_order(order):
    """
    Tell every seller in a confirmed order that they have a new order.
    One notification per seller, even if they have several items in it.
    Call this once the order is paid (or confirmed as cash on delivery).
    """
    items_by_seller = {}
    for item in order.items.select_related('seller'):
        if item.seller_id is None:
            continue
        items_by_seller.setdefault(item.seller, []).append(item)

    if not items_by_seller:
        return

    buyer = order.buyer
    buyer_name = (buyer.get_full_name() or buyer.username) if buyer else 'A buyer'

    for seller, items in items_by_seller.items():
        summary = ', '.join(f'{i.quantity} x {i.product_name}' for i in items)
        seller_total = sum(i.subtotal for i in items)
        SellerNotification.objects.create(
            seller=seller,
            kind=SellerNotification.KIND_ORDER,
            title=f'New order {order.order_number}',
            message=f'{buyer_name} ordered {summary} (UGX {seller_total:,.0f}).',
            related_object_id=order.pk,
        )


def notify_sellers_of_cancelled_order(order):
    """Tell each seller in an order that the buyer cancelled it."""
    sellers = {item.seller for item in order.items.select_related('seller') if item.seller_id}
    for seller in sellers:
        SellerNotification.objects.create(
            seller=seller,
            kind=SellerNotification.KIND_ORDER,
            title=f'Order {order.order_number} cancelled',
            message='The buyer cancelled this order before it was processed. No action is needed.',
            related_object_id=order.pk,
        )
