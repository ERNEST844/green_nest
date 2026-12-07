from django.urls import path
from . import views

app_name = 'sellers'

urlpatterns = [
    path('register/', views.seller_register_view, name='seller-register'),
    path('dashboard/', views.seller_dashboard_view, name='dashboard'),
    path('notifications/feed/', views.seller_notifications_feed_view, name='notifications-feed'),
    path('support/', views.support_ticket_view, name='support-ticket'),
    path('quotes/', views.seller_quote_requests_view, name='quote-requests'),
    path('quotes/<int:pk>/<str:action>/', views.quote_request_action_view, name='quote-action'),
    path('edit/', views.seller_profile_edit_view, name='edit'),
    path('admin/', views.admin_dashboard_view, name='admin-dashboard'),
    path('admin/quotes/', views.admin_quote_requests_view, name='admin-quotes'),
    path('admin/tickets/', views.admin_support_tickets_view, name='admin-tickets'),
    path('admin/tickets/<int:pk>/<str:action>/', views.admin_support_ticket_action_view, name='admin-ticket-action'),
    path('admin/reviews/', views.admin_reviews_view, name='admin-reviews'),
    path('admin/reviews/<int:pk>/<str:action>/', views.admin_review_action_view, name='admin-review-action'),
    path('admin/sellers/', views.admin_sellers_view, name='admin-sellers'),
    path('admin/sellers/<int:pk>/<str:action>/', views.admin_seller_action_view, name='admin-seller-action'),
    path('admin/products/', views.admin_products_view, name='admin-products'),
    path('admin/products/<int:pk>/<str:action>/', views.admin_product_action_view, name='admin-product-action'),
    path('<slug:slug>/', views.seller_profile_view, name='shop'),
]
