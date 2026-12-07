import re

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Order, generate_order_number

NUMBER_PATTERN = re.compile(r'^GN-\d{6}-[A-Z2-9]{6}$')


class OrderNumberTests(TestCase):
    def setUp(self):
        self.buyer = get_user_model().objects.create_user(
            username='numbered', email='numbered@example.com', password='secret123',
        )

    def make_order(self, **extra):
        return Order.objects.create(
            buyer=self.buyer,
            delivery_address='Kampala Road',
            delivery_district='Kampala',
            **extra,
        )

    def test_new_order_gets_a_well_formed_number(self):
        order = self.make_order()
        self.assertRegex(order.order_number, NUMBER_PATTERN)

    def test_every_order_number_is_unique(self):
        numbers = {self.make_order().order_number for _ in range(30)}
        self.assertEqual(len(numbers), 30)

    def test_number_never_changes_after_first_save(self):
        order = self.make_order()
        original = order.order_number
        order.status = 'paid'
        order.save(update_fields=['status', 'updated_at'])
        order.save()
        order.refresh_from_db()
        self.assertEqual(order.order_number, original)

    def test_generated_number_avoids_confusing_characters(self):
        for _ in range(200):
            self.assertNotRegex(generate_order_number().split('-')[-1], r'[01OI]')

    def test_buyer_sees_the_number_on_their_orders_page(self):
        order = self.make_order()
        self.client.force_login(self.buyer)
        response = self.client.get(reverse('orders:order-list'))
        self.assertContains(response, order.order_number)
        response = self.client.get(reverse('orders:order-detail', kwargs={'pk': order.pk}))
        self.assertContains(response, order.order_number)
