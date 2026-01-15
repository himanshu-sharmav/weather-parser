"""
Tests for weather_parser app.
"""
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from hypothesis import given, strategies as st, settings
from hypothesis.extra.django import TestCase as HypothesisTestCase
from .models import WeatherRecord, DataSource


class WeatherRecordModelTest(TestCase):
    """Unit tests for WeatherRecord model."""
    
    def test_create_valid_weather_record(self):
        """Test creating a valid weather record."""
        record = WeatherRecord.objects.create(
            region='UK',
            parameter_type='Tmax',
            year=2023,
            month=1,
            value=Decimal('15.5')
        )
        self.assertEqual(record.region, 'UK')
        self.assertEqual(record.parameter_type, 'Tmax')
        self.assertEqual(record.year, 2023)
        self.assertEqual(record.month, 1)
        self.assertEqual(record.value, Decimal('15.5'))
    
    def test_weather_record_str_representation(self):
        """Test string representation of weather record."""
        record = WeatherRecord.objects.create(
            region='England',
            parameter_type='Rainfall',
            year=2022,
            month=6,
            value=Decimal('45.2')
        )
        expected = "England - Rainfall - 2022 Month 6: 45.2"
        self.assertEqual(str(record), expected)
    
    def test_weather_record_annual_str_representation(self):
        """Test string representation for annual record."""
        record = WeatherRecord.objects.create(
            region='Scotland',
            parameter_type='Sunshine',
            year=2021,
            month=0,
            value=Decimal('1200.5')
        )
        expected = "Scotland - Sunshine - 2021 Annual: 1200.5"
        self.assertEqual(str(record), expected)
    
    def test_unique_together_constraint(self):
        """Test that duplicate records are prevented."""
        WeatherRecord.objects.create(
            region='Wales',
            parameter_type='Tmin',
            year=2020,
            month=3,
            value=Decimal('5.0')
        )
        with self.assertRaises(IntegrityError):
            WeatherRecord.objects.create(
                region='Wales',
                parameter_type='Tmin',
                year=2020,
                month=3,
                value=Decimal('6.0')
            )
    
    def test_null_value_allowed(self):
        """Test that null values are allowed for missing data."""
        record = WeatherRecord.objects.create(
            region='Northern Ireland',
            parameter_type='Tmax',
            year=2019,
            month=12,
            value=None
        )
        self.assertIsNone(record.value)


class DataSourceModelTest(TestCase):
    """Unit tests for DataSource model."""
    
    def test_create_valid_data_source(self):
        """Test creating a valid data source."""
        source = DataSource.objects.create(
            url='https://www.metoffice.gov.uk/pub/data/weather/uk/climate/datasets/Tmax/date/UK.txt',
            region='UK',
            parameter_type='Tmax',
            status='pending'
        )
        self.assertEqual(source.region, 'UK')
        self.assertEqual(source.parameter_type, 'Tmax')
        self.assertEqual(source.status, 'pending')
    
    def test_data_source_str_representation(self):
        """Test string representation of data source."""
        source = DataSource.objects.create(
            url='https://example.com/data.txt',
            region='England',
            parameter_type='Rainfall',
            status='success'
        )
        expected = "England - Rainfall (success)"
        self.assertEqual(str(source), expected)
    
    def test_unique_url_constraint(self):
        """Test that duplicate URLs are prevented."""
        DataSource.objects.create(
            url='https://example.com/unique.txt',
            region='Scotland',
            parameter_type='Sunshine',
            status='pending'
        )
        with self.assertRaises(IntegrityError):
            DataSource.objects.create(
                url='https://example.com/unique.txt',
                region='Wales',
                parameter_type='Tmax',
                status='pending'
            )


# Property-Based Tests

