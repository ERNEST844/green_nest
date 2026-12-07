from django.urls import path
from . import views
app_name = 'reviews'
urlpatterns = [
    path('submit/', views.submit_review_view, name='submit'),
    path('product/<int:product_id>/', views.product_reviews_view, name='product-reviews'),
]
