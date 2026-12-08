from xml.sax.saxutils import escape

from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET

from .models import Category, Product

# (url name, how often it changes, importance from 0.0 to 1.0)
STATIC_PAGES = [
    ('catalog:home', 'daily', '1.0'),
    ('catalog:product-list', 'daily', '0.9'),
    ('guides:list', 'weekly', '0.7'),
    ('guides:calendar', 'weekly', '0.7'),
    ('catalog:about', 'monthly', '0.6'),
    ('catalog:contact', 'monthly', '0.6'),
    ('catalog:faq', 'monthly', '0.6'),
    ('catalog:sitemap', 'monthly', '0.3'),
]


@require_GET
def sitemap_xml(request):
    """A machine-readable list of the public pages, so search engines can find them."""
    entries = [(reverse(name), freq, priority) for name, freq, priority in STATIC_PAGES]
    for category in Category.objects.all():
        entries.append((reverse('catalog:category-products', kwargs={'slug': category.slug}), 'weekly', '0.7'))
    for product in Product.objects.public():
        entries.append((reverse('catalog:product-detail', kwargs={'slug': product.slug}), 'weekly', '0.8'))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path, freq, priority in entries:
        lines.append(
            f'<url><loc>{escape(request.build_absolute_uri(path))}</loc>'
            f'<changefreq>{freq}</changefreq><priority>{priority}</priority></url>'
        )
    lines.append('</urlset>')
    return HttpResponse('\n'.join(lines), content_type='application/xml')


@require_GET
def robots_txt(request):
    body = '\n'.join([
        'User-agent: *',
        'Disallow: /admin/',
        'Disallow: /accounts/',
        'Disallow: /cart/',
        'Disallow: /orders/',
        'Disallow: /payments/',
        'Disallow: /sellers/',
        '',
        f"Sitemap: {request.build_absolute_uri(reverse('catalog:sitemap-xml'))}",
        '',
    ])
    return HttpResponse(body, content_type='text/plain')


def sitemap_page(request):
    """The visitor-friendly site map: the structure of the whole website on one page."""
    top_level = Category.objects.filter(parent__isnull=True).prefetch_related('children')
    return render(request, 'catalog/sitemap.html', {'top_level_categories': top_level})
