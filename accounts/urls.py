from django.urls import path
from django.views.generic import RedirectView
from . import views

app_name = 'accounts'

urlpatterns = [
    # Send allauth's plain sign-up page to our styled registration form
    path('signup/', RedirectView.as_view(pattern_name='accounts:register', query_string=True)),
    path('register/', views.register_view, name='register'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.profile_edit_view, name='profile-edit'),
]
