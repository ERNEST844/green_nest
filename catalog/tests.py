from io import BytesIO
import tempfile

from PIL import Image as PillowImage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test.utils import override_settings
from django.urls import reverse
from django.contrib.auth import get_user_model

from sellers.models import SellerProfile
from .models import Product, Category, ProductImage, Variant


class ProductApprovalStatusTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='seller1',
            email='seller1@example.com',
            password='secret123',
            role='seller',
        )
        self.seller = SellerProfile.objects.create(
            user=self.user,
            shop_name='Green Corner',
            slug='green-corner',
            district='Kampala',
            phone='0700000000',
            email='green@example.com',
            verified=True,
        )
        self.category = Category.objects.create(name='Indoor Plants', slug='indoor-plants')
        self.product = Product.objects.create(
            seller=self.seller,
            category=self.category,
            name='Monstera Plant',
            slug='monstera-plant',
            description='A healthy indoor plant.',
            status=Product.STATUS_ACTIVE,
        )
        self.variant = Variant.objects.create(
            product=self.product,
            name='Standard pot',
            price=1000,
            stock_qty=5,
        )

        temporary_media = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_media.cleanup)
        media_override = override_settings(MEDIA_ROOT=temporary_media.name)
        media_override.enable()
        self.addCleanup(media_override.disable)

    def test_seller_product_list_marks_approved_products_as_approved(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('catalog:my-products'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Approved')

    def _image_upload(self, name):
        image = PillowImage.new('RGB', (2, 2), color='green')
        content = BytesIO()
        image.save(content, format='PNG')
        return SimpleUploadedFile(name, content.getvalue(), content_type='image/png')

    def _edit_product(self, **extra_data):
        data = {
            'name': self.product.name,
            'category': str(self.category.pk),
            'description': 'A healthy indoor plant.',
            'use_type': 'both',
            'status': Product.STATUS_ACTIVE,
            'ships_within_days': '3',
            'min_bulk_qty': '50',
            'germination_rate': '',
            'packing_date': '',
            'expiry_date': '',
            'plant_age_months': '',
            'plant_height_cm': '',
            'variants-TOTAL_FORMS': '2',
            'variants-INITIAL_FORMS': '1',
            'variants-MIN_NUM_FORMS': '1',
            'variants-MAX_NUM_FORMS': '1000',
            'variants-0-id': str(self.variant.pk),
            'variants-0-product': str(self.product.pk),
            'variants-0-name': self.variant.name,
            'variants-0-price': '1000',
            'variants-0-bulk_price': '',
            'variants-0-stock_qty': '5',
            'variants-1-product': str(self.product.pk),
            'variants-1-name': '',
            'variants-1-price': '',
            'variants-1-bulk_price': '',
            'variants-1-stock_qty': '0',
        }
        data.update(extra_data)
        self.client.force_login(self.user)
        return self.client.post(
            reverse('catalog:product-edit', kwargs={'slug': self.product.slug}),
            data,
        )

    def test_non_price_product_edit_keeps_approval(self):
        response = self._edit_product(description='Updated plant description.')

        self.assertRedirects(response, reverse('catalog:my-products'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.status, Product.STATUS_ACTIVE)

    def test_price_change_sends_product_for_approval(self):
        response = self._edit_product(**{'variants-0-price': '1500'})

        self.assertRedirects(response, reverse('catalog:my-products'))
        self.product.refresh_from_db()
        self.variant.refresh_from_db()
        self.assertEqual(self.product.status, Product.STATUS_PENDING)
        self.assertEqual(self.variant.price, 1500)

    def test_replacing_product_image_sends_product_for_approval(self):
        image = ProductImage.objects.create(
            product=self.product,
            image=self._image_upload('original.png'),
            is_primary=True,
        )

        response = self._edit_product(**{f'replace_image_{image.pk}': self._image_upload('replacement.png')})

        self.assertRedirects(response, reverse('catalog:my-products'))
        self.product.refresh_from_db()
        image.refresh_from_db()
        self.assertEqual(self.product.status, Product.STATUS_PENDING)
        self.assertTrue(image.image.name.endswith('replacement.png'))

    def test_removing_product_image_sends_product_for_approval(self):
        image = ProductImage.objects.create(
            product=self.product,
            image=self._image_upload('original.png'),
            is_primary=True,
        )

        response = self._edit_product(**{f'delete_image_{image.pk}': 'on'})

        self.assertRedirects(response, reverse('catalog:my-products'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.status, Product.STATUS_PENDING)
        self.assertFalse(self.product.images.exists())

    def test_adding_product_image_sends_product_for_approval(self):
        response = self._edit_product(images=self._image_upload('new.png'))

        self.assertRedirects(response, reverse('catalog:my-products'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.status, Product.STATUS_PENDING)
        self.assertTrue(self.product.images.filter(is_primary=True).exists())

    def test_outdoor_category_includes_active_products_marked_outdoor(self):
        flowers = Category.objects.create(name='Flowers', slug='flowers')
        outdoor = Category.objects.create(name='Outdoor Plants', slug='outdoor-plants')
        self.product.category = flowers
        self.product.use_type = 'outdoor'
        self.product.save(update_fields=['category', 'use_type'])

        response = self.client.get(
            reverse('catalog:category-products', kwargs={'slug': outdoor.slug})
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)

    def test_product_detail_shows_variant_stock_count(self):
        response = self.client.get(
            reverse('catalog:product-detail', kwargs={'slug': self.product.slug})
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '5 left in stock')


class CategoryImageTests(TestCase):
    def test_root_categories_have_real_default_images(self):
        category = Category.objects.create(
            name='Indoor Plants',
            slug='indoor-plants',
            description='Indoor plant category',
        )

        self.assertTrue(
            category.default_image_url.startswith('http') or
            category.default_image_url.startswith('/media/')
        )
