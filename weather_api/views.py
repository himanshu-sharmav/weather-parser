"""
API views for weather data.
"""
import logging
from rest_framework import viewsets, status, views
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from django_filters import rest_framework as filters
from django.db.models import Q
from django.utils import timezone
from django.db import transaction
from weather_parser.models import WeatherRecord, DataSource
from weather_parser.parser import MetOfficeParser
from .serializers import WeatherRecordSerializer, DataSourceSerializer, ParseDataSerializer


logger = logging.getLogger(__name__)


class WeatherRecordFilter(filters.FilterSet):
    """Filter for WeatherRecord queryset."""
    
    region = filters.CharFilter(field_name='region', lookup_expr='iexact')
    parameter_type = filters.CharFilter(field_name='parameter_type', lookup_expr='iexact')
    year_min = filters.NumberFilter(field_name='year', lookup_expr='gte')
    year_max = filters.NumberFilter(field_name='year', lookup_expr='lte')
    month = filters.NumberFilter(field_name='month')
    
    class Meta:
        model = WeatherRecord
        fields = ['region', 'parameter_type', 'year_min', 'year_max', 'month']


class WeatherRecordViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing weather records.
    
    Provides list and retrieve actions with filtering capabilities.
    """
    
    queryset = WeatherRecord.objects.all()
    serializer_class = WeatherRecordSerializer
    filterset_class = WeatherRecordFilter
    ordering_fields = ['year', 'month', 'region', 'parameter_type']
    ordering = ['-year', 'month']


class DataSourceViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing data sources.
    
    Provides CRUD operations for data sources.
    """
    
    queryset = DataSource.objects.all()
    serializer_class = DataSourceSerializer
    ordering_fields = ['updated_at', 'status', 'region']
    ordering = ['-updated_at']



@api_view(['GET'])
def regions_list(request):
    """
    List all unique regions in the database.
    
    Returns:
        List of unique region names
    """
    regions = WeatherRecord.objects.values_list('region', flat=True).distinct().order_by('region')
    return Response(list(regions))


@api_view(['GET'])
def parameters_list(request):
    """
    List all unique parameter types in the database.
    
    Returns:
        List of unique parameter types
    """
    parameters = WeatherRecord.objects.values_list('parameter_type', flat=True).distinct().order_by('parameter_type')
    return Response(list(parameters))


@api_view(['POST'])
def parse_data(request):
    """
    Trigger parsing of weather data from a URL.
    
    Request body:
        {
            "url": "https://...",
            "region": "UK" (optional),
            "parameter_type": "Tmax" (optional),
            "skip_existing": false (optional)
        }
    
    Returns:
        Status of the parsing operation
    """
    serializer = ParseDataSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    url = serializer.validated_data['url']
    region_override = serializer.validated_data.get('region')
    parameter_override = serializer.validated_data.get('parameter_type')
    skip_existing = serializer.validated_data.get('skip_existing', False)
    
    # Check if URL already exists and was successful
    if skip_existing:
        existing = DataSource.objects.filter(url=url, status='success').first()
        if existing:
            return Response({
                'status': 'skipped',
                'message': f'URL already imported successfully on {existing.last_fetched}',
                'data_source_id': existing.id
            }, status=status.HTTP_200_OK)
    
    # Create or get data source record
    data_source, created = DataSource.objects.get_or_create(
        url=url,
        defaults={
            'region': region_override or 'Unknown',
            'parameter_type': parameter_override or 'Unknown',
            'status': 'pending'
        }
    )
    
    # Initialize parser
    parser = MetOfficeParser()
    
    try:
        # Fetch data
        content = parser.fetch_data(url)
        
        # Parse data
        metadata, records = parser.parse_file(content)
        
        # Override metadata if provided
        if region_override:
            metadata['region'] = region_override
        if parameter_override:
            metadata['parameter_type'] = parameter_override
        
        # Import records with transaction
        imported_count = 0
        updated_count = 0
        
        with transaction.atomic():
            for record_data in records:
                try:
                    record, created_record = WeatherRecord.objects.update_or_create(
                        region=metadata['region'],
                        parameter_type=metadata['parameter_type'],
                        year=record_data['year'],
                        month=record_data['month'],
                        defaults={'value': record_data['value']}
                    )
                    
                    if created_record:
                        imported_count += 1
                    else:
                        updated_count += 1
                        
                except Exception as e:
                    logger.error(f"Error importing record {record_data}: {e}")
            
            # Update data source status
            data_source.region = metadata['region']
            data_source.parameter_type = metadata['parameter_type']
            data_source.status = 'success'
            data_source.last_fetched = timezone.now()
            data_source.error_message = None
            data_source.save()
        
        return Response({
            'status': 'success',
            'message': 'Data imported successfully',
            'data_source_id': data_source.id,
            'stats': {
                'new_records': imported_count,
                'updated_records': updated_count,
                'total_processed': len(records)
            },
            'metadata': metadata
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        # Update data source with error
        data_source.status = 'failed'
        data_source.error_message = str(e)
        data_source.save()
        
        logger.error(f"Failed to import data from {url}: {e}")
        
        return Response({
            'status': 'error',
            'message': f'Failed to import data: {str(e)}',
            'data_source_id': data_source.id
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