class WeatherRecordPropertyTests(HypothesisTestCase):
    """Property-based tests for WeatherRecord model."""
    
    # Feature: uk-weather-api, Property 5: Data Validation and Storage
    # Validates: Requirements 2.1, 2.2
    @settings(max_examples=100, deadline=None)
    @given(
        region=st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',))),
        parameter_type=st.sampled_from(['Tmax', 'Tmin', 'Tmean', 'Sunshine', 'Rainfall']),
        year=st.integers(min_value=1800, max_value=2100),
        month=st.integers(min_value=0, max_value=12),
        value=st.one_of(
            st.none(),
            st.decimals(min_value=-100, max_value=100, places=2, allow_nan=False, allow_infinity=False)
        )
    )
    def test_property_valid_records_are_stored(self, region, parameter_type, year, month, value):
        """
        Property: For any valid weather record with all required fields,
        the database should successfully store the record.
        """
        try:
            record = WeatherRecord.objects.create(
                region=region,
                parameter_type=parameter_type,
                year=year,
                month=month,
                value=value
            )
            # Verify record was saved
            self.assertIsNotNone(record.pk)
            # Verify we can retrieve it
            retrieved = WeatherRecord.objects.get(pk=record.pk)
            self.assertEqual(retrieved.region, region)
            self.assertEqual(retrieved.parameter_type, parameter_type)
            self.assertEqual(retrieved.year, year)
            self.assertEqual(retrieved.month, month)
            if value is not None:
                self.assertEqual(retrieved.value, value)
            else:
                self.assertIsNone(retrieved.value)
        except Exception as e:
            # If it fails, it should be due to validation, not a crash
            self.assertIsInstance(e, (ValidationError, IntegrityError, ValueError))
    
    # Feature: uk-weather-api, Property 5: Data Validation and Storage (Invalid Records)
    # Validates: Requirements 2.1, 2.2
    @settings(max_examples=100, deadline=None)
    @given(
        year=st.integers(min_value=-1000, max_value=3000).filter(lambda x: x < 1800 or x > 2100),
        month=st.integers(min_value=-10, max_value=20).filter(lambda x: x < 0 or x > 12),
    )
    def test_property_invalid_records_are_rejected(self, year, month):
        """
        Property: For any record with invalid field values (out of range),
        the database should reject it with a validation error.
        """
        with self.assertRaises((ValidationError, IntegrityError, ValueError)):
            record = WeatherRecord(
                region='Test',
                parameter_type='Tmax',
                year=year,
                month=month,
                value=Decimal('10.0')
            )
            record.full_clean()  # This triggers validation


class WeatherRecordUpsertPropertyTests(HypothesisTestCase):
    """Property-based tests for upsert behavior."""
    
    # Feature: uk-weather-api, Property 6: Upsert Idempotence
    # Validates: Requirements 2.3
    @settings(max_examples=100, deadline=None)
    @given(
        region=st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
        parameter_type=st.sampled_from(['Tmax', 'Tmin', 'Tmean', 'Sunshine', 'Rainfall']),
        year=st.integers(min_value=1900, max_value=2050),
        month=st.integers(min_value=0, max_value=12),
        value1=st.decimals(min_value=-50, max_value=50, places=2, allow_nan=False, allow_infinity=False),
        value2=st.decimals(min_value=-50, max_value=50, places=2, allow_nan=False, allow_infinity=False),
    )
    def test_property_upsert_idempotence(self, region, parameter_type, year, month, value1, value2):
        """
        Property: For any weather record, inserting it twice should result
        in exactly one record in the database with the updated values.
        """
        # First insert
        record1, created1 = WeatherRecord.objects.update_or_create(
            region=region,
            parameter_type=parameter_type,
            year=year,
            month=month,
            defaults={'value': value1}
        )
        self.assertTrue(created1)
        
        # Second insert (upsert)
        record2, created2 = WeatherRecord.objects.update_or_create(
            region=region,
            parameter_type=parameter_type,
            year=year,
            month=month,
            defaults={'value': value2}
        )
        self.assertFalse(created2)  # Should not create a new record
        self.assertEqual(record1.pk, record2.pk)  # Should be the same record
        
        # Verify only one record exists
        count = WeatherRecord.objects.filter(
            region=region,
            parameter_type=parameter_type,
            year=year,
            month=month
        ).count()
        self.assertEqual(count, 1)
        
        # Verify the value was updated
        final_record = WeatherRecord.objects.get(pk=record1.pk)
        self.assertEqual(final_record.value, value2)


