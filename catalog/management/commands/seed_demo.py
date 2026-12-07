"""
Fills a fresh database with demo data so the whole site can be shown to a lecturer.

    python manage.py seed_demo

Safe to run more than once: it only adds what is missing.
All product photos it makes are PLACEHOLDERS drawn with Pillow. Replace them with real
photos from the seller's "Edit product" page before presenting.
"""
import random
import textwrap
from datetime import timedelta
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from decouple import config

from catalog.models import BulkQuoteRequest, Category, Product, ProductImage, Variant
from delivery.models import DeliveryZone, PickupPoint
from guides.models import CareGuide, PlantingCalendar
from orders.models import Order, OrderItem
from orders.notifications import notify_sellers_of_new_order
from payments.models import PaymentRecord
from reviews.models import Review
from sellers.models import SellerProfile, SupportTicket

DEMO_PASSWORD = config('DEMO_PASSWORD', default='')

SELLERS = [
    {
        'username': 'greenleaf_seller',
        'shop_name': 'Greenleaf Nursery',
        'slug': 'greenleaf-nursery',
        'district': 'Wakiso',
        'address': 'Entebbe Road, Wakiso',
        'phone': '0772000001',
        'email': 'greenleaf@example.com',
        'bio': 'Family-run nursery growing indoor plants, ornamental plants and grafted fruit trees since 2015.',
    },
    {
        'username': 'mukono_seeds',
        'shop_name': 'Mukono Seeds & Seedlings',
        'slug': 'mukono-seeds-seedlings',
        'district': 'Mukono',
        'address': 'Mukono Town, near the main market',
        'phone': '0772000002',
        'email': 'mukonoseeds@example.com',
        'bio': 'Certified vegetable seeds, agroforestry seedlings and garden supplies for farmers and gardeners.',
    },
]

