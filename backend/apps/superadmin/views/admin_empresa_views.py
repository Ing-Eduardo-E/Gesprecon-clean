"""
Vistas para gestión de Administradores de Empresas (SuperAdmin)
Sistema GESPRECON - Control completo de usuarios administradores
"""
import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.superadmin.services.permissions import IsSuperAdminPermission
from apps.superadmin.services.admin_empresa_service import SuperAdminUsuarioEmpresaService
from apps.comun.api.serializers.usuario_serializers import (
    UsuarioAdminSerializer,
    ToggleEstadoAdminSerializer,
    CambiarEmailAdminSerializer,
    FiltrosUsuariosAdminSerializer,
    EstadisticasAdminsSerializer
)

logger = logging.getLogger('apps.superadmin.views.admin_empresa')


class AdminEmpresaViewSet(viewsets.ViewSet):
    """
    ViewSet para gestión de administradores de empresas por SuperAdmin

    Endpoints:
    - GET /api/superadmin/administradores/ - Listar todos los administradores
    - GET /api/superadmin/administradores/por_empresa/{empresa_id}/ - Admins por empresa
    - GET /api/superadmin/administradores/estadisticas/ - Estadísticas globales
    - PATCH /api/superadmin/administradores/{id}/toggle_estado/ - Activar/Desactivar
    - PATCH /api/superadmin/administradores/{id}/cambiar_email/ - Cambiar email
    """

    permission_classes = [IsAuthenticated, IsSuperAdminPermission]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.service = SuperAdminUsuarioEmpresaService()

    @swagger_auto_schema(
        operation_summary="Listar todos los administradores del sistema",
        operation_description="""
        Obtiene lista completa de administradores con filtros opcionales.
        Solo accesible por SuperAdmin.
        """,
        manual_parameters=[
            openapi.Parameter('empresa_id', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                            description='Filtrar por ID de empresa'),
            openapi.Parameter('empresa_nombre', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                            description='Filtrar por nombre de empresa (búsqueda parcial)'),
            openapi.Parameter('activo', openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN,
                            description='Filtrar por estado activo/inactivo'),
            openapi.Parameter('search', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                            description='Buscar en email o nombre del usuario'),
            openapi.Parameter('departamento', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                            description='Filtrar por departamento de la empresa'),
            openapi.Parameter('tipo_empresa', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                            description='Filtrar por tipo de empresa (EICE/PUBLICA)'),
            openapi.Parameter('ordering', openapi.IN_QUERY, type=openapi.TYPE_STRING,
                            description='Campo de ordenamiento (ej: -date_joined, email)')
        ],
        responses={
            200: openapi.Response(
                description='Lista de administradores obtenida exitosamente',
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'usuarios': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_OBJECT)),
                                'total': openapi.Schema(type=openapi.TYPE_INTEGER),
                                'filtros_aplicados': openapi.Schema(type=openapi.TYPE_OBJECT)
                            }
                        )
                    }
                )
            ),
            403: 'No tiene permisos de SuperAdmin'
        }
    )
    def list(self, request):
        """
        Listar todos los administradores del sistema con filtros
        """
        try:
            # Validar filtros
            filtros_serializer = FiltrosUsuariosAdminSerializer(data=request.query_params)
            if not filtros_serializer.is_valid():
                return Response({
                    'success': False,
                    'message': 'Filtros inválidos',
                    'errors': filtros_serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)

            # Obtener administradores
            resultado = self.service.get_all_admins_sistema(
                filtros=filtros_serializer.validated_data
            )

            logger.info(
                f"SuperAdmin {request.user.email} consultó lista de administradores. "
                f"Total: {resultado['total']}"
            )

            return Response({
                'success': True,
                'data': resultado
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error listando administradores: {str(e)}", exc_info=True)
            return Response({
                'success': False,
                'message': 'Error al obtener lista de administradores',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @swagger_auto_schema(
        operation_summary="Obtener administradores de una empresa específica",
        operation_description="""
        Obtiene todos los administradores de una empresa por su ID.
        Solo accesible por SuperAdmin.
        """,
        manual_parameters=[
            openapi.Parameter('empresa_id', openapi.IN_PATH, type=openapi.TYPE_STRING,
                            description='ID de la empresa', required=True),
            openapi.Parameter('include_inactive', openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN,
                            description='Incluir administradores inactivos (default: true)')
        ],
        responses={
            200: 'Lista de administradores de la empresa',
            400: 'Empresa no existe',
            403: 'No tiene permisos de SuperAdmin'
        }
    )
    @action(detail=False, methods=['get'], url_path='por_empresa/(?P<empresa_id>[^/.]+)')
    def por_empresa(self, request, empresa_id=None):
        """
        Obtener administradores de una empresa específica
        """
        try:
            include_inactive = request.query_params.get('include_inactive', 'true').lower() == 'true'

            admins = self.service.get_admins_by_empresa(
                empresa_id=empresa_id,
                include_inactive=include_inactive
            )

            logger.info(
                f"SuperAdmin {request.user.email} consultó administradores de empresa {empresa_id}. "
                f"Total: {len(admins)}"
            )

            return Response({
                'success': True,
                'data': admins,
                'total': len(admins),
                'empresa_id': empresa_id
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error obteniendo administradores de empresa {empresa_id}: {str(e)}")
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_summary="Obtener estadísticas de administradores",
        operation_description="""
        Obtiene estadísticas globales de administradores del sistema.
        Solo accesible por SuperAdmin.
        """,
        responses={
            200: openapi.Response(
                description='Estadísticas obtenidas exitosamente',
                schema=EstadisticasAdminsSerializer
            ),
            403: 'No tiene permisos de SuperAdmin'
        }
    )
    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """
        Obtener estadísticas globales de administradores
        """
        try:
            stats = self.service.get_estadisticas_admins()

            logger.info(f"SuperAdmin {request.user.email} consultó estadísticas de administradores")

            return Response({
                'success': True,
                'data': stats
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error obteniendo estadísticas de administradores: {str(e)}")
            return Response({
                'success': False,
                'message': 'Error al obtener estadísticas',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @swagger_auto_schema(
        operation_summary="Activar o desactivar administrador",
        operation_description="""
        Cambia el estado activo/inactivo de un administrador de empresa.
        Requiere motivo obligatorio.
        No se puede desactivar al último administrador activo de una empresa.
        Solo accesible por SuperAdmin.
        """,
        request_body=ToggleEstadoAdminSerializer,
        responses={
            200: openapi.Response(
                description='Estado cambiado exitosamente',
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'usuario_id': openapi.Schema(type=openapi.TYPE_STRING),
                                'email': openapi.Schema(type=openapi.TYPE_STRING),
                                'is_active': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                                'mensaje': openapi.Schema(type=openapi.TYPE_STRING)
                            }
                        )
                    }
                )
            ),
            400: 'Datos inválidos o no se puede completar la acción',
            403: 'No tiene permisos de SuperAdmin',
            404: 'Usuario no encontrado'
        }
    )
    @action(detail=True, methods=['patch'])
    def toggle_estado(self, request, pk=None):
        """
        Activar o desactivar un administrador de empresa
        """
        try:
            # Validar datos de entrada
            serializer = ToggleEstadoAdminSerializer(data=request.data)
            if not serializer.is_valid():
                return Response({
                    'success': False,
                    'message': 'Datos inválidos',
                    'errors': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)

            # Ejecutar cambio de estado
            resultado = self.service.toggle_admin_estado(
                usuario_id=pk,
                motivo=serializer.validated_data['motivo'],
                superadmin_user=request.user
            )

            return Response({
                'success': True,
                'data': resultado,
                'message': resultado['mensaje']
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error al cambiar estado de admin {pk}: {str(e)}")
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_summary="Cambiar email de administrador",
        operation_description="""
        Cambia el email de un administrador de empresa.
        Requiere motivo obligatorio.
        El nuevo email no debe estar registrado en el sistema.
        Solo accesible por SuperAdmin.
        """,
        request_body=CambiarEmailAdminSerializer,
        responses={
            200: openapi.Response(
                description='Email cambiado exitosamente',
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'usuario_id': openapi.Schema(type=openapi.TYPE_STRING),
                                'email_anterior': openapi.Schema(type=openapi.TYPE_STRING),
                                'email_nuevo': openapi.Schema(type=openapi.TYPE_STRING),
                                'mensaje': openapi.Schema(type=openapi.TYPE_STRING)
                            }
                        )
                    }
                )
            ),
            400: 'Datos inválidos o email ya registrado',
            403: 'No tiene permisos de SuperAdmin',
            404: 'Usuario no encontrado'
        }
    )
    @action(detail=True, methods=['patch'])
    def cambiar_email(self, request, pk=None):
        """
        Cambiar el email de un administrador de empresa
        """
        try:
            # Validar datos de entrada
            serializer = CambiarEmailAdminSerializer(data=request.data)
            if not serializer.is_valid():
                return Response({
                    'success': False,
                    'message': 'Datos inválidos',
                    'errors': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)

            # Ejecutar cambio de email
            resultado = self.service.change_admin_email(
                usuario_id=pk,
                nuevo_email=serializer.validated_data['nuevo_email'],
                motivo=serializer.validated_data['motivo'],
                superadmin_user=request.user
            )

            return Response({
                'success': True,
                'data': resultado,
                'message': resultado['mensaje']
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error al cambiar email de admin {pk}: {str(e)}")
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
