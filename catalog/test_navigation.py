from django.test import TestCase
from django.urls import reverse


class NavigationAndSeoTests(TestCase):
    def test_shop_page_shows_breadcrumbs_and_marks_shop_active(self):
        response = self.client.get(reverse('catalog:product-list'))
        self.assertContains(response, 'aria-label="Breadcrumb"')
        self.assertContains(response, 'aria-current="page"')
        self.assertEqual(response.context['active_nav'], 'shop')
        labels = [crumb['label'] for crumb in response.context['breadcrumbs']]
        self.assertEqual(labels, ['Home', 'Shop'])

    def test_home_page_has_no_breadcrumb_trail(self):
        response = self.client.get(reverse('catalog:home'))
        self.assertEqual(response.context['breadcrumbs'], [])
        self.assertEqual(response.context['active_nav'], 'home')

    def test_every_page_has_skip_link_and_main_landmark(self):
        response = self.client.get(reverse('catalog:about'))
        self.assertContains(response, 'href="#main"')
        self.assertContains(response, '<main id="main"')

    def test_sitemap_xml_lists_public_pages(self):
        response = self.client.get(reverse('catalog:sitemap-xml'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/xml')
        self.assertContains(response, reverse('catalog:faq'))

    def test_robots_txt_points_to_the_sitemap(self):
        response = self.client.get(reverse('catalog:robots'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sitemap:')
        self.assertContains(response, 'Disallow: /admin/')

    def test_visitor_sitemap_page_loads(self):
        response = self.client.get(reverse('catalog:sitemap'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Site map')

    def test_empty_cart_button_clears_the_cart(self):
        session = self.client.session
        session['cart'] = {'1': {'quantity': 2}}
        session.save()
        response = self.client.post(reverse('cart:cart-clear'))
        self.assertRedirects(response, reverse('cart:cart-detail'))
        self.assertNotIn('cart', self.client.session)

    def test_empty_cart_only_accepts_post(self):
        response = self.client.get(reverse('cart:cart-clear'))
        self.assertEqual(response.status_code, 405)
