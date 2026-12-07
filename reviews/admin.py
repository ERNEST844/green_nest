from django.contrib import admin
from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'buyer', 'rating', 'moderation_status', 'created_at')
    list_filter = ('moderation_status', 'rating', 'seller')
    search_fields = ('comment', 'title', 'buyer__username', 'product__name')
    actions = ['approve_reviews', 'flag_reviews']

    @admin.action(description='Approve selected reviews')
    def approve_reviews(self, request, queryset):
        queryset.update(moderation_status=Review.MODERATION_APPROVED, flagged_reason='')

    @admin.action(description='Flag selected reviews for moderation')
    def flag_reviews(self, request, queryset):
        queryset.update(moderation_status=Review.MODERATION_FLAGGED)

