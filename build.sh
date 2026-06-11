#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

echo "=== Installing dependencies ==="
python3 -m pip install -r requirements.txt

echo "=== Running Database Migrations ==="
python3 manage.py migrate --noinput

echo "=== Collecting Static Files ==="
python3 manage.py collectstatic --noinput --clear

echo "=== Build Completed Successfully ==="
