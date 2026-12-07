"""
Replaces the drawn placeholder photos from seed_demo with real, freely licensed photos.

    python manage.py fetch_demo_photos                 # search Wikimedia Commons
    python manage.py fetch_demo_photos --folder demo_photos   # use your own photos first
    python manage.py fetch_demo_photos --force         # also replace photos you uploaded

Your own photos: put files named after the product slug in a folder, for example
demo_photos/peace-lily-spathiphyllum.jpg (jpg, jpeg or png). They are used before any download.

Downloaded photos come from Wikimedia Commons (free licences). Most need credit to the
photographer, so the author and licence of every photo are written to media/photo_credits.txt.
Mention that file or add the credits to your slides. Please LOOK at each result: an automatic
search can pick a photo that is not ideal. Replace any you dislike from the seller's Edit product page.
"""
import html
import re
from pathlib import Path

import requests
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from catalog.models import Product, ProductImage

API = 'https://commons.wikimedia.org/w/api.php'
HEADERS = {'User-Agent': 'GreenNestUniversityProject/1.0 (student project; greennest@mail.com)'}

# product slug -> search words for Wikimedia Commons
SEARCH_TERMS = {
    'peace-lily-spathiphyllum': 'Spathiphyllum plant pot',
    'snake-plant-sansevieria': 'Sansevieria trifasciata plant',
    'aloe-vera': 'Aloe vera plant',
    'hass-avocado-grafted-seedling': 'Persea americana avocado tree nursery',
    'apple-mango-grafted-seedling': 'Mangifera indica mango sapling',
    'bougainvillea-potted': 'Bougainvillea flowers',
    'red-rose-potted': 'red rose flower',
    'grevillea-seedlings': 'Grevillea robusta silky oak tree',
    'tomato-seeds-roma-vf': 'Roma tomatoes',
    'sukuma-wiki-kale-seeds': 'collard greens kale plant garden',
    'ceramic-plant-pot-10-inch': 'terracotta flower pot plant',
    'organic-compost-manure-25-kg': 'compost soil garden',
}

# Skip results whose file title contains any of these (museum objects, book scans, fungus photos...).
BLOCKED_WORDS = (
    'museum', 'porcelain', 'factory', 'book', 'illustration', 'drawing', 'engraving', 'plate',
    'herbarium', 'fungus', 'microscop', 'in water', '(18', '(19', 'painting', 'diagram', 'map',
)


def clean(text):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', text or ''))).strip()


def find_commons_photo(term):
    """Return (image_bytes, title, author, licence, page_url) for the best match, or None."""
    params = {
        'action': 'query', 'format': 'json', 'generator': 'search',
        'gsrnamespace': 6, 'gsrsearch': f'{term} filetype:bitmap', 'gsrlimit': 15,
        'prop': 'imageinfo', 'iiprop': 'url|extmetadata|mime|size', 'iiurlwidth': 900,
    }
    response = requests.get(API, params=params, headers=HEADERS, timeout=30)
    response.raise_for_status()
    pages = (response.json().get('query') or {}).get('pages') or {}
    for page in sorted(pages.values(), key=lambda p: p.get('index', 0)):
        info = (page.get('imageinfo') or [{}])[0]
        if info.get('mime') != 'image/jpeg' or not info.get('thumburl'):
            continue
        if any(word in page.get('title', '').lower() for word in BLOCKED_WORDS):
            continue
        if info.get('width', 0) < 700 or info.get('height', 0) < 500:
            continue
        meta = info.get('extmetadata') or {}
        licence = clean(meta.get('LicenseShortName', {}).get('value'))
        author = clean(meta.get('Artist', {}).get('value')) or 'Unknown author'
        if len(author) > 80:
            author = author[:77] + '...'
        image = requests.get(info['thumburl'], headers=HEADERS, timeout=60)
        if image.status_code != 200 or not image.content:
            continue
        return image.content, page.get('title', ''), author, licence, info.get('descriptionurl', '')
    return None


class Command(BaseCommand):
    help = 'Replace placeholder product photos with real, freely licensed ones.'

    def add_arguments(self, parser):
        parser.add_argument('--folder', help='Folder with your own photos named <product-slug>.jpg')
        parser.add_argument('--force', action='store_true', help='Also replace photos that are not placeholders')
        parser.add_argument('--only', help='Comma-separated product slugs to redo, e.g. aloe-vera,red-rose-potted')

    def handle(self, *args, **options):
        folder = Path(options['folder']) if options.get('folder') else None
        credits = []
        replaced = 0
        only = {s.strip() for s in (options.get('only') or '').split(',') if s.strip()}

        for slug, term in SEARCH_TERMS.items():
            if only and slug not in only:
                continue
            product = Product.objects.filter(slug=slug).first()
            if product is None:
                continue
            image = product.images.filter(is_primary=True).first() or product.images.first()
            is_placeholder = image is not None and image.alt_text == product.name
            if image is not None and not is_placeholder and not options['force'] and not only:
                self.stdout.write(f'  kept (already has a real photo): {product.name}')
                continue

            data, credit = None, None
            if folder:
                for ext in ('jpg', 'jpeg', 'png'):
                    candidate = folder / f'{slug}.{ext}'
                    if candidate.exists():
                        data = candidate.read_bytes()
                        credit = f'{product.name}: your own photo ({candidate.name})'
                        break
            if data is None:
                try:
                    found = find_commons_photo(term)
                except requests.RequestException as exc:
                    self.stdout.write(self.style.WARNING(f'  could not reach Wikimedia for {product.name}: {exc}'))
                    continue
                if found is None:
                    self.stdout.write(self.style.WARNING(f'  no suitable photo found for {product.name}'))
                    continue
                data, title, author, licence, url = found
                credit = f'{product.name}: "{title}" by {author}, {licence}. {url}'

            if image is None:
                image = ProductImage(product=product, is_primary=True, order=0)
            elif image.image:
                image.image.storage.delete(image.image.name)
            image.alt_text = f'{product.name} (photo)'
            image.image.save(f'{slug}.jpg', ContentFile(data), save=False)
            image.save()
            replaced += 1
            credits.append(credit)
            self.stdout.write(self.style.SUCCESS(f'  photo set: {credit}'))

        if credits:
            path = Path(settings.MEDIA_ROOT) / 'photo_credits.txt'
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('a', encoding='utf-8') as handle:
                handle.write('\n'.join(credits) + '\n')
            self.stdout.write(f'\nCredits saved to {path}')
        self.stdout.write(self.style.SUCCESS(f'\nDone: {replaced} photo(s) replaced. Open the shop and check each one.'))
