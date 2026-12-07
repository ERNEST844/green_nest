from decimal import Decimal

from django.conf import settings

from catalog.models import Variant


class Cart:
    """
    Session cart. The session only remembers {variant_id: quantity}.
    Prices, names and availability are always read live from the database,
    so a seller's price change or an admin pausing a product is reflected at once.
    """

    def __init__(self, request):
        self.session = request.session
        # Don't write to the session just because someone looked at the site.
        self.cart = self.session.get(settings.CART_SESSION_ID, {})

    # ---- internal helpers -------------------------------------------------
    @staticmethod
    def _quantity(data):
        try:
            return max(int(data.get('quantity', 0)), 0)
        except (TypeError, ValueError, AttributeError):
            return 0

    def save(self):
        self.session[settings.CART_SESSION_ID] = self.cart
        self.session.modified = True

    def _live_variants(self):
        ids = [int(key) for key in self.cart.keys() if str(key).isdigit()]
        variants = Variant.objects.select_related('product__seller').filter(id__in=ids)
        return {str(v.id): v for v in variants}

    # ---- changing the cart ------------------------------------------------
    def add(self, variant, qty=1, override=False):
        variant_id = str(variant.id)
        current = self._quantity(self.cart.get(variant_id, {}))
        new_qty = qty if override else current + qty
        if new_qty <= 0:
            self.cart.pop(variant_id, None)
        else:
            self.cart[variant_id] = {'quantity': new_qty}
        self.save()

    def update(self, variant, qty):
        self.add(variant, qty, override=True)

    def remove(self, variant):
        if str(variant.id) in self.cart:
            del self.cart[str(variant.id)]
            self.save()

    def quantity_of(self, variant):
        return self._quantity(self.cart.get(str(variant.id), {}))

    def prune(self):
        """
        Drop anything that can no longer be bought (variant deleted, product
        paused or unapproved, seller suspended). Returns a list of names removed.
        """
        live = self._live_variants()
        removed = []
        for key in list(self.cart.keys()):
            variant = live.get(str(key))
            if variant is None:
                removed.append('an item that is no longer available')
                del self.cart[key]
            elif not variant.product.is_purchasable:
                removed.append(f'{variant.product.name} - {variant.name}')
                del self.cart[key]
            elif self._quantity(self.cart[key]) <= 0:
                del self.cart[key]
        if removed:
            self.save()
        return removed

    # ---- reading the cart -------------------------------------------------
    def __iter__(self):
        live = self._live_variants()
        for key, data in self.cart.items():
            variant = live.get(str(key))
            qty = self._quantity(data)
            if variant is None or qty <= 0:
                continue
            price = variant.price
            yield {
                'variant': variant,
                'quantity': qty,
                'price': price,
                'subtotal': price * qty,
                'seller_id': variant.product.seller_id,
            }

    def __len__(self):
        # Cheap (no database): runs on every page for the navbar badge.
        return sum(self._quantity(data) for data in self.cart.values())

    def get_total(self):
        return sum((item['subtotal'] for item in self), Decimal('0'))

    def get_by_seller(self):
        by_seller = {}
        for item in self:
            by_seller.setdefault(item['seller_id'], []).append(item)
        return by_seller

    def clear(self):
        self.cart = {}
        self.session.pop(settings.CART_SESSION_ID, None)
        self.session.modified = True
