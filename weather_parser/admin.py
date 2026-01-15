"""
Admin configuration for weather_parser app.
"""
from django.contrib import admin
from .models import WeatherRecord, DataSource


@admin.register(WeatherRecord)
class WeatherRecordAdmin(admin.ModelAdmin):
    """Admin interface for WeatherRecord model."""
    list_display = ['region', 'parameter_type', 'year', 'month', 'value', 'updated_at']
    list_filter = ['region', 'parameter_type', 'year']
    search_fields = ['region', 'parameter_type']
    ordering = ['-year', 'month']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Weather Data', {
            'fields': ('region', 'parameter_type', 'year', 'month', 'value')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(DataSource)
class DataSourceAdmin(admin.ModelAdmin):
    """Admin interface for DataSource model."""
    list_display = ['region', 'parameter_type', 'status', 'last_fetched', 'updated_at']
    list_filter = ['status', 'region', 'parameter_type']
    search_fields = ['url', 'region', 'parameter_type']
    ordering = ['-updated_at']
    readonly_fields = ['created_at', 'updated_at', 'last_fetched']
    
    fieldsets = (
        ('Source Information', {
            'fields': ('url', 'region', 'parameter_type')
        }),
        ('Status', {
            'fields': ('status', 'error_message', 'last_fetched')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
