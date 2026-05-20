import logging
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiParameter
from rest_framework import serializers

from apps.autenticacion.services.autenticacion.notificacion_service import NotificacionService
from apps.autenticacion.services import UsuarioService
from apps.autenticacion.models.autenticacion.usuario import Usuario

logger = logging.getLogger('apps.autenticacion')

# Serializers para validación de requests
class EnviarNotificacionUsuarioSerializer(serializers.Serializer):
    """Serializer para enviar notificación de bienvenida a usuario"""
    usuario_id = serializers.IntegerField(help_text="ID del usuario destinatario")
    password_temporal = serializers.CharField(
        max_length=255, 
        required=False, 
        help_text="Contraseña temporal (opcional, se genera automáticamente si no se proporciona)"
    )

class EnviarPasswordTemporalSerializer(serializers.Serializer):
    """Serializer para enviar contraseña temporal"""
    usuario_id = serializers.IntegerField(help_text="ID del usuario destinatario")
    password_temporal = serializers.CharField(
        max_length=255, 
        required=False,
        help_text="Contraseña temporal (opcional, se genera automáticamente si no se proporciona)"
    )
    motivo = serializers.CharField(
        max_length=255, 
        default="restablecimiento",
        help_text="Motivo del envío de contraseña temporal"
    )

class TestEmailSerializer(serializers.Serializer):
    """Serializer para enviar emails de prueba"""
    email_destino = serializers.EmailField(help_text="Email de destino para la prueba")
    tipo_prueba = serializers.ChoiceField(
        choices=[('bienvenida', 'Email de Bienvenida'), ('password_temporal', 'Contraseña Temporal')],
        default='bienvenida',
        help_text="Tipo de email de prueba a enviar"
    )

