"""
Django management command to import weather data from UK MetOffice.
"""
import logging
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.db import transaction
from weather_parser.parser import MetOfficeParser
from weather_parser.models import WeatherRecord, DataSource


logger = logging.getLogger(__name__)


class Command(BaseCommand):
    """
    Management command to import weather data from a URL.
    
    Usage:
        python manage.py import_weather_data <url>
        python manage.py import_weather_data <url> --region UK --parameter Tmax
    """
    
    help = 'Import weather data from UK MetOffice URL'
    
    def add_arguments(self, parser):
        """Add command arguments."""
        parser.add_argument(
            'url',
            type=str,
            help='URL of the UK MetOffice data file'
        )
        parser.add_argument(
            '--region',
            type=str,
            default=None,
            help='Override region (will be auto-detected if not provided)'
        )
        parser.add_argument(
            '--parameter',
            type=str,
            default=None,
            help='Override parameter type (will be auto-detected if not provided)'
        )
        parser.add_argument(
            '--skip-existing',
            action='store_true',
            help='Skip if this URL has already been successfully imported'
        )
    
    def handle(self, *args, **options):
        """Execute the command."""
        url = options['url']
        region_override = options.get('region')
        parameter_override = options.get('parameter')
        skip_existing = options.get('skip_existing', False)
        
        self.stdout.write(f"Importing weather data from: {url}")
        
        # Check if URL already exists and was successful
        if skip_existing:
            existing = DataSource.objects.filter(url=url, status='success').first()
            if existing:
                self.stdout.write(
                    self.style.WARNING(
                        f"URL already imported successfully on {existing.last_fetched}. Skipping."
                    )
                )
                return
        
        # Create or get data source record
        data_source, created = DataSource.objects.get_or_create(
            url=url,
            defaults={
                'region': region_override or 'Unknown',
                'parameter_type': parameter_override or 'Unknown',
                'status': 'pending'
            }
        )
        
        if not created:
            self.stdout.write(f"Updating existing data source (ID: {data_source.id})")
        
        # Initialize parser
        parser = MetOfficeParser()
        
        try:
            # Fetch data
            self.stdout.write("Fetching data...")
            content = parser.fetch_data(url)
            
            # Parse data
            self.stdout.write("Parsing data...")
            metadata, records = parser.parse_file(content)
            
            # Override metadata if provided
            if region_override:
                metadata['region'] = region_override
            if parameter_override:
                metadata['parameter_type'] = parameter_override
            
            self.stdout.write(
                f"Found {len(records)} records for {metadata['region']} - {metadata['parameter_type']}"
            )
            
            # Import records with transaction
            self.stdout.write("Importing records to database...")
            imported_count = 0
            updated_count = 0
            error_count = 0
            
            with transaction.atomic():
                for record_data in records:
                    try:
                        record, created = WeatherRecord.objects.update_or_create(
                            region=metadata['region'],
                            parameter_type=metadata['parameter_type'],
                            year=record_data['year'],
                            month=record_data['month'],
                            defaults={'value': record_data['value']}
                        )
                        
                        if created:
                            imported_count += 1
                        else:
                            updated_count += 1
                            
                    except Exception as e:
                        error_count += 1
                        logger.error(f"Error importing record {record_data}: {e}")
                
                # Update data source status
                data_source.region = metadata['region']
                data_source.parameter_type = metadata['parameter_type']
                data_source.status = 'success'
                data_source.last_fetched = timezone.now()
                data_source.error_message = None
                data_source.save()
            
            # Report results
            self.stdout.write(
                self.style.SUCCESS(
                    f"\nImport completed successfully!\n"
                    f"  - New records: {imported_count}\n"
                    f"  - Updated records: {updated_count}\n"
                    f"  - Errors: {error_count}\n"
                    f"  - Total processed: {len(records)}"
                )
            )
            
        except Exception as e:
            # Update data source with error
            data_source.status = 'failed'
            data_source.error_message = str(e)
            data_source.save()
            
            error_msg = f"Failed to import data: {e}"
            logger.error(error_msg)
            raise CommandError(error_msg)