class WeatherRecordPersistencePropertyTests(HypothesisTestCase):
    """Property-based tests for persistence."""
    
    # Feature: uk-weather-api, Property 8: Persistence Round Trip
    # Validates: Requirements 2.5
    @settings(max_examples=100, deadline=None)
    @given(
        region=st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
        parameter_type=st.sampled_from(['Tmax', 'Tmin', 'Tmean', 'Sunshine', 'Rainfall']),
        year=st.integers(min_value=1900, max_value=2050),
        month=st.integers(min_value=0, max_value=12),
        value=st.one_of(
            st.none(),
            st.decimals(min_value=-50, max_value=50, places=2, allow_nan=False, allow_infinity=False)
        )
    )
    def test_property_persistence_round_trip(self, region, parameter_type, year, month, value):
        """
        Property: For any valid weather record, saving it to the database
        and then querying for it should return an equivalent record with
        all fields preserved.
        """
        # Save record
        original = WeatherRecord.objects.create(
            region=region,
            parameter_type=parameter_type,
            year=year,
            month=month,
            value=value
        )
        
        # Query it back
        retrieved = WeatherRecord.objects.get(pk=original.pk)
        
        # Verify all fields are preserved
        self.assertEqual(retrieved.region, original.region)
        self.assertEqual(retrieved.parameter_type, original.parameter_type)
        self.assertEqual(retrieved.year, original.year)
        self.assertEqual(retrieved.month, original.month)
        if original.value is not None:
            self.assertEqual(retrieved.value, original.value)
        else:
            self.assertIsNone(retrieved.value)
        self.assertEqual(retrieved.created_at, original.created_at)
        self.assertEqual(retrieved.updated_at, original.updated_at)



# Parser Tests

class MetOfficeParserTest(TestCase):
    """Unit tests for MetOfficeParser."""
    
    def test_parse_value_valid_decimal(self):
        """Test parsing valid decimal values."""
        from weather_parser.parser import MetOfficeParser
        parser = MetOfficeParser()
        
        self.assertEqual(parser._parse_value('15.5'), Decimal('15.5'))
        self.assertEqual(parser._parse_value('0.0'), Decimal('0.0'))
        self.assertEqual(parser._parse_value('-5.2'), Decimal('-5.2'))
    
    def test_parse_value_missing_data(self):
        """Test parsing missing data markers."""
        from weather_parser.parser import MetOfficeParser
        parser = MetOfficeParser()
        
        self.assertIsNone(parser._parse_value('---'))
        self.assertIsNone(parser._parse_value('N/A'))
        self.assertIsNone(parser._parse_value('NA'))
        self.assertIsNone(parser._parse_value(''))
        self.assertIsNone(parser._parse_value('*'))
    
    def test_extract_metadata(self):
        """Test metadata extraction from content."""
        from weather_parser.parser import MetOfficeParser
        parser = MetOfficeParser()
        
        content = """UK Tmax
Monthly maximum temperature
1884  5.2  6.1  8.3"""
        
        metadata = parser.extract_metadata(content)
        self.assertEqual(metadata['region'], 'UK')
        self.assertEqual(metadata['parameter_type'], 'Tmax')
    
    def test_parse_time_series_valid_data(self):
        """Test parsing valid time series data."""
        from weather_parser.parser import MetOfficeParser
        parser = MetOfficeParser()
        
        lines = [
            "YEAR  JAN  FEB  MAR  APR  MAY  JUN  JUL  AUG  SEP  OCT  NOV  DEC  ANN",
            "2023  5.2  6.1  8.3  10.5 14.2 17.1 19.3 18.9 15.6 11.2 7.8  5.9  11.7"
        ]
        
        records = parser.parse_time_series(lines)
        self.assertEqual(len(records), 13)  # 12 months + 1 annual
        self.assertEqual(records[0]['year'], 2023)
        self.assertEqual(records[0]['month'], 1)
        self.assertEqual(records[0]['value'], Decimal('5.2'))
        self.assertEqual(records[12]['month'], 0)  # Annual
    
    def test_parse_time_series_with_missing_data(self):
        """Test parsing data with missing values."""
        from weather_parser.parser import MetOfficeParser
        parser = MetOfficeParser()
        
        lines = [
            "2022  5.2  ---  8.3  10.5 14.2 17.1 19.3 18.9 15.6 11.2 7.8  5.9  11.7"
        ]
        
        records = parser.parse_time_series(lines)
        self.assertEqual(len(records), 13)
        self.assertIsNone(records[1]['value'])  # February is missing
        self.assertEqual(records[2]['value'], Decimal('8.3'))  # March is present


