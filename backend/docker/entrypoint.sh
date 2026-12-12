#!/bin/sh
# Development entrypoint: apply migrations, seed synthetic dev data, run the server.
set -e
python manage.py migrate --noinput
python manage.py seed_dev
exec python manage.py runserver 0.0.0.0:8000
