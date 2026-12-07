from django.urls import path
from . import views
app_name = 'orders'
urlpatterns = [
    path('checkout/', views.checkout_view, name='checkout'),
    path('history/', views.order_list_view, name='order-list'),
    path('<int:pk>/', views.order_detail_view, name='order-detail'),
    path('<int:pk>/cancel/', views.cancel_order_view, name='cancel'),
    path('seller/orders/', views.seller_orders_view, name='seller-orders'),
    path('seller/orders/<int:pk>/status/', views.seller_update_item_status_view, name='update-status'),
    path('admin/all/', views.admin_orders_view, name='admin-orders'),
]
