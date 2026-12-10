#!/bin/sh
set -e

echo "==> [entrypoint] Ejecutando migraciones..."
python manage.py migrate --noinput

echo "==> [entrypoint] Recolectando estáticos..."
python manage.py collectstatic --noinput --clear

echo "==> [entrypoint] Iniciando Gunicorn..."
exec gunicorn core.wsgi --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 120 --log-file - --access-logfile -