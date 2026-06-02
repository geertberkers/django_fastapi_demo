FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p /app/data

# Run migrations and seed data, then start Gunicorn
CMD ["sh", "-c", "python manage.py migrate && python manage.py seed_books && gunicorn bookstore.wsgi:application --bind 0.0.0.0:8000 --workers 2"]
