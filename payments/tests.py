from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.models import Product, Variant
from orders.models import Order, OrderItem
from sellers.models import SellerProfile

from .models import PaymentRecord
from .services import InsufficientStockError, mark_payment_success


class PaymentStockTests(TestCase):
    def setUp(self):
        self.buyer = buyer = get_user_model().objects.create_user(
            username='buyer',
            email='buyer@example.com',
            password='secret123',
        )
        seller_user = get_user_model().objects.create_user(
            username='seller',
            email='seller@example.com',
            password='secret123',
            role='seller',
        )
        seller = SellerProfile.objects.create(
            user=seller_user,
            shop_name='Green Corner',
            slug='green-corner',
            district='Kampala',
            phone='0700000000',
            email='green@example.com',
            verified=True,
        )
        product = Product.objects.create(
            seller=seller,
            name='Stock Test Plant',
            slug='stock-test-plant',
            description='A test plant.',
            status=Product.STATUS_ACTIVE,
        )
        self.variant = Variant.objects.create(
            product=product,
            name='One pot',
            price=1000,
            stock_qty=10,
        )
        self.order = Order.objects.create(
            buyer=buyer,
            status='pending',
            delivery_address='Kampala Road',
            delivery_district='Kampala',
            subtotal=3000,
            total=3000,
        )
        OrderItem.objects.create(
            order=self.order,
            seller=seller,
            variant=self.variant,
            product_name=product.name,
            variant_name=self.variant.name,
            unit_price=self.variant.price,
            quantity=3,
        )
        self.payment = PaymentRecord.objects.create(
            order=self.order,
            method=PaymentRecord.METHOD_MOMO,
            amount=self.order.total,
            gateway_reference='momo-test-reference',
        )

    def test_successful_payment_reduces_stock_once(self):
        self.assertTrue(mark_payment_success(self.payment.pk))
        self.assertFalse(mark_payment_success(self.payment.pk))

        self.variant.refresh_from_db()
        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.variant.stock_qty, 7)
        self.assertEqual(self.payment.status, PaymentRecord.STATUS_SUCCESS)
        self.assertEqual(self.order.status, 'paid')

    def test_insufficient_stock_does_not_mark_payment_success(self):
        Variant.objects.filter(pk=self.variant.pk).update(stock_qty=2)

        with self.assertRaises(InsufficientStockError):
            mark_payment_success(self.payment.pk)

        self.variant.refresh_from_db()
        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.variant.stock_qty, 2)
        self.assertEqual(self.payment.status, PaymentRecord.STATUS_PENDING)
        self.assertEqual(self.order.status, 'pending')

    @patch('payments.views.mtn_momo.check_payment_status', return_value={'status': 'SUCCESSFUL'})
    def test_mtn_success_status_deducts_stock(self, check_payment_status):
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse('payments:status'),
            {'order_id': self.order.pk},
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn('/payments/success/', response['Location'])
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_qty, 7)
        check_payment_status.assert_called_once_with('momo-test-reference')

    @patch(
        'payments.views.airtel_money.check_payment_status',
        return_value={'data': {'transaction': {'status': 'TS'}}},
    )
    def test_airtel_success_status_deducts_stock(self, check_payment_status):
        self.payment.method = PaymentRecord.METHOD_AIRTEL
        self.payment.gateway_reference = 'airtel-test-reference'
        self.payment.save(update_fields=['method', 'gateway_reference', 'updated_at'])
        self.client.force_login(self.buyer)

        response = self.client.get(
            reverse('payments:status'),
            {'order_id': self.order.pk},
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn('/payments/success/', response['Location'])
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_qty, 7)
        check_payment_status.assert_called_once_with('airtel-test-reference')

    def test_payment_pages_require_login(self):
        for name in ('payments:initiate', 'payments:status', 'payments:success', 'payments:failed'):
            response = self.client.get(reverse(name), {'order_id': self.order.pk})
            self.assertEqual(response.status_code, 302, name)
            self.assertIn('/accounts/login/', response['Location'], name)

    def test_buyer_cannot_open_someone_elses_payment(self):
        other = get_user_model().objects.create_user(
            username='other', email='other@example.com', password='secret123',
        )
        self.client.force_login(other)
        for name in ('payments:initiate', 'payments:status', 'payments:success', 'payments:failed'):
            response = self.client.get(reverse(name), {'order_id': self.order.pk})
            self.assertEqual(response.status_code, 404, name)

    def test_paid_order_cannot_be_paid_again(self):
        self.assertTrue(mark_payment_success(self.payment.pk))
        self.client.force_login(self.buyer)

        response = self.client.post(reverse('payments:initiate'), {
            'order_id': self.order.pk,
            'method': PaymentRecord.METHOD_COD,
        })

        self.assertEqual(response.status_code, 302)
        self.variant.refresh_from_db()
        self.payment.refresh_from_db()
        self.assertEqual(self.variant.stock_qty, 7)
        self.assertEqual(self.payment.status, PaymentRecord.STATUS_SUCCESS)