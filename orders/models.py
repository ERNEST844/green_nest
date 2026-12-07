import secrets

from django.db import models
from django.conf import settings
from django.utils import timezone

# Orders in these states are not real, active orders for a seller yet (or any more).
UNCONFIRMED_ORDER_STATUSES = ('pending', 'cancelled', 'refunded')

# No 0, O, 1 or I so a number read out over the phone can't be misheard.
ORDER_NUMBER_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'


def generate_order_number(when=None):
    """
    A short, unique, hard-to-guess reference such as GN-261207-7K3QX9
    (GN = Green Nest, then the date as YYMMDD, then 6 random characters).
    """
    when = when or timezone.now()
    suffix = ''.join(secrets.choice(ORDER_NUMBER_ALPHABET) for _ in range(6))
    return f"GN-{timezone.localtime(when):%y%m%d}-{suffix}"


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Payment'),
        ('paid', 'Paid'),
        ('processing', 'Processing'),
        ('dispatched', 'Dispatched'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    ]
    # Shown to buyers, sellers and admins and quoted in payment prompts. Set automatically on first save.
    order_number = models.CharField(max_length=20, unique=True, editable=False, blank=True)
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='orders')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    delivery_address = models.TextField()
    delivery_district = models.CharField(max_length=100)
    delivery_zone = models.ForeignKey('delivery.DeliveryZone', on_delete=models.SET_NULL, null=True, blank=True)
    delivery_fee = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    subtotal = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.order_number:
            number = generate_order_number()
            while Order.objects.filter(order_number=number).exists():
                number = generate_order_number()
            self.order_number = number
            update_fields = kwargs.get('update_fields')
            if update_fields is not None:
                kwargs['update_fields'] = set(update_fields) | {'order_number'}
        super().save(*args, **kwargs)

    def __str__(self): return f"Order {self.order_number} by {self.buyer}"

class OrderItem(models.Model):
    ITEM_STATUS = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted by Seller'),
        ('preparing', 'Preparing'),
        ('dispatched', 'Dispatched'),
        ('delivered', 'Delivered'),
    ]
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    seller = models.ForeignKey('sellers.SellerProfile', on_delete=models.SET_NULL, null=True, related_name='order_items')
    variant = models.ForeignKey('catalog.Variant', on_delete=models.SET_NULL, null=True, related_name='order_items')
    product_name = models.CharField(max_length=200)
    variant_name = models.CharField(max_length=100)
    unit_price = models.DecimalField(max_digits=12, decimal_places=0)
    quantity = models.IntegerField()
    item_status = models.CharField(max_length=20, choices=ITEM_STATUS, default='pending')
    
    @property
    def subtotal(self):
        # Blank rows (e.g. the admin "add order" form) have no price or quantity yet.
        if self.unit_price is None or self.quantity is None:
            return 0
        return self.unit_price * self.quantity
