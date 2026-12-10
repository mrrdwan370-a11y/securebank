web: python manage.py collectstatic --noinput && python manage.py migrate --noinput && python manage.py seed_demo && gunicorn securebank.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 60
