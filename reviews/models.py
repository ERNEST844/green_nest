from django.db import models
from django.conf import settings


class Review(models.Model):
    MODERATION_PENDING = 'pending'
    MODERATION_APPROVED = 'approved'
    MODERATION_FLAGGED = 'flagged'
    MODERATION_CHOICES = [
        (MODERATION_PENDING, 'Pending'),
        (MODERATION_APPROVED, 'Approved'),
        (MODERATION_FLAGGED, 'Flagged'),
    ]

    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews')
    product = models.ForeignKey('catalog.Product', on_delete=models.CASCADE, null=True, blank=True, related_name='reviews')
    seller = models.ForeignKey('sellers.SellerProfile', on_delete=models.CASCADE, null=True, blank=True, related_name='reviews')
    order_item = models.OneToOneField('orders.OrderItem', on_delete=models.SET_NULL, null=True, related_name='review')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    title = models.CharField(max_length=200, blank=True)
    comment = models.TextField()
    photo_proof = models.ImageField(upload_to='review_photos/', blank=True, null=True)
    moderation_status = models.CharField(max_length=20, choices=MODERATION_CHOICES, default=MODERATION_PENDING)
    flagged_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['buyer', 'order_item'], name='unique_review_per_order_item')
        ]

    @property
    def is_visible(self):
        return self.moderation_status == self.MODERATION_APPROVED
