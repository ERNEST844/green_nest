from django.db import models
from django.conf import settings


class SellerProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='seller_profile')
    shop_name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    logo = models.ImageField(upload_to='seller_logos/', blank=True, null=True)
    banner = models.ImageField(upload_to='seller_banners/', blank=True, null=True)
    bio = models.TextField(blank=True)
    district = models.CharField(max_length=100)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    verified = models.BooleanField(default=False)
    suspended = models.BooleanField(default=False)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=10.00)
    momo_number = models.CharField(max_length=20, blank=True, help_text='MTN MoMo number for payouts')
    airtel_number = models.CharField(max_length=20, blank=True, help_text='Airtel Money number for payouts')
    created_at = models.DateTimeField(auto_now_add=True)
    commission_agreed_at = models.DateTimeField(
        null=True, blank=True,
        help_text='When the seller accepted the platform commission at registration.',
    )

    def __str__(self):
        return self.shop_name


class SellerNotification(models.Model):
    KIND_BULK_QUOTE = 'bulk_quote'
    KIND_REVIEW = 'review'
    KIND_SUPPORT = 'support'
    KIND_ORDER = 'order'
    KIND_CHOICES = [
        (KIND_BULK_QUOTE, 'Bulk Quote'),
        (KIND_REVIEW, 'Review'),
        (KIND_SUPPORT, 'Support'),
        (KIND_ORDER, 'New Order'),
    ]

    seller = models.ForeignKey(SellerProfile, on_delete=models.CASCADE, related_name='notifications')
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default=KIND_SUPPORT)
    title = models.CharField(max_length=200)
    message = models.TextField()
    related_object_id = models.PositiveIntegerField(null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.seller.shop_name}: {self.title}'


class SupportTicket(models.Model):
    STATUS_OPEN = 'open'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_RESOLVED = 'resolved'
    STATUS_CHOICES = [
        (STATUS_OPEN, 'Open'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_RESOLVED, 'Resolved'),
    ]

    seller = models.ForeignKey(SellerProfile, on_delete=models.CASCADE, related_name='support_tickets', null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='support_tickets', null=True, blank=True)
    customer_name = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True, null=True)
    subject = models.CharField(max_length=200)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    resolution = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.subject} ({self.status})'
