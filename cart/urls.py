from django.urls import path
from . import views
app_name = 'cart'
urlpatterns = [
    path('', views.cart_detail_view, name='cart-detail'),
    path('add/', views.cart_add_view, name='cart-add'),
    path('update/', views.cart_update_view, name='cart-update'),
    path('remove/', views.cart_remove_view, name='cart-remove'),
    path('clear/', views.cart_clear_view, name='cart-clear'),
]
