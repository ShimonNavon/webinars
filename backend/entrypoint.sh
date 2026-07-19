#!/bin/sh
set -e

echo "waiting for database..."
until python manage.py migrate --check >/dev/null 2>&1 || python manage.py migrate; do
  sleep 2
done

python manage.py seed

exec gunicorn config.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers 3 \
  --access-logfile - \
  --error-logfile -
