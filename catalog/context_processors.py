from django.conf import settings


def site_info(request):
    """Business details used by the footer, About, Contact and FAQ pages.

    Real values come from .env (see .env.example); the defaults are placeholders.
    """
    return {
        'SITE': {
            'name': getattr(settings, 'SITE_NAME', 'Green Nest'),
            'email': getattr(settings, 'CONTACT_EMAIL', ''),
            'phone': getattr(settings, 'CONTACT_PHONE', ''),
            'address': getattr(settings, 'CONTACT_ADDRESS', ''),
            'hours': getattr(settings, 'CONTACT_HOURS', ''),
            'whatsapp': getattr(settings, 'CONTACT_WHATSAPP', ''),
            'facebook': getattr(settings, 'SOCIAL_FACEBOOK_URL', ''),
            'instagram': getattr(settings, 'SOCIAL_INSTAGRAM_URL', ''),
            'x': getattr(settings, 'SOCIAL_X_URL', ''),
            'video_url': getattr(settings, 'HOME_VIDEO_EMBED_URL', ''),
        }
    }
