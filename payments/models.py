from django.db import models

class PaymentRecord(models.Model):
    METHOD_MOMO = 'mtn_momo'
    METHOD_AIRTEL = 'airtel_money'
    METHOD_COD = 'cash_on_delivery'
    METHOD_CHOICES = [
        (METHOD_MOMO, 'MTN MoMo'),
        (METHOD_AIRTEL, 'Airtel Money'),
        (METHOD_COD, 'Cash on Delivery'),
    ]
    STATUS_PENDING = 'pending'
    STATUS_SUCCESS = 'successful'
    STATUS_FAILED = 'failed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_SUCCESS, 'Successful'),
        (STATUS_FAILED, 'Failed'),
    ]
    order = models.OneToOneField('orders.Order', on_delete=models.CASCADE, related_name='payment')
    method = models.CharField(max_length=20, choices=METHOD_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=0)
    currency = models.CharField(max_length=3, default='UGX')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    phone_number = models.CharField(max_length=20, blank=True)
    gateway_reference = models.CharField(max_length=200, blank=True)
    gateway_response = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class SellerPayout(models.Model):
    seller = models.ForeignKey('sellers.SellerProfile', on_delete=models.CASCADE, related_name='payouts')
    amount = models.DecimalField(max_digits=12, decimal_places=0)
    method = models.CharField(max_length=20)
    phone_number = models.CharField(max_length=20)
    status = models.CharField(max_length=20, default='pending')
    reference = models.CharField(max_length=200, blank=True)
    released_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
