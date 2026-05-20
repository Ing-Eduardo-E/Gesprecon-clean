"""
ViewSet para Plantillas de Proceso de Contratación

Seguridad multi-tenant: todos los endpoints filtran por empresa del usuario.
"""
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.core.exceptions import ValidationError, PermissionDenied
from django_filters.rest_framework import DjangoFilterBackend

from ....infrastructure.models.plantilla_proceso_model import PlantillaProcesoModel
from ....application.use_cases.crear_proceso_desde_plantilla_use_case import (
    CrearProcesoDesdePlantillaUseCase,
)


class PlantillaProcesoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de Plantillas de Proceso.

    Endpoints CRUD:
    - GET  /api/contratacion/plantillas/         — Listar plantillas activas
    - POST /api/contratacion/plantillas/         — Crear plantilla
    - GET  /api/contratacion/plantillas/{id}/    — Detalle
    - PUT  /api/contratacion/plantillas/{id}/    — Actualizar
    - PATCH /api/contratacion/plantillas/{id}/   — Actualizar parcial
    - DELETE /api/contratacion/plantillas/{id}/  — Eliminar

    Endpoints Custom:
    - POST /api/contratacion/plantillas/{id}/crear_proceso/
      Crea un proceso de contratación usando la plantilla como base.
      Body: {cdp_id, overrides: {datos_proceso: {...}, datos_estudio: {...}}}

    - PATCH /api/contratacion/plantillas/{id}/toggle_activa/
      Activa o desactiva la plantilla.
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['tipo_contratacion', 'modalidad_seleccion', 'activa']
    search_fields = ['nombre', 'descripcion', 'objeto_template']
    ordering_fields = ['nombre', 'fecha_creacion', 'tipo_contratacion']
    ordering = ['nombre']

    def get_queryset(self):
        """Multi-tenant: solo plantillas de la empresa del usuario."""
        user = self.request.user
        if not hasattr(user, 'empresa') or not user.empresa:
            return PlantillaProcesoModel.objects.none()

        return PlantillaProcesoModel.objects.filter(
            empresa=user.empresa
        ).select_related('empresa', 'creado_por')

    def get_serializer_class(self):
        from ..serializers import PlantillaProcesoSerializer
        return PlantillaProcesoSerializer

    def perform_create(self, serializer):
        """Asigna empresa y creado_por automáticamente."""
        user = self.request.user
        if not hasattr(user, 'empresa') or not user.empresa:
            from rest_framework.exceptions import PermissionDenied as DRFPermissionDenied
            raise DRFPermissionDenied('Usuario sin empresa asignada.')

        serializer.save(
            empresa=user.empresa,
            creado_por=user,
        )

    def perform_update(self, serializer):
        """Valida que la empresa no cambie en una actualización."""
        user = self.request.user
        if serializer.instance.empresa_id != user.empresa.id:
            from rest_framework.exceptions import PermissionDenied as DRFPermissionDenied
            raise DRFPermissionDenied('No puede modificar plantillas de otra empresa.')
        serializer.save()

    def perform_destroy(self, instance):
        """Valida multi-tenant antes de eliminar."""
        user = self.request.user
        if instance.empresa_id != user.empresa.id:
            from rest_framework.exceptions import PermissionDenied as DRFPermissionDenied
            raise DRFPermissionDenied('No puede eliminar plantillas de otra empresa.')
        instance.delete()

    # -------------------------------------------------------------------------
    # Acciones personalizadas
    # -------------------------------------------------------------------------

    @action(detail=True, methods=['POST'], url_path='crear_proceso')
    def crear_proceso(self, request, pk=None):
        """
        Crea un proceso de contratación usando esta plantilla como base.

        Body:
            {
                "cdp_id": 123,
                "generar_documentos": true,
                "overrides": {
                    "datos_proceso": {"descripcion": "Texto personalizado..."},
                    "datos_estudio": {"justificacion_tecnica": "..."}
                }
            }
        """
        if not hasattr(request.user, 'empresa') or not request.user.empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        cdp_id = request.data.get('cdp_id')
        if not cdp_id:
            return Response(
                {'error': 'Se requiere cdp_id.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            cdp_id = int(cdp_id)
        except (TypeError, ValueError):
            return Response(
                {'error': 'cdp_id debe ser un entero.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        generar_documentos = request.data.get('generar_documentos', True)
        overrides = request.data.get('overrides', {})

        try:
            use_case = CrearProcesoDesdePlantillaUseCase()
            resultado = use_case.execute(
                plantilla_id=int(pk),
                cdp_id=cdp_id,
                empresa_id=request.user.empresa.id,
                usuario_id=request.user.id,
                overrides=overrides,
                generar_documentos=generar_documentos,
            )

            from ..serializers import ProcesoContratacionSerializer, EstudioPrevioSerializer
            return Response(
                {
                    'success': True,
                    'message': 'Proceso creado exitosamente desde plantilla.',
                    'data': {
                        'proceso': ProcesoContratacionSerializer(resultado['proceso']).data,
                        'estudio': EstudioPrevioSerializer(resultado['estudio']).data,
                        'plantilla_utilizada': resultado.get('plantilla_utilizada'),
                    },
                },
                status=status.HTTP_201_CREATED,
            )

        except PermissionDenied as e:
            return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        except ValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(
                {'error': f'Error al crear proceso: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=True, methods=['PATCH'], url_path='toggle_activa')
    def toggle_activa(self, request, pk=None):
        """Activa o desactiva la plantilla."""
        plantilla = self.get_object()
        plantilla.activa = not plantilla.activa
        plantilla.save(update_fields=['activa'])
        return Response({
            'id': plantilla.id,
            'nombre': plantilla.nombre,
            'activa': plantilla.activa,
        })
