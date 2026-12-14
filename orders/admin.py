from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'product_name', 'unit_price', 'quantity', 'line_total')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_id',
        'full_name',
        'user',
        'total_amount',
        'payment_method',
        'payment_status',
        'status',
        'created_at',
    )
    list_filter = ('status', 'payment_method', 'payment_status', 'state', 'created_at')
    search_fields = ('order_id', 'full_name', 'email', 'mobile_number', 'city', 'pin_code')
    list_editable = ('status', 'payment_status')
    readonly_fields = ('order_id', 'created_at', 'updated_at')
    inlines = [OrderItemInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'product_name', 'unit_price', 'quantity', 'line_total')
    search_fields = ('order__order_id', 'product_name')
