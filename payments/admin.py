from django.contrib import admin
from .models import PaymentRecord, SellerPayout
admin.site.register(PaymentRecord)
admin.site.register(SellerPayout)
