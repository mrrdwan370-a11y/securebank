FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SECUREBANK_DEBUG=0 \
    PORT=8000

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Collect the static files at build time. A throwaway key is used only for this
# step; at runtime the key comes from SECUREBANK_SECRET_KEY or instance/secret_key.
RUN SECUREBANK_SECRET_KEY=build-only-key-for-collectstatic python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py seed_demo && gunicorn securebank.wsgi:application --bind 0.0.0.0:${PORT} --workers 2 --timeout 60"]
