import os, django, sys
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()
from rest_framework.test import APIClient
from apps.autenticacion.models import Usuario

c = APIClient(SERVER_NAME='localhost')
user = Usuario.objects.first()
if user:
    c.force_authenticate(user=user)

for url in [
    '/api/contratacion/procesos/', 
    '/api/contratacion/procesos/cdps_disponibles/', 
    '/api/contratacion/contratos/rps_disponibles/'
]:
    try:
        response = c.get(url)
        if response.status_code >= 400:
            print(f"Error {response.status_code} in {url}")
            try:
                # If DRF, response.json() might have the error traceback if DEBUG is True
                print(response.json())
            except:
                print(response.content.decode()[:5000])
        else:
            print(f"Success in {url}")
    except Exception as e:
        import traceback
        traceback.print_exc()
