"""
CTMS Local Development Settings
Hỗ trợ chạy trực tiếp (SQLite) hoặc Docker (PostgreSQL).
"""
import os
from .base import *  # noqa: F401, F403

DEBUG = True

# Override database - use SQLite if no DATABASE_URL
DATABASE_URL = os.environ.get('DATABASE_URL', '')
if not DATABASE_URL or 'postgres' not in DATABASE_URL:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Email - console in dev
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Simplified static file serving
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}

# Don't require whitenoise in dev with sqlite
MIDDLEWARE = [m for m in MIDDLEWARE if 'whitenoise' not in m.lower()]
