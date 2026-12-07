from django.urls import path
from . import views
app_name = 'delivery'
urlpatterns = [
    path('fee/', views.delivery_fee_view, name='fee'),
    path('pickup-points/', views.pickup_points_view, name='pickup-points'),
]
