from django.urls import path
from . import views, static_pages, seo

app_name = 'catalog'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('about/', static_pages.about_view, name='about'),
    path('contact/', static_pages.contact_view, name='contact'),
    path('faq/', static_pages.faq_view, name='faq'),
    path('sitemap/', seo.sitemap_page, name='sitemap'),
    path('sitemap.xml', seo.sitemap_xml, name='sitemap-xml'),
    path('robots.txt', seo.robots_txt, name='robots'),
    path('products/', views.product_list_view, name='product-list'),
    path('category/<slug:slug>/', views.category_view, name='category-products'),
    path('products/<slug:slug>/', views.product_detail_view, name='product-detail'),
    path('my-products/', views.seller_product_list_view, name='my-products'),
    path('my-products/add/', views.seller_product_create_view, name='product-add'),
    path('my-products/<slug:slug>/edit/', views.seller_product_update_view, name='product-edit'),
    path('my-products/<slug:slug>/delete/', views.seller_product_delete_view, name='product-delete'),
    path('products/<slug:slug>/quote/', views.product_quote_request_view, name='quote-request'),
]
