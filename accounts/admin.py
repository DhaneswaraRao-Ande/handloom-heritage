from django.contrib import admin
from .models import CustomerProfile


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'city', 'state', 'pin_code', 'created_at')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'phone', 'city', 'state')
    list_filter = ('state',)
    filter_horizontal = ('wishlist',)
    readonly_fields = ('created_at', 'updated_at')
