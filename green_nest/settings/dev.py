from .base import *

DEBUG = True
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Local demo only: lets checkout "succeed" when the MoMo/Airtel sandbox isn't reachable.
ALLOW_PAYMENT_SIMULATION = True
