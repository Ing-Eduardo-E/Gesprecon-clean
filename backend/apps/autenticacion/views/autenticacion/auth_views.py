import logging
from rest_framework import status, throttling
from rest_framework.decorators import (
    api_view, permission_classes, throttle_classes
)
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from drf_spectacular.utils import extend_schema, OpenApiResponse

from apps.autenticacion.services import AuthService

logger = logging.getLogger('apps.autenticacion')


class LoginThrottle(throttling.AnonRateThrottle):
    """
    Throttle para intentos de login - 3 intentos por minuto por IP
    Previene ataques de fuerza bruta
    """
    rate = '3/min'
    scope = 'login'

    def get_cache_key(self, request, view):
        if request.user.is_authenticated:
            return None

        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request)
        }


class RecoveryThrottle(throttling.AnonRateThrottle):
    """
    Throttle para recuperación de contraseña - 3 intentos cada 5 minutos por IP
    Previene abuso del servicio de recuperación
    """
    rate = '3/5min'
    scope = 'recovery'

    def get_cache_key(self, request, view):
        if request.user.is_authenticated:
            return None

        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request)
        }
from apps.autenticacion.serializers.autenticacion.auth import (
    LoginSerializer,
    RefreshTokenSerializer,
    LogoutSerializer,
    PasswordStrengthSerializer,
    RegisterSerializer
)

@extend_schema(
    operation_id='auth_login',
    summary='Login de usuario',
    description='Autentica usuario y devuelve tokens JWT',
    request=LoginSerializer,
    responses={
        200: OpenApiResponse(description='Login exitoso'),
        400: OpenApiResponse(description='Datos inválidos'),
        401: OpenApiResponse(description='Credenciales inválidas')
    },
    tags=['Autenticación']
)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def login_view(request):
    """
    Login de usuario con JWT
    """
    try:
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            password = serializer.validated_data['password']
            remember_me = serializer.validated_data.get('remember_me', False)
            ip_address = request.META.get('REMOTE_ADDR')
            user_agent = request.META.get('HTTP_USER_AGENT', '')

            # Realizar login
            result = AuthService.login(email, password, ip_address, user_agent, remember_me)

            # SEGURIDAD: tokens en HttpOnly cookies (inaccesibles desde JavaScript)
            response = Response({
                'user': result['user'],
                'token_type': result['token_type'],
                'expires_in': result['expires_in'],
            }, status=status.HTTP_200_OK)

            # Cookie del access token: 15 minutos, HttpOnly
            is_secure = not __import__('django.conf', fromlist=['settings']).settings.DEBUG
            response.set_cookie(
                key='access_token',
                value=result['access_token'],
                max_age=15 * 60,
                httponly=True,
                secure=is_secure,
                samesite='Lax',
                path='/',
            )
            # Cookie del refresh token: 8h o 7 días según remember_me, path restringido
            response.set_cookie(
                key='refresh_token',
                value=result['refresh_token'],
                max_age=result['refresh_max_age'],
                httponly=True,
                secure=is_secure,
                samesite='Lax',
                path='/api/auth/',
            )
            return response
        
        return Response(
            {'errors': serializer.errors}, 
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except Exception as e:
        logger.error(f"Error en login: {str(e)}")
        
        # Conservar mensajes específicos como empresa desactivada
        error_message = str(e)
        if not error_message or error_message == '':
            error_message = 'Error en la autenticación'
        
        return Response(
            {'error': error_message},
            status=status.HTTP_401_UNAUTHORIZED
        )

@extend_schema(
    operation_id='auth_refresh',
    summary='Renovar token de acceso',
    description='Renueva el token de acceso usando el refresh token',
    request=RefreshTokenSerializer,
    responses={
        200: OpenApiResponse(description='Token renovado'),
        400: OpenApiResponse(description='Token inválido')
    },
    tags=['Autenticación']
)
@api_view(['POST'])
@permission_classes([AllowAny])
def refresh_token_view(request):
    """
    Renovar token de acceso leyendo el refresh_token desde cookie HttpOnly.
    Emite nuevas cookies con los tokens rotados.
    """
    try:
        refresh_token = request.COOKIES.get('refresh_token')
        if not refresh_token:
            return Response(
                {'error': 'No hay sesión activa'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        result = AuthService.refresh_token(refresh_token)

        response = Response({'success': True}, status=status.HTTP_200_OK)
        is_secure = not __import__('django.conf', fromlist=['settings']).settings.DEBUG
        response.set_cookie(
            key='access_token',
            value=result['access_token'],
            max_age=15 * 60,
            httponly=True,
            secure=is_secure,
            samesite='Lax',
            path='/',
        )
        # Rotación preserva remember_me vía claim JWT; max_age reconstruido
        # en AuthService.refresh_token para que el cookie siga siendo persistente
        # (antes max_age=None lo convertía en cookie de sesión y rompía "recordarme").
        response.set_cookie(
            key='refresh_token',
            value=result['refresh_token'],
            max_age=result['refresh_max_age'],
            httponly=True,
            secure=is_secure,
            samesite='Lax',
            path='/api/auth/',
        )
        return response

    except (TokenError, InvalidToken):
        return Response(
            {'error': 'Token inválido o expirado'},
            status=status.HTTP_401_UNAUTHORIZED
        )

@extend_schema(
    operation_id='auth_logout',
    summary='Logout de usuario',
    description='Invalida el refresh token del usuario',
    request=LogoutSerializer,
    responses={
        200: OpenApiResponse(description='Logout exitoso'),
        400: OpenApiResponse(description='Token inválido')
    },
    tags=['Autenticación']
)
@api_view(['POST'])
@permission_classes([AllowAny])
def logout_view(request):
    """
    Logout de usuario: invalida el refresh token y borra las cookies HttpOnly.
    """
    try:
        refresh_token = request.COOKIES.get('refresh_token')

        if refresh_token:
            AuthService.logout(refresh_token)

        response = Response({'message': 'Logout exitoso'}, status=status.HTTP_200_OK)
        # Borrar ambas cookies del navegador
        response.delete_cookie('access_token', path='/')
        response.delete_cookie('refresh_token', path='/api/auth/')
        return response

    except Exception as e:
        logger.error(f"Error en logout: {str(e)}")
        # Aunque falle el blacklist, borrar cookies igualmente
        response = Response({'message': 'Logout completado'}, status=status.HTTP_200_OK)
        response.delete_cookie('access_token', path='/')
        response.delete_cookie('refresh_token', path='/api/auth/')
        return response

@extend_schema(
    operation_id='auth_validate_password',
    summary='Validar fortaleza de contraseña',
    description='Valida si una contraseña cumple con los requisitos de seguridad',
    request=PasswordStrengthSerializer,
    responses={
        200: OpenApiResponse(description='Validación realizada'),
    },
    tags=['Autenticación']
)
@api_view(['POST'])
@permission_classes([AllowAny])
def validate_password_view(request):
    """
    Validar fortaleza de contraseña
    """
    try:
        serializer = PasswordStrengthSerializer(data=request.data)
        if serializer.is_valid():
            password = serializer.validated_data['password']
            
            result = AuthService.validate_password_strength(password)
            return Response(result, status=status.HTTP_200_OK)
        
        return Response(
            {'errors': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except Exception as e:
        logger.error(f"Error validando contraseña: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='auth_register',
    summary='Registro de usuario',
    description='Registra un nuevo usuario con email y contraseña',
    request=RegisterSerializer,
    responses={
        201: OpenApiResponse(description='Usuario registrado exitosamente'),
        400: OpenApiResponse(description='Datos inválidos')
    },
    tags=['Autenticación']
)
@api_view(['POST'])
@permission_classes([AllowAny])
def register_view(request):
    """
    Registro simplificado de usuario - Solo email y contraseña requeridos
    """
    try:
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            # Crear usuario
            user = serializer.save()

            # Registrar en logs
            logger.info(f"Nuevo usuario registrado: {user.email}")

            return Response({
                'message': 'Usuario registrado exitosamente',
                'data': {
                    'id': user.id,
                    'email': user.email,
                    'name': user.get_full_name(),
                    'created_at': user.created_at.isoformat()
                }
            }, status=status.HTTP_201_CREATED)

        return Response(
            {'errors': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )

    except Exception as e:
        logger.error(f"Error en registro: {str(e)}")
        return Response(
            {'error': 'Error interno durante el registro'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@extend_schema(
    operation_id='auth_mis_permisos',
    summary='Obtener permisos del usuario autenticado',
    description='Retorna los permisos del usuario actual agrupados por módulo',
    responses={
        200: OpenApiResponse(
            description='Permisos obtenidos exitosamente',
            response={
                'type': 'object',
                'properties': {
                    'permisos': {
                        'type': 'object',
                        'description': 'Permisos agrupados por módulo'
                    },
                    'es_superadmin': {
                        'type': 'boolean',
                        'description': 'Indica si el usuario es SuperAdmin'
                    }
                }
            }
        ),
        401: OpenApiResponse(description='No autenticado')
    },
    tags=['Autenticación']
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def mis_permisos_view(request):
    """
    Obtiene los permisos del usuario autenticado

    Retorna un diccionario con los permisos agrupados por módulo.
    
    Jerarquía de permisos:
    - SuperAdmin: Todos los permisos (nivel sistema)
    - Administrador de Empresa: Todos los permisos (nivel empresa)
    - Usuario Regular: Permisos asignados específicamente

    Returns:
        {
            "permisos": {
                "VIGENCIAS": [
                    {
                        "codigo": "vigencias.ver_todas",
                        "nombre": "Ver Todas las Vigencias",
                        "descripcion": "Permite ver vigencias..."
                    },
                    ...
                ],
                "PRESUPUESTO": [...],
                ...
            },
            "es_superadmin": false,
            "es_admin_empresa": true,
            "rol": {
                "codigo": "ADMIN_GENERAL",
                "nombre": "Administrador General"
            }
        }
    """
    try:
        usuario = request.user

        # Obtener permisos agrupados por módulo
        permisos_por_modulo = usuario.obtener_permisos_por_modulo()

        # Construir información del rol
        rol_info = None
        if usuario.rol:
            rol_info = {
                'codigo': usuario.rol.codigo,
                'nombre': usuario.rol.nombre
            }

        return Response({
            'permisos': permisos_por_modulo,
            'es_superadmin': usuario.es_superadmin,
            'es_admin_empresa': usuario.es_admin_empresa,
            'rol': rol_info
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Error obteniendo permisos del usuario: {str(e)}")
        return Response(
            {'error': 'Error al obtener permisos'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )