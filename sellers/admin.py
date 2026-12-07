from django.contrib import admin
from .models import SellerProfile, SellerNotification, SupportTicket


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    list_display = ('shop_name', 'user', 'district', 'phone', 'verified', 'suspended', 'commission_rate', 'created_at')
    list_filter = ('verified', 'suspended', 'district')
    search_fields = ('shop_name', 'user__username', 'user__email', 'phone', 'district')
    prepopulated_fields = {'slug': ('shop_name',)}
    actions = ['approve_sellers', 'suspend_sellers']

    @admin.action(description='Approve selected sellers (mark verified)')
    def approve_sellers(self, request, queryset):
        queryset.update(verified=True)

    @admin.action(description='Suspend selected sellers')
    def suspend_sellers(self, request, queryset):
        queryset.update(suspended=True)


@admin.register(SellerNotification)
class SellerNotificationAdmin(admin.ModelAdmin):
    list_display = ('seller', 'kind', 'title', 'is_read', 'created_at')
    list_filter = ('kind', 'is_read')
    search_fields = ('seller__shop_name', 'title', 'message')


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ('subject', 'seller', 'customer_name', 'status', 'created_at')
    list_filter = ('status', 'seller')
    search_fields = ('subject', 'message', 'customer_name', 'email')
    actions = ['mark_in_progress', 'mark_resolved']

    @admin.action(description='Mark selected tickets as in progress')
    def mark_in_progress(self, request, queryset):
        queryset.update(status=SupportTicket.STATUS_IN_PROGRESS)

    @admin.action(description='Resolve selected tickets')
    def mark_resolved(self, request, queryset):
        queryset.update(status=SupportTicket.STATUS_RESOLVED)
