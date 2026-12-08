from django.conf import settings
from django.urls import Resolver404, resolve


def site_info(request):
    """Business details used by the footer, About, Contact and FAQ pages.

    Real values come from .env (see .env.example); the defaults are placeholders.
    """
    return {
        'SITE': {
            'name': getattr(settings, 'SITE_NAME', 'Green Nest'),
            'email': getattr(settings, 'CONTACT_EMAIL', ''),
            'phone': getattr(settings, 'CONTACT_PHONE', ''),
            'address': getattr(settings, 'CONTACT_ADDRESS', ''),
            'hours': getattr(settings, 'CONTACT_HOURS', ''),
            'whatsapp': getattr(settings, 'CONTACT_WHATSAPP', ''),
            'facebook': getattr(settings, 'SOCIAL_FACEBOOK_URL', ''),
            'instagram': getattr(settings, 'SOCIAL_INSTAGRAM_URL', ''),
            'x': getattr(settings, 'SOCIAL_X_URL', ''),
            'video_url': getattr(settings, 'HOME_VIDEO_EMBED_URL', ''),
        }
    }


# Friendly names for URL segments. A segment not listed here is title-cased from its slug.
SEGMENT_LABELS = {
    'products': 'Shop',
    'category': 'Shop',
    'my-products': 'My products',
    'faq': 'FAQ',
    'accounts': 'Account',
    'sellers': 'Sellers',
    'history': 'My orders',
    'orders': 'Orders',
    'guides': 'Care guides',
    'calendar': 'Planting calendar',
    'pickup-points': 'Pickup points',
    'checkout': 'Checkout',
    'cart': 'Cart',
    'quote': 'Bulk quote',
    'edit': 'Edit',
    'add': 'Add',
}
# The 'category' segment has no page of its own, so it links to the shop.
SEGMENT_LINKS = {'category': '/products/'}


def navigation(request):
    """
    Tells every page where the visitor is: a breadcrumb trail (Home > Shop > ...)
    and which main menu item is active.
    """
    path = request.path
    segments = [s for s in path.strip('/').split('/') if s]
    first = segments[0] if segments else ''

    if not segments:
        active = 'home'
    elif first in ('products', 'category'):
        active = 'shop'
    elif first == 'orders':
        active = 'orders'
    elif first == 'guides' and len(segments) > 1 and segments[1] == 'calendar':
        active = 'calendar'
    elif first == 'guides':
        active = 'guides'
    elif first == 'about':
        active = 'about'
    else:
        active = ''

    crumbs = []
    if segments and not path.startswith(('/admin', '/static', '/media', '/accounts')):
        crumbs.append({'label': 'Home', 'url': '/'})
        built = ''
        for index, segment in enumerate(segments):
            built += f'/{segment}'
            last = index == len(segments) - 1
            if segment.isdigit():
                label = 'Details'
            else:
                label = SEGMENT_LABELS.get(segment, segment.replace('-', ' ').title())
            url = None
            if not last:
                url = SEGMENT_LINKS.get(segment)
                if url is None:
                    try:
                        resolve(built + '/')
                        url = built + '/'
                    except Resolver404:
                        url = None
            # Skip repeated labels such as Shop > Shop.
            if crumbs and crumbs[-1]['label'] == label:
                continue
            crumbs.append({'label': label, 'url': url})
        crumbs[-1]['url'] = None  # the current page is not a link

    return {'breadcrumbs': crumbs, 'active_nav': active}