# (name, category, seller index, use_type, description, details, variants, extra fields)
PRODUCTS = [
    ('Peace Lily (Spathiphyllum)', 'Air-Purifying Plants', 0, 'indoor',
     'A graceful indoor plant with glossy leaves and white blooms. Thrives in shade and helps freshen indoor air.',
     {'Sunlight': 'Low to medium indirect light', 'Watering': 'When the top soil feels dry', 'Soil': 'Rich, well-drained potting mix'},
     [('Small pot', 25000, 20), ('Medium pot', 45000, 12)],
     {'is_perishable': True, 'plant_age_months': 8, 'plant_height_cm': 35, 'featured': True}),
    ('Snake Plant (Sansevieria)', 'Succulents', 0, 'indoor',
     'Almost impossible to kill. Tolerates low light and irregular watering, ideal for offices and bedrooms.',
     {'Sunlight': 'Low to bright light', 'Watering': 'Every 2-3 weeks', 'Soil': 'Sandy, well-drained'},
     [('Small pot', 20000, 25), ('Large pot', 60000, 8)],
     {'is_perishable': True, 'plant_age_months': 10, 'plant_height_cm': 40, 'featured': True}),
    ('Aloe Vera', 'Succulents', 0, 'both',
     'Hardy succulent with soothing gel. Grows well in a sunny window or in the garden.',
     {'Sunlight': 'Full sun to bright light', 'Watering': 'Sparingly', 'Soil': 'Sandy loam'},
     [('Small pot', 15000, 30)],
     {'is_perishable': True, 'plant_age_months': 6, 'plant_height_cm': 25}),
    ('Hass Avocado (Grafted Seedling)', 'Grafted Fruit Trees', 0, 'outdoor',
     'Grafted for early fruiting, usually within 2-3 years. Well suited to the central and western regions.',
     {'Sunlight': 'Full sun', 'Spacing': '8 to 10 metres apart', 'Soil': 'Deep, well-drained loam'},
     [('1 seedling', 15000, 60, 12000)],
     {'is_perishable': True, 'is_grafted': True, 'plant_age_months': 12, 'plant_height_cm': 60,
      'is_bulk_available': True, 'min_bulk_qty': 50, 'featured': True}),
    ('Apple Mango (Grafted Seedling)', 'Grafted Fruit Trees', 0, 'outdoor',
     'Sweet, fibre-free mangoes. Grafted seedlings fruit much earlier than trees grown from seed.',
     {'Sunlight': 'Full sun', 'Spacing': '9 to 10 metres apart'},
     [('1 seedling', 12000, 80, 9500)],
     {'is_perishable': True, 'is_grafted': True, 'plant_age_months': 10, 'plant_height_cm': 55,
      'is_bulk_available': True, 'min_bulk_qty': 50}),
    ('Bougainvillea (Potted)', 'Ornamental Plants', 0, 'outdoor',
     'Colourful, drought-tolerant climber for fences, walls and gardens.',
     {'Sunlight': 'Full sun', 'Watering': 'Lightly, let the soil dry between waterings'},
     [('Medium pot', 18000, 25)],
     {'is_perishable': True, 'plant_age_months': 9, 'plant_height_cm': 50}),
    ('Red Rose (Potted)', 'Potted Flowers', 0, 'outdoor',
     'Fragrant red roses, delivered in a pot ready for your garden or balcony.',
     {'Sunlight': 'At least 6 hours of sun', 'Watering': 'Regularly at the base', 'Soil': 'Rich, well-drained'},
     [('Medium pot', 22000, 15)],
     {'is_perishable': True, 'plant_age_months': 8, 'plant_height_cm': 40, 'featured': True}),
    ('Grevillea Seedlings', 'Agroforestry Seedlings', 1, 'outdoor',
     'Fast-growing shade and timber tree popular with farmers for boundaries and coffee shade.',
     {'Sunlight': 'Full sun', 'Spacing': '4 to 6 metres apart'},
     [('1 seedling', 1500, 2000, 1000)],
     {'is_perishable': True, 'plant_age_months': 4, 'plant_height_cm': 30,
      'is_bulk_available': True, 'min_bulk_qty': 100}),
    ('Tomato Seeds (Roma VF)', 'Vegetable Seeds', 1, 'outdoor',
     'High-yielding, disease-tolerant tomato variety, great for sauces and fresh eating.',
     {'Sunlight': 'Full sun', 'Spacing': '60 cm between plants', 'Season': 'Plant at the start of the rains'},
     [('5 g packet', 5000, 120), ('10 g packet', 9000, 80)],
     {'germination_rate': 85, 'featured': True}),
    ('Sukuma Wiki (Kale) Seeds', 'Vegetable Seeds', 1, 'outdoor',
     'Fast-growing leafy greens that can be harvested for months.',
     {'Sunlight': 'Full sun to partial shade', 'Spacing': '45 cm between plants'},
     [('10 g packet', 3000, 150)],
     {'germination_rate': 90}),
    ('Ceramic Plant Pot (10 inch)', 'Pots & Containers', 1, 'both',
     'Sturdy glazed pot with a drainage hole, suitable for indoor and outdoor plants.',
     {'Material': 'Glazed ceramic', 'Size': '10 inch'},
     [('10 inch', 28000, 40)],
     {}),
    ('Organic Compost Manure (25 kg)', 'Soil & Manure', 1, 'both',
     'Well-rotted organic manure to enrich garden beds and potting mixes.',
     {'Weight': '25 kg bag', 'Use': 'Mix into soil before planting'},
     [('25 kg bag', 18000, 60)],
     {}),
]

