import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.development')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model

User = get_user_model()

# Find a test user
user = User.objects.filter(is_active=True).first()
if not user:
    print("No hay usuario activo")
    sys.exit(1)

print(f"Usando usuario: {user.email}")

client = Client()
client.force_login(user)

endpoints = [
    '/api/nomina/catalogos/eps/',
    '/api/nomina/catalogos/fondos-pension/',
    '/api/nomina/catalogos/fondos-cesantias/',
    '/api/nomina/catalogos/cajas-compensacion/',
    '/api/nomina/catalogos/arl/',
    '/api/nomina/catalogos/bancos/',
    '/api/nomina/empleados/?page=1&page_size=5',
]

for ep in endpoints:
    try:
        resp = client.get(ep, HTTP_ACCEPT='application/json')
        status = resp.status_code
        if status == 200:
            import json
            data = json.loads(resp.content)
            count = data.get('count', data.get('total', 'N/A'))
            print(f"  OK {status} {ep} (count={count})")
        else:
            print(f"  FAIL {status} {ep}")
            print(f"    Body: {resp.content[:300]}")
    except Exception as e:
        print(f"  ERROR {ep}: {e}")
