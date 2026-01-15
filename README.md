# UK Weather API

A Django-based web application that parses, stores, and serves UK MetOffice weather data through RESTful APIs with frontend visualization.

## Features

- 📊 Parse UK MetOffice weather data files
- 💾 Store weather records in database with efficient querying
- 🔌 RESTful API for accessing weather data
- 📈 Frontend visualization with charts and tables
- 🐳 Docker containerization
- ☁️ Cloud deployment ready

## Project Structure

```
uk-weather-api/
├── weather_parser/          # Data parsing and models
│   ├── models.py           # WeatherRecord and DataSource models
│   ├── parser.py           # MetOfficeParser class
│   ├── management/         # Django management commands
│   └── tests.py            # Property-based tests
├── weather_api/            # REST API
│   ├── serializers.py      # DRF serializers
│   ├── views.py            # API viewsets
│   └── urls.py             # API URL routing
├── weather_frontend/       # Frontend views
│   ├── views.py            # Django views
│   ├── templates/          # HTML templates
│   └── static/             # CSS, JS, images
├── uk_weather_project/     # Project settings
│   └── settings/           # Split settings (base, dev, prod)
├── requirements.txt        # Python dependencies
├── Dockerfile              # Docker configuration
├── docker-compose.yml      # Docker Compose setup
└── README.md              # This file
```

## Installation

### Prerequisites

- Python 3.11+
- pip
- virtualenv (recommended)

### Local Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd uk-weather-api
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run migrations**
   ```bash
   python manage.py migrate
   ```

5. **Create superuser (optional)**
   ```bash
   python manage.py createsuperuser
   ```

6. **Run development server**
   ```bash
   python manage.py runserver
   ```

The application will be available at `http://localhost:8000`

## Usage

### Importing Weather Data

Use the management command to import data from UK MetOffice:

```bash
python manage.py import_weather_data "https://www.metoffice.gov.uk/pub/data/weather/uk/climate/datasets/Tmax/date/UK.txt" --region UK --parameter Tmax
```

**Available parameters:**
- `Tmax` - Maximum Temperature
- `Tmin` - Minimum Temperature
- `Tmean` - Mean Temperature
- `Rainfall` - Rainfall Amount
- `Sunshine` - Sunshine Duration

**Example URLs:**
- UK Tmax: `https://www.metoffice.gov.uk/pub/data/weather/uk/climate/datasets/Tmax/date/UK.txt`
- UK Tmin: `https://www.metoffice.gov.uk/pub/data/weather/uk/climate/datasets/Tmin/date/UK.txt`
- UK Rainfall: `https://www.metoffice.gov.uk/pub/data/weather/uk/climate/datasets/Rainfall/date/UK.txt`

### API Endpoints

Once the server is running, access the API at:

- **Weather Records**: `http://localhost:8000/api/weather/`
  - Filter by region: `?region=UK`
  - Filter by parameter: `?parameter_type=Tmax`
  - Filter by year range: `?year_min=2020&year_max=2023`
  - Filter by month: `?month=6`

- **Regions List**: `http://localhost:8000/api/regions/`
- **Parameters List**: `http://localhost:8000/api/parameters/`
- **Trigger Import**: `POST http://localhost:8000/api/parse/`

### Admin Interface

Access the Django admin at `http://localhost:8000/admin/` to:
- View and manage weather records
- Monitor data source import status
- Manually add/edit records

## Testing

### Run All Tests

```bash
python manage.py test
```

### Run Specific Test Module

```bash
python manage.py test weather_parser
python manage.py test weather_api
```

### Run Property-Based Tests

The project uses Hypothesis for property-based testing:

```bash
python manage.py test weather_parser.tests.WeatherRecordPropertyTests
```

## Docker Deployment

### Build and Run with Docker Compose

```bash
docker-compose up --build
```

The application will be available at `http://localhost:8000`

### Build Docker Image

```bash
docker build -t uk-weather-api .
```

### Run Docker Container

```bash
docker run -p 8000:8000 uk-weather-api
```

## Environment Variables

Configure the application using environment variables:

- `DJANGO_SETTINGS_MODULE` - Settings module (default: `uk_weather_project.settings.dev`)
- `SECRET_KEY` - Django secret key (required in production)
- `DEBUG` - Debug mode (default: `True` in dev, `False` in prod)
- `ALLOWED_HOSTS` - Comma-separated list of allowed hosts
- `DATABASE_URL` - Database connection string (for production)

## Development

### Project Settings

The project uses split settings:
- `base.py` - Common settings
- `dev.py` - Development settings (SQLite, DEBUG=True)
- `prod.py` - Production settings (PostgreSQL, DEBUG=False)

### Code Quality

- Follow PEP 8 style guide
- Write property-based tests for core logic
- Write unit tests for specific examples and edge cases
- Maintain test coverage above 80%

### Git Workflow

1. Create feature branch: `git checkout -b feature/your-feature`
2. Make changes and commit: `git commit -m "Description"`
3. Push to remote: `git push origin feature/your-feature`
4. Create pull request

## API Documentation

### Weather Records Endpoint

**GET /api/weather/**

Returns paginated list of weather records.

**Query Parameters:**
- `region` (string): Filter by region
- `parameter_type` (string): Filter by parameter type
- `year_min` (integer): Minimum year
- `year_max` (integer): Maximum year
- `month` (integer): Month (0-12, 0 for annual)
- `page` (integer): Page number
- `page_size` (integer): Results per page (default: 50)

**Response:**
```json
{
  "count": 1846,
  "next": "http://localhost:8000/api/weather/?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "region": "UK",
      "parameter_type": "Tmax",
      "year": 2023,
      "month": 1,
      "value": "8.50",
      "created_at": "2024-01-14T20:00:45.123Z",
      "updated_at": "2024-01-14T20:00:45.123Z"
    }
  ]
}
```

## Deployment

### Heroku Deployment

1. Create Heroku app: `heroku create your-app-name`
2. Add PostgreSQL: `heroku addons:create heroku-postgresql:hobby-dev`
3. Set environment variables:
   ```bash
   heroku config:set DJANGO_SETTINGS_MODULE=uk_weather_project.settings.prod
   heroku config:set SECRET_KEY=your-secret-key
   ```
4. Deploy: `git push heroku master`
5. Run migrations: `heroku run python manage.py migrate`
6. Create superuser: `heroku run python manage.py createsuperuser`

### AWS/GCP/Azure Deployment

See deployment documentation in `docs/deployment.md` (to be created)

## License

This project is created for the FarmSetu coding assignment.

## Contact

For questions or issues, please contact the development team.

## Acknowledgments

- UK MetOffice for providing open weather data
- Django and Django REST Framework communities
- Hypothesis for property-based testing framework
