"""
UK MetOffice weather data parser.

This module provides functionality to fetch and parse weather data
from UK MetOffice text files.
"""
import re
import time
import logging
from typing import List, Dict, Optional, Tuple
from decimal import Decimal, InvalidOperation
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


logger = logging.getLogger(__name__)


class MetOfficeParser:
    """
    Parser for UK MetOffice weather data files.
    
    Handles fetching data from URLs and parsing the text format
    into structured weather records.
    """
    
    def __init__(self, max_retries: int = 3, backoff_factor: float = 0.5):
        """
        Initialize the parser with retry configuration.
        
        Args:
            max_retries: Maximum number of retry attempts for failed requests
            backoff_factor: Backoff factor for exponential retry delay
        """
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self._session = None
    
    def _get_session(self) -> requests.Session:
        """
        Get or create a requests session with retry logic.
        
        Returns:
            Configured requests session
        """
        if self._session is None:
            self._session = requests.Session()
            
            # Configure retry strategy
            retry_strategy = Retry(
                total=self.max_retries,
                backoff_factor=self.backoff_factor,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["HEAD", "GET", "OPTIONS"]
            )
            
            adapter = HTTPAdapter(max_retries=retry_strategy)
            self._session.mount("http://", adapter)
            self._session.mount("https://", adapter)
        
        return self._session
    
    def fetch_data(self, url: str, timeout: int = 30) -> str:
        """
        Fetch raw text data from a URL with retry logic.
        
        Args:
            url: URL of the data source
            timeout: Request timeout in seconds
        
        Returns:
            Raw text content from the URL
        
        Raises:
            requests.RequestException: If fetching fails after all retries
        """
        session = self._get_session()
        
        try:
            logger.info(f"Fetching data from {url}")
            response = session.get(url, timeout=timeout)
            response.raise_for_status()
            
            logger.info(f"Successfully fetched {len(response.text)} characters from {url}")
            return response.text
            
        except requests.RequestException as e:
            logger.error(f"Failed to fetch data from {url}: {e}")
            raise
    
    def extract_metadata(self, content: str) -> Dict[str, str]:
        """
        Extract metadata (region and parameter) from file content.
        
        The UK MetOffice files typically have metadata in the first few lines
        or can be inferred from the URL/filename.
        
        Args:
            content: Raw text content
        
        Returns:
            Dictionary with 'region' and 'parameter_type' keys
        """
        metadata = {
            'region': 'Unknown',
            'parameter_type': 'Unknown'
        }
        
        lines = content.strip().split('\n')
        if not lines:
            return metadata
        
        # Try to extract from first few lines
        # MetOffice files often have format like "UK Tmax" or similar
        for line in lines[:5]:
            line = line.strip()
            
            # Look for region indicators
            if any(region in line.upper() for region in ['UK', 'ENGLAND', 'SCOTLAND', 'WALES', 'NORTHERN IRELAND']):
                # Extract region
                for region in ['UK', 'England', 'Scotland', 'Wales', 'Northern Ireland']:
                    if region.upper() in line.upper():
                        metadata['region'] = region
                        break
            
            # Look for parameter indicators
            if any(param in line for param in ['Tmax', 'Tmin', 'Tmean', 'Rainfall', 'Sunshine']):
                for param in ['Tmax', 'Tmin', 'Tmean', 'Rainfall', 'Sunshine']:
                    if param in line:
                        metadata['parameter_type'] = param
                        break
        
        return metadata
    
    def parse_time_series(self, lines: List[str]) -> List[Dict]:
        """
        Parse time series data lines into structured records.
        
        Expected format:
        YEAR  JAN  FEB  MAR  APR  MAY  JUN  JUL  AUG  SEP  OCT  NOV  DEC  ANN
        2023  5.2  6.1  8.3  10.5 14.2 17.1 19.3 18.9 15.6 11.2 7.8  5.9  11.7
        
        Args:
            lines: List of data lines to parse
        
        Returns:
            List of dictionaries with year, month, and value
        """
        records = []
        
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            
            # Skip empty lines and header lines
            if not line or 'JAN' in line.upper() or 'YEAR' in line.upper():
                continue
            
            # Split by whitespace
            parts = line.split()
            
            # Need at least year + 12 months (+ optional annual)
            if len(parts) < 13:
                logger.warning(f"Line {line_num}: Insufficient data columns, skipping: {line}")
                continue
            
            try:
                year = int(parts[0])
                
                # Parse monthly values (columns 1-12)
                for month_idx in range(12):
                    month = month_idx + 1
                    value_str = parts[month_idx + 1]
                    
                    # Parse value, handling missing data markers
                    value = self._parse_value(value_str)
                    
                    records.append({
                        'year': year,
                        'month': month,
                        'value': value
                    })
                
                # Parse annual value if present (column 13)
                if len(parts) >= 14:
                    annual_value = self._parse_value(parts[13])
                    records.append({
                        'year': year,
                        'month': 0,  # 0 indicates annual average
                        'value': annual_value
                    })
                
            except (ValueError, IndexError) as e:
                logger.warning(f"Line {line_num}: Error parsing line, skipping: {line}. Error: {e}")
                continue
        
        return records
    
    def _parse_value(self, value_str: str) -> Optional[Decimal]:
        """
        Parse a value string into a Decimal, handling missing data markers.
        
        Args:
            value_str: String representation of the value
        
        Returns:
            Decimal value or None for missing data
        """
        # Handle missing data markers
        if value_str in ['---', 'N/A', 'NA', '', '*']:
            return None
        
        try:
            return Decimal(value_str)
        except (InvalidOperation, ValueError):
            logger.warning(f"Could not parse value: {value_str}")
            return None
    
    def parse_file(self, content: str) -> Tuple[Dict[str, str], List[Dict]]:
        """
        Parse complete file content into metadata and records.
        
        Args:
            content: Raw text content from file
        
        Returns:
            Tuple of (metadata dict, list of record dicts)
        """
        # Extract metadata
        metadata = self.extract_metadata(content)
        
        # Split into lines
        lines = content.strip().split('\n')
        
        # Parse time series data
        records = self.parse_time_series(lines)
        
        logger.info(f"Parsed {len(records)} records for {metadata['region']} - {metadata['parameter_type']}")
        
        return metadata, records
