from django.contrib import admin
from .models import Category, Occasion, Product, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ('image', 'alt_text', 'is_primary', 'display_order')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'origin_region', 'display_order', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'origin_region')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('display_order', 'is_active')


@admin.register(Occasion)
class OccasionAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'description')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'category',
        'sku',
        'price',
        'discount_price',
        'stock',
        'is_featured',
        'is_bestseller',
        'is_active',
    )
    list_filter = ('category', 'occasions', 'is_featured', 'is_bestseller', 'is_active')
    search_fields = ('name', 'sku', 'weaving_technique', 'artisan_region', 'fabric_info')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('price', 'discount_price', 'stock', 'is_featured', 'is_bestseller', 'is_active')
    filter_horizontal = ('occasions',)
    inlines = [ProductImageInline]
    readonly_fields = ('created_at', 'updated_at')


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ('product', 'alt_text', 'is_primary', 'display_order', 'created_at')
    list_filter = ('is_primary', 'product__category')
    search_fields = ('product__name', 'alt_text')
    list_editable = ('is_primary', 'display_order')
