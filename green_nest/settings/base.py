from pathlib import Path
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config('SECRET_KEY', default='unsafe-secret-key')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'django_filters',
    'accounts',
    'sellers',
    'catalog',
    'cart',
    'orders',
    'payments',
    'delivery',
    'reviews',
    'guides',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',
]

ROOT_URLCONF = 'green_nest.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'cart.context_processors.cart_processor',
                'catalog.context_processors.site_info',
                'catalog.context_processors.navigation',
            ],
        },
    },
]

WSGI_APPLICATION = 'green_nest.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': config('DB_ENGINE', default='django.db.backends.sqlite3'),
        'NAME': config('DB_NAME', default=str(BASE_DIR / 'db.sqlite3')),
        'USER': config('DB_USER', default=''),
        'PASSWORD': config('DB_PASSWORD', default=''),
        'HOST': config('DB_HOST', default=''),
        'PORT': config('DB_PORT', default=''),
    }
}

if 'postgresql' in DATABASES['default']['ENGINE']:
    INSTALLED_APPS.insert(6, 'django.contrib.postgres')

AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

SITE_ID = 1

ACCOUNT_LOGIN_METHODS = {'email', 'username'}
ACCOUNT_SIGNUP_FIELDS = ['email*', 'username*', 'password1*', 'password2*']
ACCOUNT_EMAIL_VERIFICATION = 'optional'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

# Bootstrap calls red alerts "alert-danger", Django's tag is "error"
from django.contrib.messages import constants as message_constants
MESSAGE_TAGS = {message_constants.ERROR: 'danger'}

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Kampala'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

CART_SESSION_ID = 'cart'

# Business details shown in the footer and on the About / Contact / FAQ pages.
# Replace the placeholders by setting these in .env (see .env.example).
SITE_NAME = config('SITE_NAME', default='Green Nest')
CONTACT_EMAIL = config('CONTACT_EMAIL', default='greennest@mail.com')
CONTACT_PHONE = config('CONTACT_PHONE', default='+256 704 511 997')
CONTACT_ADDRESS = config('CONTACT_ADDRESS', default='Kampala, Uganda')
CONTACT_HOURS = config('CONTACT_HOURS', default='Mon-Sat, 8:00am - 6:00pm (EAT)')
CONTACT_WHATSAPP = config('CONTACT_WHATSAPP', default='')  # digits only, e.g. 256700000000
SOCIAL_FACEBOOK_URL = config('SOCIAL_FACEBOOK_URL', default='')
SOCIAL_INSTAGRAM_URL = config('SOCIAL_INSTAGRAM_URL', default='')
SOCIAL_X_URL = config('SOCIAL_X_URL', default='')
# Optional: a YouTube embed link, e.g. https://www.youtube.com/embed/VIDEO_ID (shown on the home page)
HOME_VIDEO_EMBED_URL = config('HOME_VIDEO_EMBED_URL', default='')

# Serve uploaded product photos from Django itself when DEBUG is off (fine for a small single-server site;
# set to False if your web server such as nginx already serves /media/).
SERVE_MEDIA = config('SERVE_MEDIA', default=True, cast=bool)

# Fake "successful" payments when a gateway can't be reached. Must stay False in production.
ALLOW_PAYMENT_SIMULATION = config('ALLOW_PAYMENT_SIMULATION', default=False, cast=bool)

MTN_MOMO_BASE_URL = config('MTN_MOMO_BASE_URL', default='https://sandbox.momodeveloper.mtn.com')
MTN_MOMO_SUBSCRIPTION_KEY = config('MTN_MOMO_SUBSCRIPTION_KEY', default='')
MTN_MOMO_API_USER = config('MTN_MOMO_API_USER', default='')
MTN_MOMO_API_KEY = config('MTN_MOMO_API_KEY', default='')
MTN_MOMO_ENVIRONMENT = config('MTN_MOMO_ENVIRONMENT', default='sandbox')
MTN_MOMO_CURRENCY = config('MTN_MOMO_CURRENCY', default='UGX')
MTN_MOMO_CALLBACK_URL = config('MTN_MOMO_CALLBACK_URL', default='http://localhost:8000/payments/momo/callback/')

AIRTEL_BASE_URL = config('AIRTEL_BASE_URL', default='https://openapi.airtel.africa')
AIRTEL_CLIENT_ID = config('AIRTEL_CLIENT_ID', default='')
AIRTEL_CLIENT_SECRET = config('AIRTEL_CLIENT_SECRET', default='')
AIRTEL_COUNTRY = config('AIRTEL_COUNTRY', default='UG')
AIRTEL_CURRENCY = config('AIRTEL_CURRENCY', default='UGX')
AIRTEL_CALLBACK_URL = config('AIRTEL_CALLBACK_URL', default='http://localhost:8000/payments/airtel/callback/')
