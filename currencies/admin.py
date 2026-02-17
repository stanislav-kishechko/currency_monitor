from django.contrib import admin
from .models import Currency, ExchangeRate


@admin.register(Currency)
class CurrencyAdmin(admin.ModelAdmin):
    list_display = ['currency_name', 'currency_code_a', 'currency_code_b', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['currency_name', 'currency_code_a']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Основна інформація', {
            'fields': ('currency_code_a', 'currency_code_b', 'currency_name')
        }),
        ('Налаштування', {
            'fields': ('is_active',)
        }),
        ('Системна інформація', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ExchangeRate)
class ExchangeRateAdmin(admin.ModelAdmin):
    list_display = ['currency', 'rate_buy', 'rate_sell', 'rate_cross', 'date', 'created_at']
    list_filter = ['currency', 'date']
    search_fields = ['currency__currency_name']
    readonly_fields = ['created_at']
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Валюта', {
            'fields': ('currency',)
        }),
        ('Курси', {
            'fields': ('rate_buy', 'rate_sell', 'rate_cross')
        }),
        ('Дата та час', {
            'fields': ('date', 'created_at')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('currency')
