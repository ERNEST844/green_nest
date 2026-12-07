from django.urls import path
from . import views

app_name = 'payments'
urlpatterns = [
    path('initiate/', views.payment_initiate_view, name='initiate'),
    path('status/', views.payment_status_view, name='status'),
    path('momo/callback/', views.momo_callback_view, name='momo-callback'),
    path('airtel/callback/', views.airtel_callback_view, name='airtel-callback'),
    path('success/', views.payment_success_view, name='success'),
    path('failed/', views.payment_failed_view, name='failed'),
]
