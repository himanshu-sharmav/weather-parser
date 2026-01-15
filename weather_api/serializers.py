"""
Serializers for weather API.
"""
from rest_framework import serializers
from weather_parser.models import WeatherRecord, DataSource


class WeatherRecordSerializer(serializers.ModelSerializer):
    """Serializer for WeatherRecord model."""
    
    class Meta:
        model = WeatherRecord
        fields = [
            'id',
            'region',
            'parameter_type',
            'year',
            'month',
            'value',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class DataSourceSerializer(serializers.ModelSerializer):
    """Serializer for DataSource model."""
    
    class Meta:
        model = DataSource
        fields = [
            'id',
            'url',
            'region',
            'parameter_type',
            'last_fetched',
            'status',
            'error_message',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'last_fetched', 'created_at', 'updated_at']


class ParseDataSerializer(serializers.Serializer):
    """Serializer for triggering data parsing."""
    
    url = serializers.URLField(required=True, help_text="URL of the UK MetOffice data file")
    region = serializers.CharField(required=False, allow_blank=True, help_text="Override region (auto-detected if not provided)")
    parameter_type = serializers.CharField(required=False, allow_blank=True, help_text="Override parameter type (auto-detected if not provided)")
    skip_existing = serializers.BooleanField(default=False, help_text="Skip if URL already imported successfully")