GUIDES = [
    ('Caring for a Peace Lily', 'Air-Purifying Plants', 'Peace Lily (Spathiphyllum)',
     'Bright indirect light', 'When the top 2 cm of soil is dry', 'Rich, well-drained potting mix',
     'Keep out of direct afternoon sun. Drooping leaves usually mean it needs water.',
     'Place your peace lily where it gets bright, indirect light. Water when the top of the soil feels dry '
     'and empty the saucer afterwards so the roots never sit in water. Wipe the leaves occasionally to keep '
     'them glossy, and feed lightly once a month while it is growing.'),
    ('Growing Avocado from a Grafted Seedling', 'Grafted Fruit Trees', 'Hass Avocado (Grafted Seedling)',
     'Full sun', 'Water young trees twice a week in dry spells', 'Deep, well-drained loam',
     'Fruit usually appears in 2 to 3 years. Never bury the graft union.',
     'Dig a hole about twice the size of the pot. Plant so the graft union stays above ground, backfill with soil '
     'mixed with manure, and water well. Mulch around the trunk, protect young trees from strong wind, and '
     'water regularly during the first dry season.'),
    ('Starting Vegetables from Seed', 'Vegetable Seeds', 'Tomato Seeds (Roma VF)',
     'Full sun', 'Keep the seedbed evenly moist', 'Fertile loam rich in organic matter',
     'Start in a nursery bed and transplant after 4 to 5 weeks.',
     'Sow seeds thinly in a nursery bed or seed tray, cover lightly with fine soil and keep moist. Transplant '
     'strong seedlings at the start of the rains, spacing them about 60 cm apart. Stake tomatoes early and '
     'water at the base rather than over the leaves.'),
    ('Planting Agroforestry Trees', 'Agroforestry Seedlings', 'Grevillea Seedlings',
     'Full sun', 'Water at planting and during dry spells in the first year', 'Most well-drained soils',
     'Plant at the start of the rainy season for the best survival.',
     'Dig planting holes before the rains, plant seedlings at the same depth they grew in the nursery, and '
     'firm the soil around them. Keep weeds away from young trees and protect them from livestock.'),
]

# region, months, category, recommendation
CALENDAR = [
    ('central', (3, 4, 9, 10), 'Vegetable Seeds',
     'Good months to sow tomatoes, kale and other vegetables with the rains. Use a nursery bed first.'),
    ('central', (3, 4, 10, 11), 'Tree Seedlings',
     'Plant tree seedlings early in the rainy season so roots establish before the dry spell.'),
    ('central', (3, 4, 9, 10), 'Fruit Plants',
     'Plant grafted fruit trees at the start of the rains; mulch and water through the first dry season.'),
    ('central', (1, 2, 12), 'Indoor Plants',
     'In the dry season indoor plants need less light stress. Move them away from hot windows and mist leaves.'),
    ('eastern', (3, 4, 9, 10), 'Vegetable Seeds',
     'Sow vegetables with the onset of the rains; avoid waterlogged fields in heavy-rain weeks.'),
    ('western', (3, 4, 9, 10), 'Tree Seedlings',
     'Plant tree seedlings at the start of either rainy season; highland areas may suit slightly later planting.'),
    ('northern', (4, 5), 'Vegetable Seeds',
     'The main rains start later in the north, so sow once the rains are well established.'),
    ('northern', (4, 5), 'Tree Seedlings',
     'Plant tree seedlings after the first good rains and water them regularly during dry spells.'),
]


