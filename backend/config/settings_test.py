"""
Configuración de settings específica para tests.

Usa PostgreSQL real con BD temporal `test_<DB_NAME>` que pytest-django crea
automáticamente con `--create-db` y elimina al final.

No se usa SQLite porque varias migraciones del proyecto dependen de
extensiones PostgreSQL (p.ej. comun.0007 unaccent), tipos JSONB y
constraints específicos.
"""

import os

from .settings import *  # NOQA: F403,F401

# Base de datos: PostgreSQL real (test_gesprecon_db se crea automáticamente).
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME', 'gesprecon_db'),
        'USER': os.environ.get('DB_USER', 'postgres'),
        'PASSWORD': os.environ.get('DB_PASSWORD', 'root123'),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '5432'),
        'TEST': {
            'NAME': 'test_gesprecon_db',
        },
    }
}

# Deshabilitar caché para tests
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.dummy.DummyCache',
    }
}

# Acelerar hashing de passwords en tests
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]
