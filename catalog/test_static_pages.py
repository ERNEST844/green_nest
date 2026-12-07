from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse


class StaticPagesTests(TestCase):
    def test_about_contact_faq_load(self):
        for name in ('catalog:about', 'catalog:contact', 'catalog:faq'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)

    def test_footer_links_to_company_pages(self):
        response = self.client.get(reverse('catalog:home'))
        for name in ('catalog:about', 'catalog:contact', 'catalog:faq'):
            self.assertContains(response, f'href="{reverse(name)}"')

    def test_footer_has_working_share_links_and_no_placeholder_links(self):
        response = self.client.get(reverse('catalog:home'))
        self.assertContains(response, 'https://wa.me/?text=')
        self.assertNotContains(response, 'href="#"><i class="bi bi-facebook')

    def test_home_page_makes_no_escrow_claim(self):
        response = self.client.get(reverse('catalog:home'))
        self.assertNotContains(response, 'escrow')

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_contact_form_sends_email(self):
        response = self.client.post(reverse('catalog:contact'), {
            'name': 'Amina',
            'email': 'amina@example.com',
            'message': 'Do you deliver to Gulu?',
        })
        self.assertRedirects(response, reverse('catalog:contact'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].reply_to, ['amina@example.com'])
        self.assertIn('Do you deliver to Gulu?', mail.outbox[0].body)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_contact_form_rejects_empty_message(self):
        response = self.client.post(reverse('catalog:contact'), {'name': 'Amina', 'email': 'amina@example.com', 'message': ''})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)
