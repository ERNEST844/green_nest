from django.db import models

class SafeSearchVectorField(models.TextField):
    def db_type(self, connection):
        if connection.vendor == 'postgresql':
            return 'tsvector'
        return 'text'

class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='children')
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text='Bootstrap icon name')
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    order = models.IntegerField(default=0)
    
    class Meta:
        verbose_name_plural = 'categories'
        ordering = ['order', 'name']
    
    @property
    def default_image_url(self):
        if self.image and getattr(self.image, 'url', None):
            return self.image.url

        mapping = {
            'indoor plants': '/media/categories/indoor plants.jpg',
            'outdoor plants': '/media/categories/outdoor plants.jpg',
            'flowers': '/media/categories/flowers.jpg',
            'fruit plants': '/media/categories/fruit plants.jpg',
            'tree seedlings': '/media/categories/tree seedlings.jpg',
            'seeds': '/media/categories/seeds.jpg',
            'extras': '/media/categories/extras.jpg',
        }

        key = self.name.strip().lower()
        return mapping.get(key, '/media/categories/indoor plants.jpg')
    
    def __str__(self): return self.name

class ProductQuerySet(models.QuerySet):
    def public(self):
        """Products buyers may see and buy: approved, from a verified, non-suspended seller."""
        return self.filter(status='active', seller__verified=True, seller__suspended=False)


class Product(models.Model):
    objects = ProductQuerySet.as_manager()

    STATUS_DRAFT = 'draft'
    STATUS_PENDING = 'pending'
    STATUS_ACTIVE = 'active'
    STATUS_PAUSED = 'paused'
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_PENDING, 'Pending Approval'),
        (STATUS_ACTIVE, 'Active'),
        (STATUS_PAUSED, 'Paused'),
    ]

    seller = models.ForeignKey('sellers.SellerProfile', on_delete=models.CASCADE, related_name='products')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='products')
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    details = models.JSONField(default=dict, blank=True, help_text='Flexible: sunlight, watering, soil, height, etc.')
    
    is_perishable = models.BooleanField(default=False)
    ships_within_days = models.IntegerField(default=3)
    is_bulk_available = models.BooleanField(default=False)
    min_bulk_qty = models.IntegerField(default=50, blank=True, null=True)
    use_type = models.CharField(max_length=20, choices=[('indoor','Indoor'),('outdoor','Outdoor'),('both','Both')], default='both')
    
    germination_rate = models.IntegerField(blank=True, null=True, help_text='Percentage 0-100')
    packing_date = models.DateField(blank=True, null=True)
    expiry_date = models.DateField(blank=True, null=True)
    
    plant_age_months = models.IntegerField(blank=True, null=True)
    plant_height_cm = models.IntegerField(blank=True, null=True)
    is_grafted = models.BooleanField(default=False)
    
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    search_vector = SafeSearchVectorField(null=True, blank=True)

    @property
    def is_purchasable(self):
        return (
            self.status == self.STATUS_ACTIVE
            and self.seller.verified
            and not self.seller.suspended
        )

    @property
    def approval_status_label(self):
        status_map = {
            self.STATUS_DRAFT: 'Draft',
            self.STATUS_PENDING: 'Pending',
            self.STATUS_ACTIVE: 'Approved',
            self.STATUS_PAUSED: 'Paused',
        }
        return status_map.get(self.status, self.status.title())

    def __str__(self): return self.name
    def get_primary_image(self): return self.images.filter(is_primary=True).first() or self.images.first()
    def base_price(self): return self.variants.order_by('price').first().price if self.variants.exists() else 0

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/')
    alt_text = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.IntegerField(default=0)
    
    class Meta: ordering = ['order']

class Variant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    name = models.CharField(max_length=100, help_text='e.g. Small pot, Medium pot, 1kg packet')
    sku = models.CharField(max_length=50, unique=True, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=0, help_text='Price in UGX')
    bulk_price = models.DecimalField(max_digits=12, decimal_places=0, blank=True, null=True)
    stock_qty = models.IntegerField(default=0)
    
    def __str__(self): return f"{self.product.name} - {self.name}"
    
    def save(self, *args, **kwargs):
        if not self.sku:
            import uuid
            self.sku = f"GN-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)


class BulkQuoteRequest(models.Model):
    STATUS_NEW = 'new'
    STATUS_CONTACTED = 'contacted'
    STATUS_CLOSED = 'closed'
    STATUS_CHOICES = [
        (STATUS_NEW, 'New'),
        (STATUS_CONTACTED, 'Contacted'),
        (STATUS_CLOSED, 'Closed'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='bulk_quote_requests')
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    quantity = models.PositiveIntegerField()
    delivery_district = models.CharField(max_length=100)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_NEW)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.product.name} - {self.full_name} ({self.quantity})'