def placeholder_image(label, seed):
    """Draw a simple leafy placeholder with the product name on it."""
    from PIL import Image, ImageDraw, ImageFont

    rnd = random.Random(seed)
    width, height = 800, 600
    top = (rnd.randint(25, 55), rnd.randint(95, 125), rnd.randint(65, 90))
    bottom = (rnd.randint(150, 190), rnd.randint(200, 225), rnd.randint(120, 160))
    img = Image.new('RGB', (width, height), top)
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        draw.line([(0, y), (width, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    for _ in range(14):
        cx, cy = rnd.randint(0, width), rnd.randint(0, height)
        rx, ry = rnd.randint(40, 110), rnd.randint(20, 55)
        shade = rnd.randint(110, 200)
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(40, shade, 70))
    try:
        font = ImageFont.load_default(size=46)
    except TypeError:  # older Pillow: no size argument
        font = ImageFont.load_default()
    lines = textwrap.wrap(label, width=20)
    line_h = 58
    y = (height - line_h * len(lines)) // 2
    for line in lines:
        box = draw.textbbox((0, 0), line, font=font)
        x = (width - (box[2] - box[0])) // 2
        draw.text((x + 2, y + 2), line, font=font, fill=(0, 0, 0))
        draw.text((x, y), line, font=font, fill=(255, 255, 255))
        y += line_h
    buffer = BytesIO()
    img.save(buffer, format='JPEG', quality=85)
    return buffer.getvalue()


class Command(BaseCommand):
    help = 'Adds demo users, sellers, products, guides, orders and reviews for presenting the site.'

    @transaction.atomic
    def handle(self, *args, **options):
        if len(DEMO_PASSWORD) < 16:
            raise CommandError('Set a unique DEMO_PASSWORD of at least 16 characters in the environment before seeding demo data.')

        User = get_user_model()
        call_command('seed_data', verbosity=0)
        today = timezone.localdate()

        # ---- users -------------------------------------------------------
        def make_user(username, **extra):
            user, created = User.objects.get_or_create(
                username=username, defaults={'email': f'{username}@example.com', **extra},
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
            return user

        admin = make_user('demo_admin', is_staff=True, is_superuser=True, role='admin', first_name='Demo', last_name='Admin')
        buyer1 = make_user('demo_buyer', role='buyer', first_name='Amina', last_name='Nakato', phone='0770000001', district='Kampala')
        buyer2 = make_user('demo_buyer2', role='buyer', first_name='Peter', last_name='Okello', phone='0770000002', district='Gulu')

        # ---- sellers -----------------------------------------------------
        sellers = []
        for spec in SELLERS:
            user = make_user(spec['username'], role='seller', phone=spec['phone'], district=spec['district'])
            profile, _ = SellerProfile.objects.get_or_create(
                user=user,
                defaults={
                    'shop_name': spec['shop_name'], 'slug': spec['slug'], 'district': spec['district'],
                    'address': spec['address'], 'phone': spec['phone'], 'email': spec['email'],
                    'bio': spec['bio'], 'verified': True, 'commission_agreed_at': timezone.now(),
                    'momo_number': spec['phone'],
                },
            )
            sellers.append(profile)

        # ---- products ----------------------------------------------------
        products = {}
        for index, (name, cat_name, seller_i, use_type, description, details, variants, extra) in enumerate(PRODUCTS):
            category = Category.objects.filter(name=cat_name).first()
            slug = name.lower().replace(' ', '-').replace('(', '').replace(')', '').replace('&', 'and')
            product, created = Product.objects.get_or_create(
                slug=slug,
                defaults={
                    'seller': sellers[seller_i], 'category': category, 'name': name,
                    'description': description, 'details': details, 'use_type': use_type,
                    'status': Product.STATUS_ACTIVE,
                    'packing_date': (today - timedelta(days=30)) if 'germination_rate' in extra else None,
                    'expiry_date': (today + timedelta(days=365)) if 'germination_rate' in extra else None,
                    **extra,
                },
            )
            if created:
                for variant in variants:
                    v_name, price, stock = variant[:3]
                    bulk_price = variant[3] if len(variant) > 3 else None
                    Variant.objects.create(product=product, name=v_name, price=price, stock_qty=stock, bulk_price=bulk_price)
            if not product.images.exists():
                data = placeholder_image(name, seed=index)
                image = ProductImage(product=product, alt_text=name, is_primary=True, order=0)
                image.image.save(f'{slug}.jpg', ContentFile(data), save=False)
                image.save()
            products[name] = product

        # ---- guides and planting calendar ---------------------------------
        for title, cat_name, product_name, light, water, soil, notes, body in GUIDES:
            CareGuide.objects.get_or_create(
                title=title,
                defaults={
                    'category': Category.objects.filter(name=cat_name).first(),
                    'product': products.get(product_name),
                    'light_needs': light, 'water_frequency': water, 'soil_type': soil,
                    'growth_notes': notes, 'body': body,
                },
            )
        for region, months, cat_name, recommendation in CALENDAR:
            category = Category.objects.filter(name=cat_name).first()
            if category is None:
                continue
            for month in months:
                PlantingCalendar.objects.get_or_create(
                    region=region, month=month, category=category,
                    defaults={'recommendation': recommendation},
                )

        # ---- pickup points ------------------------------------------------
        PickupPoint.objects.get_or_create(
            seller=sellers[0], name='Greenleaf Nursery Yard',
            defaults={'address': 'Entebbe Road, Wakiso (opposite the main stage)', 'district': 'Wakiso'},
        )
        PickupPoint.objects.get_or_create(
            seller=sellers[1], name='Mukono Seeds Shop',
            defaults={'address': 'Mukono Town, near the main market', 'district': 'Mukono'},
        )

        # ---- orders, payments and reviews ----------------------------------
        zone = DeliveryZone.objects.filter(name='Kampala City').first()
        if not Order.objects.filter(buyer=buyer1).exists():
            self._make_orders(buyer1, buyer2, zone, products, sellers)

        # ---- a quote request and a support ticket -------------------------
        avocado = products['Hass Avocado (Grafted Seedling)']
        BulkQuoteRequest.objects.get_or_create(
            product=avocado, full_name='Joseph Mugisha', phone='0772123456',
            defaults={'quantity': 200, 'delivery_district': 'Mbarara',
                      'message': 'We are planting a 5-acre orchard and need a quote for 200 seedlings.'},
        )
        SupportTicket.objects.get_or_create(
            subject='Question about commission payouts', seller=sellers[1],
            defaults={'created_by': sellers[1].user, 'customer_name': 'Mukono Seeds',
                      'message': 'When are earnings from delivered orders paid out?'},
        )

        self.stdout.write(self.style.SUCCESS('\nDemo data is ready.'))
        self.stdout.write(f'  Admin:   demo_admin / {DEMO_PASSWORD}')
        self.stdout.write(f'  Sellers: greenleaf_seller, mukono_seeds / {DEMO_PASSWORD}')
        self.stdout.write(f'  Buyers:  demo_buyer, demo_buyer2 / {DEMO_PASSWORD}')
        if any(img.alt_text == img.product.name for img in ProductImage.objects.select_related('product')):
            self.stdout.write('  Some product photos are placeholders: run `python manage.py fetch_demo_photos` or upload real photos.')

    def _make_orders(self, buyer1, buyer2, zone, products, sellers):
        fee = zone.fee if zone else Decimal('0')

        def build(buyer, status, lines, notes='Recipient: demo - Phone: 0770000001'):
            subtotal = sum(variant.price * qty for variant, qty, _ in lines)
            order = Order.objects.create(
                buyer=buyer, status=status, delivery_address='Plot 12, Kampala Road',
                delivery_district='Kampala', delivery_zone=zone, delivery_fee=fee,
                subtotal=subtotal, total=subtotal + fee, notes=notes,
            )
            items = []
            for variant, qty, item_status in lines:
                items.append(OrderItem.objects.create(
                    order=order, seller=variant.product.seller, variant=variant,
                    product_name=variant.product.name, variant_name=variant.name,
                    unit_price=variant.price, quantity=qty, item_status=item_status,
                ))
            return order, items

        lily = products['Peace Lily (Spathiphyllum)'].variants.get(name='Medium pot')
        tomato = products['Tomato Seeds (Roma VF)'].variants.get(name='5 g packet')
        avocado = products['Hass Avocado (Grafted Seedling)'].variants.first()
        rose = products['Red Rose (Potted)'].variants.first()

        # 1. A finished order paid by MTN MoMo, with reviews.
        done, items = build(buyer1, 'delivered', [(lily, 1, 'delivered'), (tomato, 2, 'delivered')])
        PaymentRecord.objects.create(
            order=done, method=PaymentRecord.METHOD_MOMO, amount=done.total,
            status=PaymentRecord.STATUS_SUCCESS, phone_number='0770000001',
            gateway_reference='DEMO-MOMO-0001',
        )
        Review.objects.create(
            buyer=buyer1, product=lily.product, seller=lily.product.seller, order_item=items[0],
            rating=5, title='Healthy and well packed',
            comment='The plant arrived fresh and well wrapped. It is already thriving on my desk.',
            moderation_status=Review.MODERATION_APPROVED,
        )
        Review.objects.create(
            buyer=buyer1, product=tomato.product, seller=tomato.product.seller, order_item=items[1],
            rating=4, title='Good germination',
            comment='Most seeds germinated within a week. Waiting to see the harvest.',
            moderation_status=Review.MODERATION_PENDING,
        )

        # 2. A cash-on-delivery order the seller still has to fulfil.
        cod, _ = build(buyer1, 'processing', [(avocado, 2, 'pending')])
        PaymentRecord.objects.create(
            order=cod, method=PaymentRecord.METHOD_COD, amount=cod.total,
            status=PaymentRecord.STATUS_PENDING,
        )
        notify_sellers_of_new_order(cod)

        # 3. An unpaid order waiting for payment.
        unpaid, _ = build(buyer2, 'pending', [(rose, 1, 'pending')], notes='Recipient: Peter - Phone: 0770000002')
