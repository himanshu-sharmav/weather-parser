"""
Models for weather data storage.
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class WeatherRecord(models.Model):
    """
    Stores weather data records from UK MetOffice.
    
    Each record represents a single data point for a specific region,
    parameter type, year, and month combination.
    """
    PARAMETER_CHOICES = [
        ('Tmax', 'Maximum Temperature'),
        ('Tmin', 'Minimum Temperature'),
        ('Tmean', 'Mean Temperature'),
        ('Sunshine', 'Sunshine Duration'),
        ('Rainfall', 'Rainfall Amount'),
    ]
    
    region = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Geographic region (e.g., UK, England, Scotland)"
    )
    parameter_type = models.CharField(
        max_length=50,
        choices=PARAMETER_CHOICES,
        db_index=True,
        help_text="Type of weather parameter being measured"
    )
    year = models.IntegerField(
        db_index=True,
        validators=[MinValueValidator(1800), MaxValueValidator(2100)],
        help_text="Year of the measurement"
    )
    month = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(12)],
        help_text="Month of the measurement (0 for annual average, 1-12 for months)"
    )
    value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Measured value (null for missing data)"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when record was created"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Timestamp when record was last updated"
    )
    
    class Meta:
        unique_together = ['region', 'parameter_type', 'year', 'month']
        indexes = [
            models.Index(fields=['region', 'parameter_type', 'year']),
            models.Index(fields=['parameter_type', 'year']),
            models.Index(fields=['year', 'month']),
        ]
        ordering = ['-year', 'month']
        verbose_name = 'Weather Record'
        verbose_name_plural = 'Weather Records'
    
    def __str__(self):
        """String representation of the weather record."""
        month_str = f"Month {self.month}" if self.month > 0 else "Annual"
        return f"{self.region} - {self.parameter_type} - {self.year} {month_str}: {self.value}"
    
    def __repr__(self):
        """Developer-friendly representation."""
        return (
            f"<WeatherRecord(region='{self.region}', "
            f"parameter_type='{self.parameter_type}', "
            f"year={self.year}, month={self.month}, value={self.value})>"
        )


class DataSource(models.Model):
    """
    Tracks data sources and their import status.
    
    Maintains a record of URLs that have been processed, their status,
    and any errors encountered during import.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
    ]
    
    url = models.URLField(
        unique=True,
        max_length=500,
        help_text="URL of the data source"
    )
    region = models.CharField(
        max_length=100,
        help_text="Region covered by this data source"
    )
    parameter_type = models.CharField(
        max_length=50,
        help_text="Parameter type in this data source"
    )
    last_fetched = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of last successful fetch"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text="Current status of the data source"
    )
    error_message = models.TextField(
        null=True,
        blank=True,
        help_text="Error message if import failed"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when source was added"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Timestamp when source was last updated"
    )
    
    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Data Source'
        verbose_name_plural = 'Data Sources'
    
    def __str__(self):
        """String representation of the data source."""
        return f"{self.region} - {self.parameter_type} ({self.status})"
    
    def __repr__(self):
        """Developer-friendly representation."""
        return (
            f"<DataSource(url='{self.url}', "
            f"region='{self.region}', "
            f"parameter_type='{self.parameter_type}', "
            f"status='{self.status}')>"
        )
