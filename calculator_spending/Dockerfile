FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Системные зависимости для psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Не запускаем от root
RUN useradd -m -r appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8093

# exec-form: Gunicorn становится PID 1, корректно ловит SIGTERM [citation:5][citation:14]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8093", "--workers", "3"]
