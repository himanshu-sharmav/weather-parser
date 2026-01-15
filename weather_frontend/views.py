"""
Frontend views for weather data visualization.
"""
import json
from django.shortcuts import render
from django.core.paginator import Paginator
from weather_parser.models import WeatherRecord


def home(request):
    """Home page with search interface."""
    # Get available regions and parameters
    regions = WeatherRecord.objects.values_list('region', flat=True).distinct().order_by('region')
    parameters = WeatherRecord.objects.values_list('parameter_type', flat=True).distinct().order_by('parameter_type')
    total_records = WeatherRecord.objects.count()
    
    context = {
        'regions': list(regions),
        'parameters': list(parameters),
        'total_records': total_records,
    }
    
    return render(request, 'home.html', context)


def visualization(request):
    """Visualization page with charts and tables."""
    # Get filter parameters
    region = request.GET.get('region', '')
    parameter_type = request.GET.get('parameter_type', '')
    year_min = request.GET.get('year_min', '')
    year_max = request.GET.get('year_max', '')
    
    # Build queryset
    queryset = WeatherRecord.objects.all()
    
    if region:
        queryset = queryset.filter(region__iexact=region)
    if parameter_type:
        queryset = queryset.filter(parameter_type__iexact=parameter_type)
    if year_min:
        queryset = queryset.filter(year__gte=int(year_min))
    if year_max:
        queryset = queryset.filter(year__lte=int(year_max))
    
    # Order and limit results
    queryset = queryset.order_by('year', 'month')[:500]  # Limit to 500 for performance
    
    records = list(queryset)
    
    # Prepare data for JSON (for chart)
    records_json = json.dumps([
        {
            'region': r.region,
            'parameter_type': r.parameter_type,
            'year': r.year,
            'month': r.month,
            'value': float(r.value) if r.value else None
        }
        for r in records
    ])
    
    context = {
        'records': records,
        'records_json': records_json,
    }
    
    return render(request, 'visualization.html', context)
