from django.core.exceptions import ImproperlyConfigured

from .base import *

if SECRET_KEY == 'unsafe-secret-key':
    raise ImproperlyConfigured('Set a real SECRET_KEY in the environment before running in production.')

DEBUG = False
ALLOW_PAYMENT_SIMULATION = False  # never fake payments in production
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000

# Compressed, hashed static files (WhiteNoise)
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}
