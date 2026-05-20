import logging
import re as _re
from rest_framework import status, throttling
from rest_framework.decorators import (
    api_view, permission_classes, throttle_classes
)
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.core.exceptions import ValidationError
from drf_spectacular.utils import extend_schema, OpenApiResponse

from apps.autenticacion.services import RecuperacionService
from apps.autenticacion.serializers.autenticacion.recuperacion import (
    SolicitudRecuperacionSerializer,
    ValidacionCodigoSerializer,
    RestablecerPasswordSerializer
)

logger = logging.getLogger('apps.autenticacion')


class RecoveryThrottle(throttling.AnonRateThrottle):
    """
    Throttle para recuperación de contraseña - 3 intentos cada 5 minutos por IP.
    Previene abuso del servicio de recuperación.

    Formato de rate extendido: soporta 'N/Xperiod' (ej: '3/5min', '10/2hour').
    DRF estándar solo acepta 'N/period' donde period empieza con s/m/h/d.
    """
    rate = '3/5min'
    scope = 'recovery'

    _PERIOD_MAP = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}

    def parse_rate(self, rate):
        """
        Parsear rate con soporte para multiplicadores: '3/5min' → (3, 300).
        """
        if rate is None:
            return (None, None)
        num_str, period = rate.split('/')
        num_requests = int(num_str)
        match = _re.match(r'(\d+)?([smhd])', period)
        if not match:
            raise ValueError(
                f"Rate inválido '{rate}'. El periodo debe contener s, m, h o d."
            )
        multiplier = int(match.group(1)) if match.group(1) else 1
        duration = self._PERIOD_MAP[match.group(2)] * multiplier
        return (num_requests, duration)

    def get_cache_key(self, request, view):
        if request.user.is_authenticated:
            return None

        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request)
        }

@extend_schema(
    operation_id='recuperacion_solicitar',
    summary='Solicitar recuperación de contraseña',
    description='Envía código de recuperación al email del usuario',
    request=SolicitudRecuperacionSerializer,
    responses={
        200: OpenApiResponse(description='Código enviado (siempre retorna 200 por seguridad)'),
        400: OpenApiResponse(description='Datos inválidos')
    },
    tags=['Recuperación de Contraseña']
)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([RecoveryThrottle])
def solicitar_recuperacion_view(request):
    """
    Solicitar código de recuperación de contraseña.

    Por seguridad, siempre retorna 200 para no revelar si el email existe,
    excepto cuando hay un error técnico real (email no enviado).
    """
    try:
        serializer = SolicitudRecuperacionSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            ip_address = request.META.get('REMOTE_ADDR')
            
            # Generar token de recuperación
            result = RecuperacionService.generar_token_recuperacion(
                email=email,
                ip_address=ip_address
            )
            
            # Si el servicio reporta fallo de envío (email no configurado, etc.)
            if not result.get('success', True):
                logger.warning(
                    f"Recuperación: servicio retornó error para {email}: "
                    f"{result.get('message', 'sin detalle')}"
                )
                return Response(
                    {
                        'success': False,
                        'message': result.get(
                            'message',
                            'No se pudo procesar la solicitud. Intenta más tarde.'
                        )
                    },
                    status=status.HTTP_200_OK  # 200 por seguridad
                )
            
            # Siempre retornamos éxito por seguridad (no revelamos si el email existe)
            return Response(
                {
                    'success': True,
                    'message': 'Si el email existe en nuestro sistema, se enviará un código de recuperación.'
                },
                status=status.HTTP_200_OK
            )
        
        return Response(
            {
                'success': False,
                'message': 'Datos inválidos.',
                'errors': serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except Exception as e:
        logger.error(f"Error en solicitud de recuperación: {str(e)}", exc_info=True)
        return Response(
            {
                'success': False,
                'message': 'Error interno del servidor. Intenta más tarde.'
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='recuperacion_validar_codigo',
    summary='Validar código de recuperación',
    description='Valida si el código de recuperación es correcto y vigente',
    request=ValidacionCodigoSerializer,
    responses={
        200: OpenApiResponse(description='Código validado'),
        400: OpenApiResponse(description='Código inválido o expirado')
    },
    tags=['Recuperación de Contraseña']
)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([RecoveryThrottle])
def validar_codigo_view(request):
    """
    Validar código de recuperación
    """
    try:
        serializer = ValidacionCodigoSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            codigo = serializer.validated_data['codigo']
            
            # Validar código
            result = RecuperacionService.validar_codigo_recuperacion(
                email=email,
                codigo=codigo
            )
            
            if result['valid']:
                return Response(
                    {
                        'valid': True,
                        'message': 'Código válido. Puedes proceder a cambiar tu contraseña.',
                        'token_id': result.get('token_id')
                    },
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {
                        'valid': False,
                        'message': result['message']
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return Response(
            {'errors': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except Exception as e:
        logger.error(f"Error validando código: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='recuperacion_restablecer',
    summary='Restablecer contraseña',
    description='Restablece la contraseña usando el código de recuperación',
    request=RestablecerPasswordSerializer,
    responses={
        200: OpenApiResponse(description='Contraseña restablecida exitosamente'),
        400: OpenApiResponse(description='Datos inválidos o código expirado')
    },
    tags=['Recuperación de Contraseña']
)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([RecoveryThrottle])
def restablecer_password_view(request):
    """
    Restablecer contraseña con código de recuperación
    """
    try:
        serializer = RestablecerPasswordSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            codigo = serializer.validated_data['codigo']
            nueva_password = serializer.validated_data['nueva_password']
            
            # Restablecer contraseña
            result = RecuperacionService.restablecer_password(
                email=email,
                codigo=codigo,
                nueva_password=nueva_password
            )
            
            if result['success']:
                return Response(
                    {
                        'success': True,
                        'message': 'Contraseña restablecida exitosamente. Ya puedes iniciar sesión.'
                    },
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {
                        'success': False,
                        'message': result['message']
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return Response(
            {'errors': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    except ValidationError as e:
        return Response(
            {
                'success': False,
                'message': 'La nueva contraseña no cumple con los requisitos de seguridad.',
                'errors': e.messages if hasattr(e, 'messages') else [str(e)]
            },
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        logger.error(f"Error restableciendo contraseña: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@extend_schema(
    operation_id='recuperacion_limpiar_tokens',
    summary='Limpiar tokens expirados',
    description='Tarea de mantenimiento para limpiar tokens de recuperación expirados. Solo SuperAdmin.',
    responses={
        200: OpenApiResponse(description='Tokens limpiados'),
        403: OpenApiResponse(description='Sin permisos'),
    },
    tags=['Mantenimiento']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def limpiar_tokens_view(request):
    """
    Limpiar tokens de recuperación expirados
    Endpoint para tareas de mantenimiento - Solo SuperAdmin
    """
    try:
        # Solo SuperAdmin puede ejecutar esta tarea de mantenimiento
        if not request.user.rol or request.user.rol.codigo != 'SUPERADMIN':
            return Response(
                {'error': 'Solo el SuperAdministrador puede ejecutar tareas de mantenimiento'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        count = RecuperacionService.limpiar_tokens_expirados()
        
        logger.info(f"Limpieza de tokens ejecutada por {request.user.email}: {count} tokens limpiados")
        
        return Response(
            {
                'success': True,
                'message': f'Se limpiaron {count} tokens expirados',
                'tokens_cleaned': count
            },
            status=status.HTTP_200_OK
        )
        
    except Exception as e:
        logger.error(f"Error limpiando tokens: {str(e)}")
        return Response(
            {'error': 'Error interno'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )