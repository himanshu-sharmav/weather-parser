web: gunicorn uk_weather_project.wsgi:application --bind 0.0.0.0:$PORT
release: python manage.py migrate --noinput
