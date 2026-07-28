#!/bin/bash
set -e

echo "=== CTMS Entrypoint ==="

# Wait for database
echo "Waiting for database..."
while ! python -c "
import os, dj_database_url, psycopg
db = dj_database_url.parse(os.environ.get('DATABASE_URL', ''))
conn = psycopg.connect(host=db['HOST'], port=db['PORT'], user=db['USER'], password=db['PASSWORD'], dbname=db['NAME'])
conn.close()
" 2>/dev/null; do
    echo "Database not ready, waiting..."
    sleep 2
done
echo "Database is ready!"

# Run migrations
echo "Running migrations..."
python manage.py migrate --noinput

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput 2>/dev/null || true

# Create superuser if not exists
echo "Creating superuser if needed..."
python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
import os
username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin')
email = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'admin@ctms.local')
password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', 'admin123')
if not User.objects.filter(username=username).exists():
    user = User.objects.create_superuser(username=username, email=email, password=password)
    user.full_name = 'Quản trị viên'
    user.role = 'OWNER'
    user.save()
    print(f'Superuser {username} created.')
else:
    print(f'Superuser {username} already exists.')
" 2>/dev/null || true

# Load seed data if available
if [ "$LOAD_SEED_DATA" = "true" ]; then
    echo "Loading seed data..."
    python manage.py loaddata seed_data 2>/dev/null || python manage.py seed_demo_data 2>/dev/null || true
fi

echo "=== Starting server ==="
exec "$@"
