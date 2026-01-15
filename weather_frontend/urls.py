"""
URL configuration for weather frontend.
"""
from django.urls import path
from . import views


urlpatterns = [
    path('', views.home, name='home'),
    path('visualization/', views.visualization, name='visualization'),
]
