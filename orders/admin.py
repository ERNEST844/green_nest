from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product_name', 'variant_name', 'unit_price', 'quantity', 'subtotal')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'buyer', 'status', 'delivery_district', 'subtotal', 'delivery_fee', 'total', 'created_at')
    list_filter = ('status', 'delivery_district', 'created_at')
    search_fields = ('order_number', 'buyer__username', 'buyer__email', 'delivery_address', 'delivery_district')
    readonly_fields = ('order_number',)
    inlines = [OrderItemInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'seller', 'product_name', 'variant_name', 'quantity', 'unit_price', 'item_status')
    list_filter = ('item_status', 'seller')
    search_fields = ('product_name', 'order__order_number', 'seller__shop_name')
