#!/bin/sh
set -eu

python manage.py migrate --noinput
python manage.py init_demo
python manage.py collectstatic --noinput
exec gunicorn brut.wsgi:application --bind 0.0.0.0:8000 --workers 2 --no-control-socket
