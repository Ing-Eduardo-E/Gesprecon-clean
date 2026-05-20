"""
ViewSet para Estudio Previo
"""
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from ....infrastructure.models import EstudioPrevioModel
from ...serializers import EstudioPrevioSerializer
from ....application.services.ia_estudio_service import IAEstudioPrevioService


class EstudioPrevioViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de estudios previos

    Endpoints:
    - GET /api/contratacion/estudios-previos/ - Listar estudios
    - POST /api/contratacion/estudios-previos/ - Crear estudio
    - GET /api/contratacion/estudios-previos/{id}/ - Detalle
    - PUT/PATCH /api/contratacion/estudios-previos/{id}/ - Actualizar
    - DELETE /api/contratacion/estudios-previos/{id}/ - Eliminar
    """

    queryset = EstudioPrevioModel.objects.all()
    serializer_class = EstudioPrevioSerializer
    permission_classes = [IsAuthenticated]

    # Filtros y búsqueda
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['estado', 'tipo_contratacion', 'modalidad_seleccion', 'proceso_contratacion']
    search_fields = ['numero_estudio', 'objeto_estudio']
    ordering_fields = ['fecha_elaboracion', 'numero_estudio', 'valor_estimado']
    ordering = ['-fecha_elaboracion']

    def get_queryset(self):
        """Filtrar por empresa del usuario (multi-tenant)"""
        queryset = super().get_queryset()
        user = self.request.user

        if hasattr(user, 'empresa') and user.empresa:
            queryset = queryset.filter(empresa=user.empresa)

        # Optimizar consultas
        queryset = queryset.select_related(
            'empresa',
            'proceso_contratacion',
            'registro_presupuestal',
            'elaborado_por',
            'aprobado_por'
        )

        return queryset

    def get_serializer_context(self):
        """Agregar empresa al contexto"""
        context = super().get_serializer_context()
        if hasattr(self.request.user, 'empresa'):
            context['empresa'] = self.request.user.empresa
        return context

    @action(detail=True, methods=['post'], url_path='completar_con_ia')
    def completar_con_ia(self, request, pk=None):
        """
        POST /api/contratacion/estudios-previos/{id}/completar_con_ia/

        Llama a Gemini IA para sugerir el contenido del estudio previo.
        Retorna el JSON sugerido sin guardar nada en la base de datos.
        El usuario debe revisar y aprobar antes de que se aplique el PATCH.
        """
        estudio = self.get_object()

        # Cargar el proceso con la empresa asociada
        try:
            proceso = estudio.proceso_contratacion
            # Asegurar que la empresa esté cargada
            if not hasattr(proceso, '_empresa_loaded'):
                proceso = estudio.proceso_contratacion.__class__.objects.select_related(
                    'empresa'
                ).get(pk=proceso.pk)
        except Exception:
            proceso = estudio.proceso_contratacion

        try:
            servicio = IAEstudioPrevioService()
            sugerencias = servicio.completar_estudio(estudio, proceso)
            return Response(
                {
                    'success': True,
                    'sugerencias': sugerencias,
                    'mensaje': 'Contenido generado por IA. Revisa y aprueba antes de guardar.',
                },
                status=status.HTTP_200_OK,
            )
        except ValueError as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except RuntimeError as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        except Exception as e:
            return Response(
                {'success': False, 'error': f'Error inesperado: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
