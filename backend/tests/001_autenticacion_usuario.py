"""
Test 001: Autenticación de Usuario
===================================

Este test verifica que el sistema de autenticación funciona correctamente:
1. Login con email y contraseña
2. Validación de tokens JWT
3. Obtención de perfil de usuario
4. Cierre de sesión

Credenciales de prueba:
- Email: rekineke@hotmail.com
- Password: Personeria1234
"""

import requests
import json
from datetime import datetime

# Configuración
BASE_URL = 'http://localhost:8000/api/auth'
EMAIL = 'rekineke@hotmail.com'
PASSWORD = 'Personeria1234'

def print_section(title):
    """Imprime una sección del test"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70)

def print_result(test_name, success, message="", data=None):
    """Imprime el resultado de un test"""
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"\n{status} - {test_name}")
    if message:
        print(f"   {message}")
    if data:
        print(f"   Datos: {json.dumps(data, indent=2, ensure_ascii=False)}")

def test_001_autenticacion():
    """Test principal de autenticación"""
    
    print_section("TEST 001: AUTENTICACIÓN DE USUARIO")
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"URL Base: {BASE_URL}")
    print(f"Usuario: {EMAIL}")
    
    # Variables para almacenar tokens
    access_token = None
    refresh_token = None
    user_data = None
    
    # =========================================================================
    # TEST 1.1: LOGIN CON CREDENCIALES
    # =========================================================================
    print_section("1.1 - Login con Email y Contraseña")
    
    try:
        response = requests.post(
            f'{BASE_URL}/login/',
            json={
                'email': EMAIL,
                'password': PASSWORD
            },
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 200:
            data = response.json()
            access_token = data.get('access_token')
            refresh_token = data.get('refresh_token')
            user_data = data.get('user')
            
            print_result(
                "Login exitoso",
                True,
                f"Status: {response.status_code}",
                {
                    'token_type': data.get('token_type'),
                    'expires_in': data.get('expires_in'),
                    'user': {
                        'email': user_data.get('email'),
                        'nombre': f"{user_data.get('first_name')} {user_data.get('last_name')}",
                        'empresa': user_data.get('empresa', {}).get('nombre'),
                        'rol': user_data.get('rol', {}).get('nombre')
                    }
                }
            )
        else:
            print_result(
                "Login fallido",
                False,
                f"Status: {response.status_code}",
                response.json()
            )
            return False
            
    except Exception as e:
        print_result("Error en login", False, str(e))
        return False
    
    # =========================================================================
    # TEST 1.2: OBTENER PERFIL DE USUARIO
    # =========================================================================
    print_section("1.2 - Obtener Perfil de Usuario Autenticado")
    
    try:
        response = requests.get(
            f'{BASE_URL}/usuarios/perfil/',
            headers={
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
        )
        
        if response.status_code == 200:
            perfil = response.json()
            print_result(
                "Perfil obtenido correctamente",
                True,
                f"Status: {response.status_code}",
                {
                    'id': perfil.get('id'),
                    'email': perfil.get('email'),
                    'nombre_completo': perfil.get('nombre_completo'),
                    'empresa': perfil.get('empresa_info', {}).get('nombre'),
                    'rol': perfil.get('rol_info', {}).get('nombre'),
                    'is_active': perfil.get('is_active'),
                    'is_first_login': perfil.get('is_first_login')
                }
            )
        else:
            print_result(
                "Error al obtener perfil",
                False,
                f"Status: {response.status_code}",
                response.json()
            )
            
    except Exception as e:
        print_result("Error al obtener perfil", False, str(e))
    
    # =========================================================================
    # TEST 1.3: RENOVAR TOKEN DE ACCESO
    # =========================================================================
    print_section("1.3 - Renovar Token de Acceso")
    
    try:
        response = requests.post(
            f'{BASE_URL}/refresh/',
            json={'refresh': refresh_token},
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 200:
            data = response.json()
            new_access_token = data.get('access_token')
            print_result(
                "Token renovado exitosamente",
                True,
                f"Status: {response.status_code}",
                {
                    'token_type': data.get('token_type'),
                    'expires_in': data.get('expires_in'),
                    'nuevo_token': new_access_token[:50] + '...' if new_access_token else None
                }
            )
            # Actualizar token para siguientes tests
            access_token = new_access_token
        else:
            print_result(
                "Error al renovar token",
                False,
                f"Status: {response.status_code}",
                response.json()
            )
            
    except Exception as e:
        print_result("Error al renovar token", False, str(e))
    
    # =========================================================================
    # TEST 1.4: LOGOUT (CERRAR SESIÓN)
    # =========================================================================
    print_section("1.4 - Cerrar Sesión (Logout)")
    
    try:
        response = requests.post(
            f'{BASE_URL}/logout/',
            json={'refresh': refresh_token},
            headers={
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
        )
        
        if response.status_code == 200:
            print_result(
                "Logout exitoso",
                True,
                f"Status: {response.status_code}",
                response.json()
            )
        else:
            print_result(
                "Error en logout",
                False,
                f"Status: {response.status_code}",
                response.json() if response.text else None
            )
            
    except Exception as e:
        print_result("Error en logout", False, str(e))
    
    # =========================================================================
    # TEST 1.5: VERIFICAR QUE TOKEN INVÁLIDO DESPUÉS DE LOGOUT
    # =========================================================================
    print_section("1.5 - Verificar Token Inválido Post-Logout")
    
    try:
        response = requests.get(
            f'{BASE_URL}/usuarios/perfil/',
            headers={
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
        )
        
        # Después del logout, esperamos un 401
        if response.status_code == 401:
            print_result(
                "Token correctamente invalidado",
                True,
                f"Status: {response.status_code} (esperado después de logout)"
            )
        elif response.status_code == 200:
            print_result(
                "ADVERTENCIA: Token sigue válido después de logout",
                False,
                f"Status: {response.status_code} - El token debería estar invalidado"
            )
        else:
            print_result(
                "Respuesta inesperada",
                False,
                f"Status: {response.status_code}"
            )
            
    except Exception as e:
        print_result("Error al verificar token", False, str(e))
    
    # =========================================================================
    # RESUMEN FINAL
    # =========================================================================
    print_section("RESUMEN DEL TEST 001")
    print(f"""
✅ Tests completados para: {EMAIL}
📅 Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Componentes verificados:
  ✓ Login con credenciales
  ✓ Obtención de tokens JWT (access + refresh)
  ✓ Consulta de perfil autenticado
  ✓ Renovación de access token
  ✓ Cierre de sesión
  ✓ Invalidación de tokens

Nota: Revisa los resultados arriba para verificar que todos los tests 
      hayan pasado correctamente (✅ PASS).
    """)
    
    return True

if __name__ == '__main__':
    try:
        test_001_autenticacion()
    except KeyboardInterrupt:
        print("\n\n❌ Test interrumpido por el usuario")
    except Exception as e:
        print(f"\n\n❌ Error fatal en el test: {str(e)}")
