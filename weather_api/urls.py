"""
URL configuration for weather API.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views


# Create router and register viewsets
router = DefaultRouter()
router.register(r'weather', views.WeatherRecordViewSet, basename='weather')
router.register(r'sources', views.DataSourceViewSet, basename='datasource')

# URL patterns
urlpatterns = [
    # Router URLs
    path('', include(router.urls)),
    
    # Additional endpoints
    path('regions/', views.regions_list, name='regions-list'),
    path('parameters/', views.parameters_list, name='parameters-list'),
    path('parse/', views.parse_data, name='parse-data'),
]
