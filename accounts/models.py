from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_BUYER = 'buyer'
    ROLE_SELLER = 'seller'
    ROLE_ADMIN = 'admin'
    ROLE_CHOICES = [
        (ROLE_BUYER, 'Buyer'),
        (ROLE_SELLER, 'Seller'),
        (ROLE_ADMIN, 'Admin'),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_BUYER)
    phone = models.CharField(max_length=20, blank=True)
    district = models.CharField(max_length=100, blank=True, help_text='Ugandan district')
    profile_photo = models.ImageField(upload_to='profiles/', blank=True, null=True)
    bio = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def is_buyer(self): return self.role == self.ROLE_BUYER
    @property
    def is_seller(self): return self.role == self.ROLE_SELLER
    @property
    def is_platform_admin(self): return self.role == self.ROLE_ADMIN

    def save(self, *args, **kwargs):
        # Superusers (e.g. created with `createsuperuser`) are platform admins.
        if self.is_superuser and self.role != self.ROLE_ADMIN:
            self.role = self.ROLE_ADMIN
            update_fields = kwargs.get('update_fields')
            if update_fields is not None:
                kwargs['update_fields'] = list(set(update_fields) | {'role'})
        super().save(*args, **kwargs)