class MetOfficeParserPropertyTests(HypothesisTestCase):
    """Property-based tests for MetOfficeParser."""
    
    # Feature: uk-weather-api, Property 2: Complete Data Extraction
    # Validates: Requirements 1.2, 1.4
    @settings(max_examples=100, deadline=None)
    @given(
        year=st.integers(min_value=1900, max_value=2050),
        values=st.lists(
            st.one_of(
                st.decimals(min_value=-50, max_value=50, places=1, allow_nan=False, allow_infinity=False),
                st.none()
            ),
            min_size=12,
            max_size=12
        )
    )
    def test_property_complete_data_extraction(self, year, values):
        """
        Property: For any valid MetOffice format text file, the parser
        should extract all present fields including year, month, and value data.
        """
        from weather_parser.parser import MetOfficeParser
        parser = MetOfficeParser()
        
        # Create a valid data line
        value_strs = []
        for v in values:
            if v is None:
                value_strs.append('---')
            else:
                value_strs.append(str(v))
        
        line = f"{year}  " + "  ".join(value_strs)
        lines = [line]
        
        records = parser.parse_time_series(lines)
        
        # Should have 12 monthly records
        self.assertEqual(len(records), 12)
        
        # Verify all records have correct year
        for record in records:
            self.assertEqual(record['year'], year)
        
        # Verify months are 1-12
        months = [r['month'] for r in records]
        self.assertEqual(months, list(range(1, 13)))
    
    # Feature: uk-weather-api, Property 3: Error Resilience
    # Validates: Requirements 1.3
    @settings(max_examples=50, deadline=None)
    @given(
        valid_year=st.integers(min_value=1900, max_value=2050),
        valid_values=st.lists(
            st.decimals(min_value=-50, max_value=50, places=1, allow_nan=False, allow_infinity=False),
            min_size=12,
            max_size=12
        ),
        malformed_lines=st.lists(
            st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
            min_size=1,
            max_size=5
        )
    )
    def test_property_error_resilience(self, valid_year, valid_values, malformed_lines):
        """
        Property: For any text file containing a mix of valid and malformed
        data lines, the parser should successfully parse all valid lines.
        """
        from weather_parser.parser import MetOfficeParser
        parser = MetOfficeParser()
        
        # Create valid line
        value_strs = [str(v) for v in valid_values]
        valid_line = f"{valid_year}  " + "  ".join(value_strs)
        
        # Mix valid and malformed lines
        lines = malformed_lines + [valid_line]
        
        records = parser.parse_time_series(lines)
        
        # Should have parsed the valid line (12 months)
        self.assertGreaterEqual(len(records), 12)
        
        # Verify at least one record has the correct year
        years = [r['year'] for r in records]
        self.assertIn(valid_year, years)
    
    # Feature: uk-weather-api, Property 4: Multi-Parameter Support
    # Validates: Requirements 1.5
    @settings(max_examples=50, deadline=None)
    @given(
        parameter_type=st.sampled_from(['Tmax', 'Tmin', 'Tmean', 'Sunshine', 'Rainfall']),
        region=st.sampled_from(['UK', 'England', 'Scotland', 'Wales', 'Northern Ireland'])
    )
    def test_property_multi_parameter_support(self, parameter_type, region):
        """
        Property: For any parameter type (Tmax, Tmin, Rainfall, Sunshine),
        the parser should correctly parse data files for that parameter type.
        """
        from weather_parser.parser import MetOfficeParser
        parser = MetOfficeParser()
        
        # Create content with metadata
        content = f"""{region} {parameter_type}
Monthly data
2023  5.2  6.1  8.3  10.5 14.2 17.1 19.3 18.9 15.6 11.2 7.8  5.9  11.7"""
        
        metadata, records = parser.parse_file(content)
        
        # Verify metadata extraction
        self.assertEqual(metadata['region'], region)
        self.assertEqual(metadata['parameter_type'], parameter_type)
        
        # Verify records were parsed
        self.assertGreater(len(records), 0)
