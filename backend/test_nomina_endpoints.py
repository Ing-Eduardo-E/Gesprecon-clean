"""
Script de diagnóstico para endpoints de nómina
"""
import os
import sys
import traceback
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.development')

# Add the backend directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

django.setup()

from rest_framework.test import APIClient
from django.contrib.auth import get_user_model

User = get_user_model()

endpoints = [
    '/api/nomina/catalogos/eps/',
    '/api/nomina/catalogos/fondos-pension/',
    '/api/nomina/catalogos/fondos-cesantias/',
    '/api/nomina/catalogos/cajas-compensacion/',
    '/api/nomina/catalogos/arl/',
    '/api/nomina/catalogos/bancos/',
    '/api/nomina/empleados/',
]

try:
    user = User.objects.filter(is_active=True).first()
    if not user:
        print("ERROR: No active users found")
        sys.exit(1)
    
    print(f"Testing with user: {getattr(user, 'email', user.pk)}, empresa: {getattr(user, 'empresa', 'N/A')}")
    print("=" * 60)
    
    client = APIClient()
    client.force_authenticate(user=user)
    
    for endpoint in endpoints:
        try:
            response = client.get(endpoint)
            if response.status_code == 200:
                count = len(response.data.get('results', response.data)) if hasattr(response.data, 'get') else len(response.data)
                print(f"OK  {endpoint} -> {response.status_code} ({count} items)")
            else:
                print(f"ERR {endpoint} -> {response.status_code}")
                print(f"    Data: {response.data}")
        except Exception as e:
            print(f"EXC {endpoint} -> EXCEPTION:")
            traceback.print_exc()

except Exception as e:
    print("FATAL ERROR:")
    traceback.print_exc()
