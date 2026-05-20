import requests
import json

# URL base
BASE_URL = 'http://localhost:8000/api/auth'

# Credenciales
login_data = {
    'email': 'rekineke@hotmail.com',
    'password': 'Personeria1234'
}

# 1. Login para obtener token
print('🔐 Iniciando sesión...')
login_response = requests.post(f'{BASE_URL}/login/', json=login_data)

print(f'Status Code: {login_response.status_code}')
print(f'Response completa: {json.dumps(login_response.json(), indent=2, ensure_ascii=False)}')

if login_response.status_code == 200:
    response_data = login_response.json()
    
    # Buscar el token en la estructura de respuesta
    if 'access_token' in response_data:
        access_token = response_data['access_token']
    elif 'access' in response_data:
        access_token = response_data['access']
    elif 'token' in response_data:
        access_token = response_data['token']
    else:
        print('❌ No se encontró el token en la respuesta')
        exit(1)
    
    print(f'\n✅ Login exitoso')
    print(f'Token: {access_token[:50]}...')
    
    # 2. Enviar email de prueba
    print('\n📧 Enviando email de prueba tipo: bienvenida')
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    email_data = {
        'email_destino': 'rekineke@hotmail.com',
        'tipo_prueba': 'bienvenida'
    }
    
    test_response = requests.post(
        f'{BASE_URL}/test/email/',
        headers=headers,
        json=email_data
    )
    
    print(f'\nStatus Code: {test_response.status_code}')
    print(f'Response: {json.dumps(test_response.json(), indent=2, ensure_ascii=False)}')
    
else:
    print(f'❌ Error en login')
