"""
ViewSets para Contrato, Garantía y Modificación
"""
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.core.exceptions import ValidationError as DjangoValidationError

from ....infrastructure.models import (
    ContratoModel,
    GarantiaModel,
    ModificacionContratoModel
)
from ...serializers import (
    ContratoSerializer,
    ContratoDetailSerializer,
    GarantiaSerializer,
    ModificacionContratoSerializer
)
from ....application.use_cases.crear_contrato_desde_rp_use_case import CrearContratoDesdeRPUseCase
from apps.presupuestal.infrastructure.models import RegistroPresupuestal
from apps.presupuestal.infrastructure.models.rp.rp_model import EstadoRP


class ContratoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de contratos

    Endpoints:
    - GET /api/contratacion/contratos/ - Listar contratos
    - POST /api/contratacion/contratos/ - Crear contrato
    - GET /api/contratacion/contratos/{id}/ - Detalle de contrato
    - PUT/PATCH /api/contratacion/contratos/{id}/ - Actualizar contrato
    - DELETE /api/contratacion/contratos/{id}/ - Eliminar contrato

    Acciones custom:
    - POST /api/contratacion/contratos/crear_desde_rp/ - Crear desde RP
    - GET /api/contratacion/contratos/{id}/documentos/ - Listar documentos
    """

    queryset = ContratoModel.objects.all()
    permission_classes = [IsAuthenticated]

    # Filtros y búsqueda
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['estado', 'tipo_contratacion', 'contratista', 'supervisor']
    search_fields = ['numero_contrato', 'objeto_contractual', 'contratista__nombre_completo']
    ordering_fields = ['fecha_suscripcion', 'fecha_inicio', 'valor_total', 'numero_contrato']
    ordering = ['-fecha_suscripcion']

    def get_serializer_class(self):
        """Usar serializer detallado para retrieve"""
        if self.action == 'retrieve':
            return ContratoDetailSerializer
        return ContratoSerializer

    def get_queryset(self):
        """Filtrar por empresa del usuario (multi-tenant)"""
        queryset = super().get_queryset()
        user = self.request.user

        if hasattr(user, 'empresa') and user.empresa:
            queryset = queryset.filter(empresa=user.empresa)

        # Optimizar consultas
        queryset = queryset.select_related(
            'empresa',
            'contratista',
            'supervisor',
            'registro_presupuestal',
            'proceso_contratacion',
            'creado_por'
        ).prefetch_related(
            'garantias',
            'modificaciones',
            'documentos'
        )

        return queryset

    def get_serializer_context(self):
        """Agregar empresa al contexto"""
        context = super().get_serializer_context()
        if hasattr(self.request.user, 'empresa'):
            context['empresa'] = self.request.user.empresa
        return context

    @action(detail=True, methods=['get'])
    def documentos(self, request, pk=None):
        """
        GET /api/contratacion/contratos/{id}/documentos/
        Listar documentos del contrato
        """
        contrato = self.get_object()
        documentos = contrato.documentos.all()

        from ...serializers import DocumentoContractualSerializer
        serializer = DocumentoContractualSerializer(
            documentos,
            many=True,
            context={'request': request}
        )
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def crear_desde_rp(self, request):
        """
        POST /api/contratacion/contratos/crear_desde_rp/
        Crear contrato desde Registro Presupuestal

        Body: {
            "rp_id": 123,                    # Requerido: ID del RP
            "supervisor_id": 456,            # Opcional: ID del supervisor
            "datos_adicionales": {           # Opcional: Datos no disponibles en RP
                "plazo_dias": 180,
                "plazo_meses": 6,
                "lugar_ejecucion": "Bogotá D.C.",
                "descripcion_necesidad": "...",
                "justificacion_tecnica": "...",
                "justificacion_legal": "...",
                "justificacion_economica": "..."
            },
            "generar_documentos": true       # Opcional: Generar docs iniciales (default: true)
        }
        """
        # Validar empresa
        if not hasattr(request.user, 'empresa') or not request.user.empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Extraer parámetros
        rp_id = request.data.get('rp_id')
        supervisor_id = request.data.get('supervisor_id')
        datos_adicionales = request.data.get('datos_adicionales')
        generar_documentos = request.data.get('generar_documentos', True)

        # Validar rp_id requerido
        if not rp_id:
            return Response(
                {'error': 'El campo rp_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Ejecutar use case
        try:
            use_case = CrearContratoDesdeRPUseCase()
            resultado = use_case.execute(
                rp_id=rp_id,
                empresa_id=request.user.empresa.id,
                usuario_id=request.user.id,
                supervisor_id=supervisor_id,
                datos_adicionales=datos_adicionales,
                generar_documentos=generar_documentos
            )

            # Serializar respuesta
            contrato_serializer = self.get_serializer(resultado['contrato'])

            from ...serializers import EstudioPrevioSerializer, DocumentoContractualSerializer

            return Response(
                {
                    'success': True,
                    'message': 'Contrato creado exitosamente desde RP',
                    'data': {
                        'contrato': contrato_serializer.data,
                        'proceso': {
                            'id': resultado['proceso'].id,
                            'numero_proceso': resultado['proceso'].numero_proceso
                        },
                        'estudio': {
                            'id': resultado['estudio'].id,
                            'numero_estudio': resultado['estudio'].numero_estudio
                        },
                        'documentos_generados': [
                            {
                                'id': doc.id,
                                'tipo': doc.tipo_documento,
                                'numero': doc.numero_documento
                            }
                            for doc in resultado['documentos']
                        ] if resultado['documentos'] else []
                    }
                },
                status=status.HTTP_201_CREATED
            )

        except DjangoValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Error inesperado al crear contrato desde RP: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['GET'])
    def rps_disponibles(self, request):
        """
        Lista los RPs que pueden ser usados para firmar un contrato.
        Debe ser de un proceso sin contrato.
        """
        if not hasattr(request.user, 'empresa') or not request.user.empresa:
            return Response([])

        # Filtrar RPs base
        rps = RegistroPresupuestal.objects.filter(
            empresa=request.user.empresa,
            estado=EstadoRP.EXPEDIDO,
            activo=True
        ).prefetch_related('cdps')

        # Excluir los que ya tienen contrato (opcional dependiendo de reglas)
        contratos_rp_ids = ContratoModel.objects.filter(
            empresa=request.user.empresa,
            registro_presupuestal__isnull=False
        ).values_list('registro_presupuestal_id', flat=True)

        rps = rps.exclude(id__in=contratos_rp_ids).order_by('-fecha_expedicion')

        data = []
        for rp in rps[:50]:  # Limit for performance
            primer_cdp = rp.cdps.first()
            data.append({
                'id': rp.id,
                'numero_rp': rp.numero_rp,
                'valor_total': str(rp.valor_contrato or rp.valor_cdp_total),
                'estado': rp.estado,
                'cdp_id': primer_cdp.cdp_id if primer_cdp else None,
            })
        
        return Response(data)


class GarantiaViewSet(viewsets.ModelViewSet):
    """ViewSet para Garantías Contractuales"""

    queryset = GarantiaModel.objects.all()
    serializer_class = GarantiaSerializer
    permission_classes = [IsAuthenticated]

    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['contrato', 'tipo_garantia', 'estado']
    ordering_fields = ['fecha_expedicion', 'fecha_vencimiento']
    ordering = ['-fecha_expedicion']

    def get_queryset(self):
        """Filtrar por empresa a través del contrato"""
        queryset = super().get_queryset()
        user = self.request.user

        if hasattr(user, 'empresa') and user.empresa:
            queryset = queryset.filter(contrato__empresa=user.empresa)

        queryset = queryset.select_related('contrato')
        return queryset


class ModificacionContratoViewSet(viewsets.ModelViewSet):
    """ViewSet para Modificaciones de Contrato"""

    queryset = ModificacionContratoModel.objects.all()
    serializer_class = ModificacionContratoSerializer
    permission_classes = [IsAuthenticated]

    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['contrato', 'tipo_modificacion', 'estado']
    ordering_fields = ['fecha_modificacion']
    ordering = ['-fecha_modificacion']

    def get_queryset(self):
        """Filtrar por empresa a través del contrato"""
        queryset = super().get_queryset()
        user = self.request.user

        if hasattr(user, 'empresa') and user.empresa:
            queryset = queryset.filter(contrato__empresa=user.empresa)

        queryset = queryset.select_related(
            'contrato',
            'aprobado_por'
        )
        return queryset
