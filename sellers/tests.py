from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.models import BulkQuoteRequest, Category, Product
from reviews.models import Review
from .models import SellerProfile, SupportTicket


class SellerSupportWorkflowTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(
            username='moderator',
            password='test-password',
            role='admin',
            is_staff=True,
        )
        self.seller_user = user_model.objects.create_user(
            username='seller',
            password='test-password',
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
        self.category = Category.objects.create(name='Plants', slug='plants')
        self.product = Product.objects.create(
            seller=self.seller,
            category=self.category,
            name='Neem Seedling',
            slug='neem-seedling',
            description='Healthy neem seedling.',
            status=Product.STATUS_ACTIVE,
        )

    def test_seller_can_manage_only_own_quote_requests(self):
        quote = BulkQuoteRequest.objects.create(
            product=self.product,
            full_name='Buyer One',
            phone='0700000001',
            quantity=100,
            delivery_district='Kampala',
        )
        self.client.force_login(self.seller_user)

        response = self.client.post(
            reverse('sellers:quote-action', kwargs={'pk': quote.pk, 'action': 'contacted'})
        )

        self.assertRedirects(response, reverse('sellers:quote-requests'))
        quote.refresh_from_db()
        self.assertEqual(quote.status, BulkQuoteRequest.STATUS_CONTACTED)

        other_user = get_user_model().objects.create_user(
            username='another-seller',
            password='test-password',
            role='seller',
        )
        SellerProfile.objects.create(
            user=other_user,
            shop_name='Other Nursery',
            slug='other-nursery',
            district='Jinja',
            phone='0700000002',
            email='other@example.com',
        )
        self.client.force_login(other_user)
        response = self.client.post(
            reverse('sellers:quote-action', kwargs={'pk': quote.pk, 'action': 'closed'})
        )
        self.assertEqual(response.status_code, 404)
        quote.refresh_from_db()
        self.assertEqual(quote.status, BulkQuoteRequest.STATUS_CONTACTED)

    def test_public_quote_form_persists_request_and_sends_seller_notification(self):
        response = self.client.post(
            reverse('catalog:quote-request', kwargs={'slug': self.product.slug}),
            {
                'full_name': 'Buyer One',
                'phone': '0700000001',
                'email': 'buyer@example.com',
                'quantity': '100',
                'delivery_district': 'Kampala',
                'message': 'Please provide a delivery estimate.',
            },
        )

        self.assertRedirects(
            response,
            reverse('catalog:product-detail', kwargs={'slug': self.product.slug}),
        )
        quote = BulkQuoteRequest.objects.get(product=self.product)
        self.assertEqual(quote.full_name, 'Buyer One')
        self.assertEqual(quote.status, BulkQuoteRequest.STATUS_NEW)
        self.assertTrue(
            self.seller.notifications.filter(
                kind='bulk_quote',
                related_object_id=quote.pk,
            ).exists()
        )

    def test_staff_can_resolve_ticket_with_resolution(self):
        ticket = SupportTicket.objects.create(
            seller=self.seller,
            created_by=self.seller_user,
            customer_name='Buyer One',
            subject='Delivery issue',
            message='The package arrived late.',
        )
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                'sellers:admin-ticket-action',
                kwargs={'pk': ticket.pk, 'action': 'resolve'},
            ),
            {'resolution': 'Refund issued.'},
        )

        self.assertRedirects(response, reverse('sellers:admin-tickets'))
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, SupportTicket.STATUS_RESOLVED)
        self.assertEqual(ticket.resolution, 'Refund issued.')

    def test_staff_moderation_controls_public_review_visibility(self):
        buyer = get_user_model().objects.create_user(
            username='buyer',
            password='test-password',
        )
        review = Review.objects.create(
            buyer=buyer,
            product=self.product,
            seller=self.seller,
            rating=5,
            title='Excellent plant',
            comment='Arrived in great condition.',
        )
        self.client.force_login(self.admin)

        public_url = reverse('reviews:product-reviews', kwargs={'product_id': self.product.pk})
        response = self.client.get(public_url)
        self.assertNotContains(response, 'Arrived in great condition.')

        response = self.client.post(
            reverse(
                'sellers:admin-review-action',
                kwargs={'pk': review.pk, 'action': 'approve'},
            )
        )

        self.assertRedirects(response, reverse('sellers:admin-reviews'))
        review.refresh_from_db()
        self.assertEqual(review.moderation_status, Review.MODERATION_APPROVED)
        self.assertContains(self.client.get(public_url), 'Arrived in great condition.')

    def test_non_staff_cannot_access_admin_moderation(self):
        self.client.force_login(self.seller_user)
        response = self.client.get(reverse('sellers:admin-reviews'))
        self.assertEqual(response.status_code, 302)

    def test_staff_management_pages_render(self):
        self.client.force_login(self.admin)
        for route_name in (
            'sellers:admin-dashboard',
            'sellers:admin-quotes',
            'sellers:admin-tickets',
            'sellers:admin-reviews',
        ):
            with self.subTest(route=route_name):
                self.assertEqual(self.client.get(reverse(route_name)).status_code, 200)