@extend_schema(
    operation_id='notificaciones_usuario_creado',
    summary='Enviar notificación de bienvenida',
    description='Enviar email de bienvenida con credenciales a usuario recién creado',
    request=EnviarNotificacionUsuarioSerializer,
    responses={
        200: OpenApiResponse(description='Notificación enviada exitosamente'),
        400: OpenApiResponse(description='Datos inválidos'),
        403: OpenApiResponse(description='Sin permisos'),
        404: OpenApiResponse(description='Usuario no encontrado')
    },
    tags=['Notificaciones']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def enviar_notificacion_usuario_creado_view(request):
    """
    Enviar notificación de bienvenida a usuario creado
    
    Este endpoint permite enviar manualmente una notificación de bienvenida
    a un usuario que ya fue creado. Útil si el envío automático falló.
    """
    try:
        # Verificar permisos
        if not UsuarioService.verificar_permisos_usuario(request.user, 'crear_usuario'):
            return Response(
                {'error': 'No tienes permisos para enviar notificaciones de usuarios'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = EnviarNotificacionUsuarioSerializer(data=request.data)
        if serializer.is_valid():
            usuario_id = serializer.validated_data['usuario_id']
            password_temporal = serializer.validated_data.get('password_temporal')

            # SEGURIDAD (IDOR): filtrar por empresa ANTES de leer el objeto
            # para evitar fuga de datos entre tenants. SUPERADMIN puede acceder
            # a cualquier empresa.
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
            
            # Generar contraseña temporal si no se proporciona
            if not password_temporal:
                password_temporal = NotificacionService.generar_password_temporal()
                # Actualizar la contraseña del usuario
                usuario.set_password(password_temporal)
                usuario.is_first_login = True
                usuario.save(update_fields=['password', 'is_first_login'])
            
            # Enviar notificación
            result = NotificacionService.enviar_notificacion_usuario_creado(
                usuario=usuario,
                password_temporal=password_temporal,
                admin_creador=request.user
            )
            
            if result['success']:
                return Response(
                    {
                        'message': 'Notificación enviada exitosamente',
                        'email_enviado_a': result['email_sent_to'],
                        'password_temporal': password_temporal
                    },
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {'error': result['message']},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return Response(
            {'errors': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except Exception as e:
        logger.error(f"Error enviando notificación de usuario creado: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='notificaciones_password_temporal',
    summary='Enviar contraseña temporal',
    description='Enviar email con contraseña temporal a usuario',
    request=EnviarPasswordTemporalSerializer,
    responses={
        200: OpenApiResponse(description='Contraseña temporal enviada exitosamente'),
        400: OpenApiResponse(description='Datos inválidos'),
        403: OpenApiResponse(description='Sin permisos'),
        404: OpenApiResponse(description='Usuario no encontrado')
    },
    tags=['Notificaciones']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def enviar_password_temporal_view(request):
    """
    Enviar contraseña temporal por email
    
    Este endpoint permite enviar una contraseña temporal a un usuario
    por motivos de restablecimiento o asignación administrativa.
    """
    try:
        # Verificar permisos
        if not UsuarioService.verificar_permisos_usuario(request.user, 'editar_usuario'):
            return Response(
                {'error': 'No tienes permisos para resetear contraseñas'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = EnviarPasswordTemporalSerializer(data=request.data)
        if serializer.is_valid():
            usuario_id = serializer.validated_data['usuario_id']
            password_temporal = serializer.validated_data.get('password_temporal')
            motivo = serializer.validated_data.get('motivo', 'restablecimiento')

            # SEGURIDAD (IDOR): filtrar por empresa ANTES de leer el objeto.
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
            
            # Generar contraseña temporal si no se proporciona
            if not password_temporal:
                password_temporal = NotificacionService.generar_password_temporal()
            
            # Actualizar contraseña del usuario
            usuario.set_password(password_temporal)
            usuario.is_first_login = True
            usuario.save(update_fields=['password', 'is_first_login'])
            
            # Enviar notificación
            result = NotificacionService.enviar_password_temporal(
                usuario=usuario,
                password_temporal=password_temporal,
                motivo=motivo
            )
            
            if result['success']:
                logger.info(f"Contraseña temporal enviada a {usuario.email} por {request.user.email}")
                return Response(
                    {
                        'message': 'Contraseña temporal enviada exitosamente',
                        'password_temporal': password_temporal
                    },
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {'error': result['message']},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return Response(
            {'errors': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except Exception as e:
        logger.error(f"Error enviando contraseña temporal: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='notificaciones_reenviar_credenciales',
    summary='Reenviar credenciales de usuario',
    description='Reenviar credenciales de acceso a un usuario existente',
    parameters=[
        OpenApiParameter(
            name='usuario_id',
            description='ID del usuario',
            required=True,
            type=int,
            location=OpenApiParameter.PATH
        ),
    ],
    responses={
        200: OpenApiResponse(description='Credenciales reenviadas exitosamente'),
        403: OpenApiResponse(description='Sin permisos'),
        404: OpenApiResponse(description='Usuario no encontrado')
    },
    tags=['Notificaciones']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reenviar_credenciales_view(request, usuario_id):
    """
    Reenviar credenciales a un usuario existente
    
    Genera nueva contraseña temporal y reenvía credenciales por email.
    """
    try:
        # Verificar permisos
        if not UsuarioService.verificar_permisos_usuario(request.user, 'editar_usuario'):
            return Response(
                {'error': 'No tienes permisos para reenviar credenciales'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # SEGURIDAD (IDOR): filtrar por empresa ANTES de leer el objeto.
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
        
        # Generar nueva contraseña temporal
        password_temporal = NotificacionService.generar_password_temporal()
        
        # Actualizar contraseña del usuario
        usuario.set_password(password_temporal)
        usuario.is_first_login = True
        usuario.save(update_fields=['password', 'is_first_login'])
        
        # Enviar notificación
        result = NotificacionService.enviar_notificacion_usuario_creado(
            usuario=usuario,
            password_temporal=password_temporal,
            admin_creador=request.user
        )
        
        if result['success']:
            logger.info(f"Credenciales reenviadas a {usuario.email} por {request.user.email}")
            return Response(
                {
                    'message': 'Credenciales reenviadas exitosamente',
                    'email_enviado_a': result['email_sent_to']
                },
                status=status.HTTP_200_OK
            )
        else:
            return Response(
                {'error': result['message']},
                status=status.HTTP_400_BAD_REQUEST
            )
            
    except Exception as e:
        logger.error(f"Error reenviando credenciales: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='notificaciones_test_email',
    summary='Enviar email de prueba',
    description='Enviar email de prueba sin crear usuarios reales - Solo para testing',
    request=TestEmailSerializer,
    responses={
        200: OpenApiResponse(description='Email de prueba enviado exitosamente'),
        400: OpenApiResponse(description='Datos inválidos'),
        403: OpenApiResponse(description='Sin permisos')
    },
    tags=['Notificaciones']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def test_email_view(request):
    """
    ENDPOINT TEMPORAL - Enviar email de prueba
    
    Este endpoint es solo para probar el sistema de emails.
    Envía emails de prueba sin crear usuarios reales en la base de datos.
    """
    try:
        # Solo SuperAdmin puede usar este endpoint de prueba
        if getattr(request.user.rol, 'codigo', '') != 'SUPERADMIN':
            return Response(
                {'error': 'Solo el SuperAdministrador puede enviar emails de prueba'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = TestEmailSerializer(data=request.data)
        if serializer.is_valid():
            email_destino = serializer.validated_data['email_destino']
            tipo_prueba = serializer.validated_data['tipo_prueba']
            
            # Enviar email de prueba
            result = NotificacionService.enviar_email_prueba(
                email_destino=email_destino,
                tipo_prueba=tipo_prueba
            )
            
            if result['success']:
                return Response(
                    {
                        'message': result['message'],
                        'detalles': {
                            'tipo': result['tipo'],
                            'email_destino': result['email_destino'],
                            'password_temporal': result['password_temporal'],
                            'login_url': result['login_url']
                        }
                    },
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {'error': result['message']},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return Response(
            {'errors': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except Exception as e:
        logger.error(f"Error enviando email de prueba: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )