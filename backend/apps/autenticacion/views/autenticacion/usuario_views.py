import logging
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from rest_framework.views import APIView
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiResponse
from rest_framework import serializers
from django.utils.translation import gettext_lazy as _

from apps.autenticacion.services import UsuarioService, AuthService
from apps.autenticacion.services.autenticacion.notificacion_service import NotificacionService
from apps.autenticacion.models.autenticacion.usuario import Usuario
from apps.autenticacion.serializers.autenticacion.usuario import (
    UsuarioSerializer,
    UsuarioRegistroSerializer,
    UsuarioActualizacionSerializer,
    CambioPasswordSerializer,
    ResetPasswordSerializer
)
from apps.autenticacion.serializers.autenticacion.auth import LoginSerializer

logger = logging.getLogger('apps.autenticacion')

class UsuarioPagination(PageNumberPagination):
    """Paginación para usuarios"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

@extend_schema(
    operation_id='usuarios_registro',
    summary='Registrar nuevo usuario',
    description='Crear un nuevo usuario en el sistema',
    request=UsuarioRegistroSerializer,
    responses={
        201: OpenApiResponse(description='Usuario creado exitosamente'),
        400: OpenApiResponse(description='Datos inválidos')
    },
    tags=['Usuarios']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def registro_usuario_view(request):
    """
    Crear nuevo usuario (solo para administradores)
    """
    try:
        # Verificar permisos
        if not UsuarioService.verificar_permisos_usuario(request.user, 'crear_usuario'):
            return Response(
                {'error': 'No tienes permisos para crear usuarios'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = UsuarioRegistroSerializer(data=request.data)
        if serializer.is_valid():
            # Generar contraseña temporal si no se proporciona una
            password_original = serializer.validated_data['password']
            password_temporal = None
            
            # Si no se proporciona contraseña, generar una temporal
            if not password_original:
                password_temporal = NotificacionService.generar_password_temporal()
                password_a_usar = password_temporal
            else:
                password_a_usar = password_original
                password_temporal = password_original
            
            # Crear usuario
            usuario = UsuarioService.crear_usuario(
                email=serializer.validated_data['email'],
                password=password_a_usar,
                first_name=serializer.validated_data['first_name'],
                last_name=serializer.validated_data['last_name'],
                telefono=serializer.validated_data['telefono'],
                empresa_id=serializer.validated_data.get('empresa'),
                rol_id=serializer.validated_data.get('rol'),
                created_by=request.user
            )
            
            # Enviar notificación de bienvenida al usuario
            try:
                notificacion_result = NotificacionService.enviar_notificacion_usuario_creado(
                    usuario=usuario,
                    password_temporal=password_temporal,
                    admin_creador=request.user
                )
                
                if not notificacion_result['success']:
                    logger.warning(f"No se pudo enviar notificación a {usuario.email}: {notificacion_result['message']}")
                    
            except Exception as e:
                logger.error(f"Error enviando notificación a {usuario.email}: {str(e)}")
            
            # Serializar respuesta
            response_serializer = UsuarioSerializer(usuario)
            response_data = response_serializer.data
            response_data['notificacion_enviada'] = notificacion_result.get('success', False)
            
            return Response(
                response_data,
                status=status.HTTP_201_CREATED
            )
        
        return Response(
            {'errors': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except ValidationError as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        logger.error(f"Error creando usuario: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='usuarios_lista',
    summary='Listar usuarios',
    description='Obtener lista de usuarios de la empresa',
    responses={
        200: OpenApiResponse(description='Lista de usuarios'),
    },
    tags=['Usuarios']
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def lista_usuarios_view(request):
    """
    Obtener lista de usuarios
    """
    try:
        # Verificar permisos
        if not UsuarioService.verificar_permisos_usuario(request.user, 'ver_usuarios'):
            return Response(
                {'error': 'No tienes permisos para ver usuarios'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Obtener usuarios según el rol
        if request.user.rol and request.user.rol.codigo == 'SUPERADMIN':
            # SuperAdmin ve todos los usuarios
            usuarios = Usuario.objects.select_related('empresa', 'rol').all()
        else:
            # Otros solo ven usuarios de su empresa
            usuarios = UsuarioService.obtener_usuarios_empresa(
                request.user.empresa.id,
                incluir_inactivos=False
            )
        
        # Aplicar filtros opcionales
        incluir_inactivos = request.GET.get('incluir_inactivos', 'false').lower() == 'true'
        if incluir_inactivos and getattr(request.user.rol, 'codigo', '') != 'SUPERADMIN':
            usuarios = UsuarioService.obtener_usuarios_empresa(
                request.user.empresa.id,
                incluir_inactivos=True
            )
        
        # Paginación
        paginator = UsuarioPagination()
        page = paginator.paginate_queryset(usuarios, request)
        
        # Serializar
        serializer = UsuarioSerializer(page, many=True)
        
        return paginator.get_paginated_response(serializer.data)
        
    except Exception as e:
        logger.error(f"Error obteniendo usuarios: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='usuarios_detalle',
    summary='Obtener usuario',
    description='Obtener detalles de un usuario específico',
    responses={
        200: OpenApiResponse(description='Detalles del usuario'),
        404: OpenApiResponse(description='Usuario no encontrado')
    },
    tags=['Usuarios']
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def detalle_usuario_view(request, usuario_id):
    """
    Obtener detalles de usuario
    """
    try:
        # Obtener usuario
        usuario = Usuario.objects.select_related('empresa', 'rol').get(id=usuario_id)
        
        # Verificar permisos (solo puede ver usuarios de su empresa o si es SuperAdmin)
        if getattr(request.user.rol, 'codigo', '') != 'SUPERADMIN':
            if usuario.empresa != request.user.empresa:
                return Response(
                    {'error': 'No tienes permisos para ver este usuario'},
                    status=status.HTTP_403_FORBIDDEN
                )
        
        serializer = UsuarioSerializer(usuario)
        return Response(serializer.data, status=status.HTTP_200_OK)
        
    except Usuario.DoesNotExist:
        return Response(
            {'error': 'Usuario no encontrado'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Error obteniendo usuario {usuario_id}: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='usuarios_actualizar',
    summary='Actualizar usuario',
    description='Actualizar datos de un usuario',
    request=UsuarioActualizacionSerializer,
    responses={
        200: OpenApiResponse(description='Usuario actualizado'),
        400: OpenApiResponse(description='Datos inválidos'),
        404: OpenApiResponse(description='Usuario no encontrado')
    },
    tags=['Usuarios']
)
@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def actualizar_usuario_view(request, usuario_id):
    """
    Actualizar datos de usuario
    """
    try:
        # Verificar permisos
        if not UsuarioService.verificar_permisos_usuario(request.user, 'editar_usuario'):
            return Response(
                {'error': 'No tienes permisos para editar usuarios'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Validar datos
        partial = request.method == 'PATCH'
        serializer = UsuarioActualizacionSerializer(data=request.data, partial=partial)
        
        if serializer.is_valid():
            # Actualizar usuario
            usuario = UsuarioService.actualizar_usuario(
                usuario_id=usuario_id,
                datos=serializer.validated_data,
                updated_by=request.user
            )
            
            # Serializar respuesta
            response_serializer = UsuarioSerializer(usuario)
            return Response(
                response_serializer.data,
                status=status.HTTP_200_OK
            )
        
        return Response(
            {'errors': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except ValidationError as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        logger.error(f"Error actualizando usuario {usuario_id}: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='usuarios_cambiar_password',
    summary='Cambiar contraseña',
    description='Cambiar contraseña del usuario autenticado',
    request=CambioPasswordSerializer,
    responses={
        200: OpenApiResponse(description='Contraseña cambiada exitosamente'),
        400: OpenApiResponse(description='Datos inválidos')
    },
    tags=['Usuarios']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cambiar_password_view(request):
    """
    Cambiar contraseña del usuario autenticado
    """
    try:
        logger.info(f"[VISTA_CAMBIO_PASSWORD] Solicitud de cambio de contraseña para usuario: {request.user.email}")
        logger.info(f"[VISTA_CAMBIO_PASSWORD] Usuario autenticado ID: {request.user.id}")
        logger.info(f"[VISTA_CAMBIO_PASSWORD] Datos recibidos: {list(request.data.keys())}")
        
        serializer = CambioPasswordSerializer(data=request.data)
        if serializer.is_valid():
            old_password = serializer.validated_data['old_password']
            new_password = serializer.validated_data['new_password']
            new_password_confirm = serializer.validated_data['new_password_confirm']
            
            logger.info(f"[VISTA_CAMBIO_PASSWORD] Datos válidos recibidos para cambio de contraseña de: {request.user.email}")
            logger.info(f"[VISTA_CAMBIO_PASSWORD] old_password presente: {bool(old_password)}")
            logger.info(f"[VISTA_CAMBIO_PASSWORD] new_password presente: {bool(new_password)}")
            logger.info(f"[VISTA_CAMBIO_PASSWORD] new_password_confirm presente: {bool(new_password_confirm)}")
            logger.info(f"[VISTA_CAMBIO_PASSWORD] Contraseñas coinciden: {new_password == new_password_confirm}")
            
            # Cambiar contraseña
            logger.info(f"[VISTA_CAMBIO_PASSWORD] Llamando a UsuarioService.cambiar_password para {request.user.email}")
            success = UsuarioService.cambiar_password(
                usuario=request.user,
                old_password=old_password,
                new_password=new_password
            )
            
            if success:
                logger.info(f"[VISTA_CAMBIO_PASSWORD] EXITO! Cambio de contraseña exitoso para: {request.user.email}")
                return Response(
                    {'message': 'Contraseña cambiada exitosamente'},
                    status=status.HTTP_200_OK
                )
            else:
                logger.error(f"[VISTA_CAMBIO_PASSWORD] ERROR! FALLÓ el cambio de contraseña para: {request.user.email}")
                return Response(
                    {'error': 'No se pudo cambiar la contraseña'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        else:
            logger.error(f"[VISTA_CAMBIO_PASSWORD] ERROR! Datos inválidos recibidos para {request.user.email}")
            logger.error(f"[VISTA_CAMBIO_PASSWORD] Errores del serializer: {serializer.errors}")
        
        return Response(
            {'errors': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except ValidationError as e:
        logger.error(f"[VISTA_CAMBIO_PASSWORD] ValidationError para {request.user.email}: {str(e)}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        logger.error(f"[VISTA_CAMBIO_PASSWORD] ERROR CRITICO cambiando contraseña para {request.user.email}: {str(e)}")
        logger.error(f"[VISTA_CAMBIO_PASSWORD] Tipo de error: {type(e).__name__}")
        import traceback
        logger.error(f"[VISTA_CAMBIO_PASSWORD] Stack trace: {traceback.format_exc()}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='usuarios_reset_password',
    summary='Resetear contraseña',
    description='Resetear contraseña de un usuario (solo administradores)',
    request=ResetPasswordSerializer,
    responses={
        200: OpenApiResponse(description='Contraseña reseteada'),
        403: OpenApiResponse(description='Sin permisos'),
        404: OpenApiResponse(description='Usuario no encontrado')
    },
    tags=['Usuarios']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reset_password_view(request, usuario_id):
    """
    Resetear contraseña de usuario (solo para administradores)
    """
    try:
        # Verificar permisos
        if not UsuarioService.verificar_permisos_usuario(request.user, 'editar_usuario'):
            return Response(
                {'error': 'No tienes permisos para resetear contraseñas'},
                status=status.HTTP_403_FORBIDDEN
            )

        # SEGURIDAD (IDOR): filtrar por empresa ANTES de leer el objeto
        # para evitar fuga de datos entre tenants.
        usuario_qs = Usuario.objects.all()
        if getattr(request.user.rol, 'codigo', '') != 'SUPERADMIN':
            usuario_qs = usuario_qs.filter(empresa=request.user.empresa)
        try:
            usuario = usuario_qs.get(id=usuario_id)
        except Usuario.DoesNotExist:
            return Response(
                {'error': 'Usuario no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = ResetPasswordSerializer(data=request.data)
        if serializer.is_valid():
            new_password = serializer.validated_data.get('new_password', '')
            
            # Resetear contraseña
            password_temporal = UsuarioService.reset_password(usuario, new_password)
            
            # Enviar notificación con la nueva contraseña temporal
            try:
                notificacion_result = NotificacionService.enviar_password_temporal(
                    usuario=usuario,
                    password_temporal=password_temporal,
                    motivo="restablecimiento por administrador"
                )
                
                if not notificacion_result['success']:
                    logger.warning(f"No se pudo enviar notificación de reset a {usuario.email}: {notificacion_result['message']}")
                    
            except Exception as e:
                logger.error(f"Error enviando notificación de reset a {usuario.email}: {str(e)}")
            
            return Response(
                {
                    'message': 'Contraseña reseteada exitosamente',
                    'password_temporal': password_temporal if not new_password else None,
                    'notificacion_enviada': notificacion_result.get('success', False)
                },
                status=status.HTTP_200_OK
            )
        
        return Response(
            {'errors': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except Usuario.DoesNotExist:
        return Response(
            {'error': 'Usuario no encontrado'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Error reseteando contraseña para usuario {usuario_id}: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='usuarios_desactivar',
    summary='Desactivar usuario',
    description='Desactivar un usuario del sistema',
    responses={
        200: OpenApiResponse(description='Usuario desactivado'),
        403: OpenApiResponse(description='Sin permisos'),
        404: OpenApiResponse(description='Usuario no encontrado')
    },
    tags=['Usuarios']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def desactivar_usuario_view(request, usuario_id):
    """
    Desactivar usuario
    """
    try:
        # Verificar permisos
        if not UsuarioService.verificar_permisos_usuario(request.user, 'editar_usuario'):
            return Response(
                {'error': 'No tienes permisos para desactivar usuarios'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        motivo = request.data.get('motivo', 'Desactivado por administrador')
        
        # Desactivar usuario
        success = UsuarioService.desactivar_usuario(
            usuario_id=usuario_id,
            motivo=motivo,
            deactivated_by=request.user
        )
        
        if success:
            return Response(
                {'message': 'Usuario desactivado exitosamente'},
                status=status.HTTP_200_OK
            )
        
        return Response(
            {'error': 'Error desactivando usuario'},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except ValidationError as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        logger.error(f"Error desactivando usuario {usuario_id}: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='usuarios_perfil',
    summary='Perfil del usuario',
    description='Obtener perfil del usuario autenticado',
    responses={
        200: OpenApiResponse(description='Perfil del usuario'),
    },
    tags=['Usuarios']
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def perfil_usuario_view(request):
    """
    Obtener perfil del usuario autenticado
    """
    try:
        serializer = UsuarioSerializer(request.user)
        
        # Agregar información adicional
        data = serializer.data
        data['require_password_change'] = AuthService.require_password_change(request.user)
        
        return Response(data, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error obteniendo perfil: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

# ===== SIMPLE PASSWORD CHANGE VIEW - BASED ON WORKING PREVIOUS PROJECT =====
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import authenticate
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

# Traducción de mensajes de error de validación de contraseña (Django → Español)
_DJANGO_PASSWORD_MSG_ES = {
    'This password is too short. It must contain at least 8 characters.':
        'La contraseña es muy corta. Debe tener al menos 8 caracteres.',
    'This password is too common.':
        'Esta contraseña es muy común. Elige una más segura.',
    'This password is entirely numeric.':
        'La contraseña no puede contener solo números.',
    'The password is too similar to the username.':
        'La contraseña es muy similar a tu nombre de usuario.',
    'The password is too similar to the first name.':
        'La contraseña es muy similar a tu nombre.',
    'The password is too similar to the last name.':
        'La contraseña es muy similar a tu apellido.',
    'The password is too similar to the email address.':
        'La contraseña es muy similar a tu correo electrónico.',
}

def _traducir_errores_password(errors: dict) -> dict:
    """Traduce mensajes de validación de contraseña de Django al español."""
    translated = {}
    for field, messages in errors.items():
        translated[field] = [
            _DJANGO_PASSWORD_MSG_ES.get(msg, msg)
            for msg in (messages if isinstance(messages, list) else [str(messages)])
        ]
    return translated

# Requisitos de contraseña que Django valida (para informar al frontend)
PASSWORD_REQUIREMENTS = {
    'min_length': 8,
    'no_common': True,
    'no_numeric_only': True,
    'no_similar_to_user': True,
}

class SimpleChangePasswordSerializer(serializers.Serializer):
    """Simple serializer for password change - only 2 fields needed"""
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    
    def validate_current_password(self, value):
        """Validate current password"""
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('La contraseña actual es incorrecta.')
        return value
    
    def validate(self, attrs):
        """Additional validation"""
        current_password = attrs.get('current_password')
        new_password = attrs.get('new_password')
        
        if current_password == new_password:
            raise serializers.ValidationError({
                'new_password': 'La nueva contraseña debe ser diferente a la actual.'
            })
        
        return attrs

class SimpleChangePasswordView(APIView):
    """Simple password change view - based on working previous project architecture"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        logger.info(f"[SIMPLE_CHANGE_PASSWORD] Iniciando cambio de contraseña para {request.user.email}")
        logger.info(f"[SIMPLE_CHANGE_PASSWORD] Datos recibidos: {list(request.data.keys())}")
        
        serializer = SimpleChangePasswordSerializer(data=request.data, context={'request': request})
        
        if not serializer.is_valid():
            logger.error(f"[SIMPLE_CHANGE_PASSWORD] Errores de validación para {request.user.email}: {serializer.errors}")
            return Response({
                'errors': _traducir_errores_password(serializer.errors),
                'password_requirements': PASSWORD_REQUIREMENTS
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Get validated data
            current_password = serializer.validated_data['current_password']
            new_password = serializer.validated_data['new_password']
            
            logger.info(f"[SIMPLE_CHANGE_PASSWORD] Datos validados para {request.user.email}")
            
            # Get the user instance
            user = request.user
            
            # Double-check current password (security measure)
            if not user.check_password(current_password):
                logger.error(f"[SIMPLE_CHANGE_PASSWORD] Contraseña actual incorrecta para {user.email}")
                return Response({
                    'errors': {'current_password': ['La contraseña actual es incorrecta. Verifica que estés usando la contraseña temporal del correo.']},
                    'password_requirements': PASSWORD_REQUIREMENTS
                }, status=status.HTTP_400_BAD_REQUEST)
            
            logger.info(f"[SIMPLE_CHANGE_PASSWORD] Hash antes del cambio: {user.password[:50]}...")
            
            # Change password directly - simple and direct approach
            user.set_password(new_password)
            # Siempre limpiar is_first_login al cambiar contraseña
            # (last_password_change es propiedad virtual que devuelve updated_at)
            user.is_first_login = False
            user.save(update_fields=['password', 'is_first_login', 'updated_at'], skip_validation=True)
            
            # Refresh user from database to confirm change
            user.refresh_from_db()
            
            logger.info(f"[SIMPLE_CHANGE_PASSWORD] Hash después del cambio: {user.password[:50]}...")
            
            # Test that new password works
            test_result = user.check_password(new_password)
            logger.info(f"[SIMPLE_CHANGE_PASSWORD] Test nueva contraseña: {test_result}")
            
            if test_result:
                logger.info(f"[SIMPLE_CHANGE_PASSWORD] ÉXITO! Contraseña cambiada correctamente para {user.email}")
                
                # Enviar email de confirmación (opcional, no bloqueante)
                try:
                    from apps.autenticacion.services.autenticacion.recuperacion_service import RecuperacionService
                    RecuperacionService._enviar_email_confirmacion_cambio(user)
                except Exception as email_error:
                    logger.warning(f"[SIMPLE_CHANGE_PASSWORD] No se pudo enviar email de confirmación: {email_error}")
                
                return Response({
                    'message': 'Contraseña cambiada exitosamente',
                    'logout_required': True,  # Signal frontend to logout
                    'security_notice': 'Por seguridad, debes iniciar sesión nuevamente con tu nueva contraseña'
                }, status=status.HTTP_200_OK)
            else:
                logger.error(f"[SIMPLE_CHANGE_PASSWORD] ERROR! Nueva contraseña no funciona para {user.email}")
                return Response({
                    'error': 'Error interno al cambiar contraseña'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except DjangoValidationError as e:
            logger.error(f"[SIMPLE_CHANGE_PASSWORD] Error de validación Django para {request.user.email}: {e}")
            return Response({
                'errors': _traducir_errores_password({'new_password': list(e.messages)}),
                'password_requirements': PASSWORD_REQUIREMENTS
            }, status=status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            logger.error(f"[SIMPLE_CHANGE_PASSWORD] ERROR CRÍTICO para {request.user.email}: {str(e)}")
            logger.error(f"[SIMPLE_CHANGE_PASSWORD] Tipo de error: {type(e).__name__}")
            import traceback
            logger.error(f"[SIMPLE_CHANGE_PASSWORD] Stack trace: {traceback.format_exc()}")
            return Response({
                'error': 'Error interno del servidor'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

