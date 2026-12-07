from django.db import models

UGANDA_REGIONS = [
    ('central', 'Central Region'),
    ('eastern', 'Eastern Region'),
    ('northern', 'Northern Region'),
    ('western', 'Western Region'),
]

class DeliveryZone(models.Model):
    name = models.CharField(max_length=100)
    region = models.CharField(max_length=20, choices=UGANDA_REGIONS)
    districts = models.TextField(help_text='Comma-separated district names')
    fee = models.DecimalField(max_digits=10, decimal_places=0, help_text='Delivery fee in UGX')
    max_days = models.IntegerField(default=3)
    is_active = models.BooleanField(default=True)
    
    def __str__(self): return f"{self.name} ({self.get_region_display()})"
    def get_districts_list(self): return [d.strip() for d in self.districts.split(',')]

class PickupPoint(models.Model):
    seller = models.ForeignKey('sellers.SellerProfile', on_delete=models.CASCADE, related_name='pickup_points')
    name = models.CharField(max_length=200)
    address = models.TextField()
    district = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    
    def __str__(self): return f"{self.name} ({self.seller.shop_name})"
