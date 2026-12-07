from django.urls import path
from . import views
app_name = 'guides'
urlpatterns = [
    path('', views.guides_list_view, name='list'),
    path('<int:pk>/', views.guide_detail_view, name='detail'),
    path('calendar/', views.planting_calendar_view, name='calendar'),
]
