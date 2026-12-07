from django.contrib import admin
from .models import Category, Product, ProductImage, Variant, BulkQuoteRequest


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class VariantInline(admin.TabularInline):
    model = Variant
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'order', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    list_filter = ('parent',)
    search_fields = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'seller', 'category', 'use_type', 'status', 'featured', 'created_at')
    list_filter = ('status', 'featured', 'use_type', 'category', 'is_grafted', 'is_perishable')
    search_fields = ('name', 'description', 'seller__shop_name')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [VariantInline, ProductImageInline]
    actions = ['approve_products', 'reject_products', 'pause_products']

    @admin.action(description='Approve selected products (set Active)')
    def approve_products(self, request, queryset):
        n = queryset.update(status=Product.STATUS_ACTIVE)
        self.message_user(request, f'{n} product(s) approved.')

    @admin.action(description='Reject selected products (send back to Draft)')
    def reject_products(self, request, queryset):
        n = queryset.update(status=Product.STATUS_DRAFT)
        self.message_user(request, f'{n} product(s) returned to draft.')

    @admin.action(description='Pause selected products')
    def pause_products(self, request, queryset):
        n = queryset.update(status=Product.STATUS_PAUSED)
        self.message_user(request, f'{n} product(s) paused.')


@admin.register(Variant)
class VariantAdmin(admin.ModelAdmin):
    list_display = ('name', 'product', 'price', 'bulk_price', 'stock_qty', 'sku')
    list_filter = ('product__category',)
    search_fields = ('name', 'sku', 'product__name')


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ('product', 'is_primary', 'order')
    list_filter = ('is_primary',)


@admin.register(BulkQuoteRequest)
class BulkQuoteRequestAdmin(admin.ModelAdmin):
    list_display = ('product', 'full_name', 'phone', 'quantity', 'delivery_district', 'status', 'created_at')
    list_filter = ('status', 'delivery_district')
    search_fields = ('product__name', 'full_name', 'phone', 'email', 'message')
    actions = ['mark_contacted', 'mark_closed']

    @admin.action(description='Mark selected quote requests as contacted')
    def mark_contacted(self, request, queryset):
        queryset.update(status=BulkQuoteRequest.STATUS_CONTACTED)

    @admin.action(description='Close selected quote requests')
    def mark_closed(self, request, queryset):
        queryset.update(status=BulkQuoteRequest.STATUS_CLOSED)
