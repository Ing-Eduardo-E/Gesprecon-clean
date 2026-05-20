#!/usr/bin/env bash
# Exit on error
set -o errexit

echo "🔧 Installing dependencies..."
pip install -r requirements.txt

echo "📦 Collecting static files..."
python manage.py collectstatic --no-input

echo "🔄 Checking and fixing migration inconsistencies..."
python fix_migrations.py

echo "🔄 Running database migrations..."
# Migrar en orden correcto para evitar dependencias circulares FK
python manage.py migrate contenttypes --no-input
python manage.py migrate comun --no-input
python manage.py migrate auth --no-input
python manage.py migrate autenticacion --no-input
python manage.py migrate --no-input

echo "🔐 Setting up initial roles and superadmin..."
python manage.py setup_initial_data

echo "✅ Build completed successfully!"
