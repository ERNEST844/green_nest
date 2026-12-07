from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from catalog.models import Product, Variant
from sellers.models import SellerProfile
from delivery.models import DeliveryZone
from .models import Order, OrderItem


class OrderStatusSyncTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='buyer1',
            email='buyer1@example.com',
            password='secret123',
        )
        self.seller_user = get_user_model().objects.create_user(
            username='seller1',
            email='seller1@example.com',
            password='secret123',
            role='seller',
        )
        self.seller = SellerProfile.objects.create(
            user=self.seller_user,
            shop_name='Green Corner',
            slug='green-corner',
            district='Kampala',
            phone='0700000000',
            email='green@example.com',
            verified=True,
        )
        self.product = Product.objects.create(
            seller=self.seller,
            name='Flower test 1',
            slug='flower-test-1',
            description='Sample product',
            status='active',
        )
        self.variant = Variant.objects.create(
            product=self.product,
            name='small pot',
            price=50000,
            stock_qty=10,
        )
        self.order = Order.objects.create(
            buyer=self.user,
            status='paid',
            delivery_address='Kasan gati Total',
            delivery_district='Kampala',
            subtotal=100000,
            total=105000,
        )
        self.item = OrderItem.objects.create(
            order=self.order,
            seller=self.seller,
            variant=self.variant,
            product_name='Flower test 1',
            variant_name='small pot',
            unit_price=50000,
            quantity=2,
            item_status='dispatched',
        )

    def test_order_status_syncs_to_dispatched_when_item_is_dispatched(self):
        from .views import sync_order_status
        sync_order_status(self.order)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'dispatched')

    def test_checkout_does_not_reduce_stock_before_payment(self):
        zone = DeliveryZone.objects.create(
            name='Kampala',
            region='central',
            districts='Kampala',
            fee=5000,
        )
        self.client.force_login(self.user)
        session = self.client.session
        session['cart'] = {
            str(self.variant.pk): {
                'quantity': 3,
                'price': str(self.variant.price),
                'seller_id': self.seller.pk,
            }
        }
        session.save()

        response = self.client.post(reverse('orders:checkout'), {
            'full_name': 'Buyer One',
            'phone': '0700000001',
            'delivery_address': 'Kampala Road',
            'delivery_district': 'Kampala',
            'delivery_zone': zone.pk,
            'fulfillment_method': 'delivery',
        })

        self.assertEqual(response.status_code, 302)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_qty, 10)
        created_order = Order.objects.exclude(pk=self.order.pk).get()
        self.assertEqual(created_order.items.get().quantity, 3)
