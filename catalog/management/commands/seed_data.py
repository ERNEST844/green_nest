from django.core.management.base import BaseCommand
from django.utils.text import slugify
from catalog.models import Category
from delivery.models import DeliveryZone


CATEGORIES = [
    # (name, parent_name_or_None, icon, order)
    ('Indoor Plants', None, 'bi-house-fill', 1),
    ('Foliage Plants', 'Indoor Plants', 'bi-tree-fill', 0),
    ('Succulents', 'Indoor Plants', 'bi-flower1', 0),
    ('Air-Purifying Plants', 'Indoor Plants', 'bi-wind', 0),
    ('Office Plants', 'Indoor Plants', 'bi-briefcase-fill', 0),

    ('Outdoor Plants', None, 'bi-tree', 2),
    ('Ornamental Plants', 'Outdoor Plants', 'bi-flower2', 0),
    ('Hedges & Shrubs', 'Outdoor Plants', 'bi-circle-fill', 0),
    ('Lawn Grass', 'Outdoor Plants', 'bi-grid-fill', 0),

    ('Flowers', None, 'bi-flower3', 3),
    ('Potted Flowers', 'Flowers', 'bi-flower1', 0),
    ('Cut Flowers', 'Flowers', 'bi-scissors', 0),
    ('Bouquets', 'Flowers', 'bi-gift', 0),
    ('Event Flowers', 'Flowers', 'bi-calendar-event', 0),

    ('Fruit Plants', None, 'bi-apple', 4),
    ('Grafted Fruit Trees', 'Fruit Plants', 'bi-tree-fill', 0),
    ('Berries & Vines', 'Fruit Plants', 'bi-circle', 0),

    ('Tree Seedlings', None, 'bi-tree', 5),
    ('Timber Trees', 'Tree Seedlings', 'bi-tree-fill', 0),
    ('Shade Trees', 'Tree Seedlings', 'bi-sun', 0),
    ('Agroforestry Seedlings', 'Tree Seedlings', 'bi-diagram-3', 0),

    ('Seeds', None, 'bi-dot', 6),
    ('Vegetable Seeds', 'Seeds', 'bi-capsule', 0),
    ('Flower Seeds', 'Seeds', 'bi-flower2', 0),
    ('Fruit Seeds', 'Seeds', 'bi-apple', 0),
    ('Tree Seeds', 'Seeds', 'bi-tree', 0),

    ('Extras', None, 'bi-bag-fill', 7),
    ('Pots & Containers', 'Extras', 'bi-box', 0),
    ('Soil & Manure', 'Extras', 'bi-layers', 0),
    ('Garden Tools', 'Extras', 'bi-tools', 0),
]

DELIVERY_ZONES = [
    # (name, region, districts_csv, fee_ugx, max_days)
    ('Kampala City', 'central', 'Kampala', 5000, 1),
    ('Central Region', 'central',
     'Wakiso,Mukono,Mpigi,Butebo,Kalangala,Kiboga,Luwero,Mityana,Mubende,Nakaseke,Nakasongola,Rakai,Ssembabule,Buikwe,Bukomansimbi,Buvuma,Gomba,Kalungu,Kyankwanzi,Lwengo,Lyantonde,Masaka,Kayunga',
     10000, 2),
    ('Eastern Region', 'eastern',
     'Jinja,Mbale,Tororo,Busia,Iganga,Kamuli,Bugiri,Mayuge,Namayingo,Luuka,Buyende,Kaliro,Kibuku,Kumi,Ngora,Bukedea,Pallisa,Butebo,Sironko,Manafwa,Budaka,Bududa,Bulambuli,Kapchorwa,Kween,Bukwo,Soroti,Serere,Amuria,Katakwi,Kaberamaido,Dokolo',
     20000, 3),
    ('Western Region', 'western',
     'Mbarara,Fort Portal,Kasese,Bushenyi,Ishaka,Hoima,Masindi,Kyenjojo,Kamwenge,Kibale,Kibaale,Kiryandongo,Kagadi,Kakumiro,Rubanda,Rukiga,Kanungu,Rukungiri,Mitooma,Rubirizi,Sheema,Buhweju,Ibanda,Isingiro,Kiruhura,Ntungamo,Buliisa,Pakwach',
     20000, 3),
    ('Northern Region', 'northern',
     'Gulu,Lira,Arua,Soroti,Kitgum,Pader,Agago,Amolatar,Alebtong,Apac,Kole,Kwania,Oyam,Otuke,Abim,Amudat,Kaabong,Kotido,Moroto,Nakapiripirit,Napak,Nabilatuk,Koboko,Maracha,Moyo,Nebbi,Zombo,Adjumani,Amuru,Lamwo,Nwoya,Omoro',
     25000, 4),
]


class Command(BaseCommand):
    help = 'Seeds the database with Green Nest categories, subcategories, and Uganda delivery zones.'

    def handle(self, *args, **kwargs):
        self.stdout.write('Seeding categories…')
        parent_map = {}

        for name, parent_name, icon, order in CATEGORIES:
            parent = parent_map.get(parent_name) if parent_name else None
            slug = slugify(name)
            # Ensure uniqueness
            base = slug
            counter = 1
            while Category.objects.filter(slug=slug).exclude(name=name).exists():
                slug = f"{base}-{counter}"
                counter += 1
            cat, created = Category.objects.update_or_create(
                name=name,
                defaults={'slug': slug, 'parent': parent, 'icon': icon, 'order': order},
            )
            parent_map[name] = cat
            status = 'created' if created else 'updated'
            self.stdout.write(f'  {status}: {name}')

        self.stdout.write('Seeding delivery zones…')
        for name, region, districts, fee, max_days in DELIVERY_ZONES:
            zone, created = DeliveryZone.objects.update_or_create(
                name=name,
                defaults={
                    'region': region,
                    'districts': districts,
                    'fee': fee,
                    'max_days': max_days,
                    'is_active': True,
                },
            )
            status = 'created' if created else 'updated'
            self.stdout.write(f'  {status}: {name} (UGX {fee:,})')

        self.stdout.write(self.style.SUCCESS(
            f'\nDone! {len(CATEGORIES)} categories and {len(DELIVERY_ZONES)} delivery zones ready.'
        ))
