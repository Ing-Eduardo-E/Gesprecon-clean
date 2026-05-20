"""
API de Licencias - Gestión de Licencias con Impacto Presupuestal
Implementa endpoints para gestión de licencias de empleados
"""
from apps.comun.utils.empresa_context import get_user_empresa
from apps.nomina.application.services.licencia_no_remunerada_service import (
    LicenciaNoRemuneradaService,
)
from apps.nomina.application.services.licencia_service import LicenciaService
from apps.nomina.infrastructure.models.licencia import (
    EstadoLicencia,
    LicenciaEmpleado,
    TipoLicencia,
)
from apps.nomina.presentation.serializers.licencia_serializers import (
    ActivarLicenciaSerializer,
    AprobarLicenciaSerializer,
    FinalizarLicenciaSerializer,
    LicenciaEmpleadoCreateSerializer,
    LicenciaEmpleadoDetailSerializer,
    LicenciaEmpleadoListSerializer,
    RechazarLicenciaSerializer,
)
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


class LicenciaEmpleadoViewSet(viewsets.ModelViewSet):
    """
    API para gestión de licencias de empleados

    Implementa gestión completa de licencias colombianas con
    impacto presupuestal:
    - Creación de solicitudes
    - Aprobación y rechazo
    - Activación y finalización
    - Consulta de licencias activas en períodos
    - Cálculo de impacto presupuestal
    """
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Obtiene queryset filtrado por empresa del usuario
        """
        empresa = get_user_empresa(self.request)
        if not empresa:
            return LicenciaEmpleado.objects.none()

        queryset = LicenciaEmpleado.objects.filter(empresa=empresa)

        # Filtros opcionales
        estado = self.request.query_params.get('estado')
        tipo_licencia = self.request.query_params.get('tipo_licencia')
        empleado_id = self.request.query_params.get('empleado_id')
        requiere_reembolso = self.request.query_params.get('requiere_reembolso')

        if estado:
            queryset = queryset.filter(estado=estado)
        if tipo_licencia:
            queryset = queryset.filter(tipo_licencia=tipo_licencia)
        if empleado_id:
            try:
                queryset = queryset.filter(empleado_id=int(empleado_id))
            except ValueError:
                pass
        if requiere_reembolso:
            queryset = queryset.filter(requiere_reembolso=requiere_reembolso == 'true')

        return queryset.select_related(
            'empleado', 'documento_reembolso', 'vigencia'
        )

    def get_serializer_class(self):
        """
        Selecciona serializer según acción
        """
        if self.action == 'list':
            return LicenciaEmpleadoListSerializer
        elif self.action == 'create':
            return LicenciaEmpleadoCreateSerializer
        return LicenciaEmpleadoDetailSerializer

    def get_serializer_context(self):
        """
        Agrega contexto con empresa_id
        """
        context = super().get_serializer_context()
        empresa = get_user_empresa(self.request)
        if empresa:
            context['empresa_id'] = empresa.id
        return context

    def perform_create(self, serializer):
        """
        Crea licencia con usuario autenticado
        """
        empresa = get_user_empresa(self.request)
        serializer.save(
            empresa=empresa,
            solicitado_por=self.request.user
        )

    @action(detail=False, methods=['get'])
    def tipos(self, request):
        """
        Lista tipos de licencia disponibles

        GET /api/nomina/licencias/tipos/

        Response:
        [
            {
                "value": "MATERNIDAD",
                "label": "Licencia de Maternidad (126 días)",
                "requiere_reembolso": true
            },
            {
                "value": "NO_REMUNERADA",
                "label": "Licencia No Remunerada",
                "requiere_reembolso": false
            },
            ...
        ]
        """
        tipos = []

        for choice in TipoLicencia.choices:
            value, label = choice

            # Determinar si requiere reembolso
            requiere_reembolso = value in [
                TipoLicencia.MATERNIDAD,
                TipoLicencia.PATERNIDAD,
                TipoLicencia.ACCIDENTE_TRABAJO,
                TipoLicencia.ENFERMEDAD_LABORAL
            ]

            tipos.append({
                'value': value,
                'label': label,
                'requiere_reembolso': requiere_reembolso,
            })

        return Response(tipos)

    @action(detail=True, methods=['post'])
    def aprobar(self, request, pk=None):
        """
        Aprueba una solicitud de licencia

        POST /api/nomina/licencias/{id}/aprobar/
        Body: {
            "observaciones": "Licencia aprobada por vacaciones pendientes"
        }
        """
        licencia = self.get_object()

        # Validar estado
        if licencia.estado != EstadoLicencia.SOLICITADA:
            return Response(
                {
                    'error': f'Solo se pueden aprobar licencias en estado {EstadoLicencia.SOLICITADA}',
                    'estado_actual': licencia.get_estado_display()
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = AprobarLicenciaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Aprobar solicitud
        try:
            service = LicenciaService(licencia.empresa_id)
            service.aprobar_solicitud(licencia.id, request.user)
            return Response({
                'mensaje': 'Licencia aprobada exitosamente',
                'licencia': LicenciaEmpleadoDetailSerializer(licencia).data
            })
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def rechazar(self, request, pk=None):
        """
        Rechaza una solicitud de licencia

        POST /api/nomina/licencias/{id}/rechazar/
        Body: {
            "motivo": "No cumple con requisitos de antigüedad"
        }
        """
        licencia = self.get_object()

        # Validar estado
        if licencia.estado != EstadoLicencia.SOLICITADA:
            return Response(
                {
                    'error': f'Solo se pueden rechazar licencias en estado {EstadoLicencia.SOLICITADA}',
                    'estado_actual': licencia.get_estado_display()
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = RechazarLicenciaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Rechazar solicitud
        try:
            service = LicenciaService(licencia.empresa_id)
            service.rechazar_solicitud(
                licencia.id,
                serializer.validated_data.get('motivo'),
                request.user
            )
            return Response({
                'mensaje': 'Licencia rechazada exitosamente',
                'licencia': LicenciaEmpleadoDetailSerializer(licencia).data
            })
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def activar(self, request, pk=None):
        """
        Activa una licencia aprobada

        POST /api/nomina/licencias/{id}/activar/
        Body: {
            "observaciones": "Inicio de licencia por parto"
        }
        """
        licencia = self.get_object()

        # Validar estado
        if licencia.estado != EstadoLicencia.APROBADA:
            return Response(
                {
                    'error': f'Solo se pueden activar licencias en estado {EstadoLicencia.APROBADA}',
                    'estado_actual': licencia.get_estado_display()
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = ActivarLicenciaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Activar licencia
        try:
            service = LicenciaService(licencia.empresa_id)
            service.activar_licencia(licencia.id, request.user)
            return Response({
                'mensaje': 'Licencia activada exitosamente',
                'licencia': LicenciaEmpleadoDetailSerializer(licencia).data
            })
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def finalizar(self, request, pk=None):
        """
        Finaliza una licencia activa

        POST /api/nomina/licencias/{id}/finalizar/
        Body: {
            "observaciones": "Retorno al trabajo"
        }
        """
        licencia = self.get_object()

        # Validar estado
        if licencia.estado != EstadoLicencia.ACTIVA:
            return Response(
                {
                    'error': f'Solo se pueden finalizar licencias en estado {EstadoLicencia.ACTIVA}',
                    'estado_actual': licencia.get_estado_display()
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = FinalizarLicenciaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Finalizar licencia
        try:
            service = LicenciaService(licencia.empresa_id)
            service.finalizar_licencia(licencia.id, request.user)
            return Response({
                'mensaje': 'Licencia finalizada exitosamente',
                'licencia': LicenciaEmpleadoDetailSerializer(licencia).data
            })
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def activas_periodo(self, request):
        """
        Licencias activas en un período de nómina

        GET /api/nomina/licencias/activas-periodo/?periodo_id=123

        Response:
        {
            "periodo_id": 123,
            "fecha_inicio": "2025-01-01",
            "fecha_fin": "2025-01-31",
            "licencias": [
                {
                    "id": 456,
                    "empleado": "Juan Pérez",
                    "tipo_licencia": "NO_REMUNERADA",
                    "fecha_inicio": "2025-01-15",
                    "fecha_fin": "2025-01-20",
                    "dias_total": 6,
                    "impacto_presupuestal": {...}
                }
            ],
            "numero_licencias": 2,
            "impacto_total": {
                "valor_descuento": 500000,
                "valor_empleador": 0,
                "valor_eps": 0,
                "valor_arl": 0
            }
        }
        """
        periodo_id = request.query_params.get('periodo_id')
        if not periodo_id:
            return Response(
                {'error': 'Se requiere el parámetro periodo_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            periodo_id_int = int(periodo_id)
        except ValueError:
            return Response(
                {'error': 'El parámetro periodo_id debe ser un número entero'},
                status=status.HTTP_400_BAD_REQUEST
            )

        from apps.nomina.infrastructure.models.nomina import PeriodoNomina

        try:
            periodo = PeriodoNomina.objects.get(id=periodo_id_int)
        except PeriodoNomina.DoesNotExist:
            return Response(
                {'error': 'No existe el período de nómina especificado'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Obtener licencias activas en el período
        licencias = LicenciaEmpleado.objects.filter(
            empresa=periodo.empresa,
            estado=EstadoLicencia.ACTIVA,
            fecha_inicio__gte=periodo.fecha_inicio,
            fecha_fin__lte=periodo.fecha_fin
        ).select_related('empleado')

        # Serializar licencias
        licencias_data = []
        impacto_total = {
            'valor_descuento': 0,
            'valor_empleador': 0,
            'valor_eps': 0,
            'valor_arl': 0,
        }

        for licencia in licencias:
            licencia_data = LicenciaEmpleadoDetailSerializer(licencia).data
            licencias_data.append(licencia_data)

            # Acumular impacto total
            if licencia_data.get('impacto_presupuestal'):
                impacto = licencia_data['impacto_presupuestal']
                impacto_total['valor_descuento'] += impacto.get('valor_descuento', 0)
                impacto_total['valor_empleador'] += impacto.get('valor_empleador', 0)
                impacto_total['valor_eps'] += impacto.get('valor_eps', 0)
                impacto_total['valor_arl'] += impacto.get('valor_arl', 0)

        serializer_data = {
            'periodo_id': periodo.id,
            'fecha_inicio': periodo.fecha_inicio.isoformat() if periodo.fecha_inicio else None,
            'fecha_fin': periodo.fecha_fin.isoformat() if periodo.fecha_fin else None,
            'centro_costo': periodo.centro_costo,
            'licencias': licencias_data,
            'numero_licencias': len(licencias_data),
            'impacto_total': impacto_total,
        }

        return Response(serializer_data)

    @action(detail=True, methods=['post'])
    def procesar_en_nomina(self, request, pk=None):
        """
        Procesa licencia en período de nómina (calcular impacto)

        POST /api/nomina/licencias/{id}/procesar-en-nomina/?periodo_id=123
        """
        licencia = self.get_object()

        # Validar estado
        if licencia.estado != EstadoLicencia.FINALIZADA:
            return Response(
                {
                    'error': 'Solo se pueden procesar licencias finalizadas',
                    'estado_actual': licencia.get_estado_display()
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        periodo_id = request.query_params.get('periodo_id')
        if not periodo_id:
            return Response(
                {'error': 'Se requiere el parámetro periodo_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            periodo_id_int = int(periodo_id)
        except ValueError:
            return Response(
                {'error': 'El parámetro periodo_id debe ser un número entero'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Procesar licencia en nómina
        try:
            service = LicenciaNoRemuneradaService(licencia.empresa_id)
            resultado = service.procesar_en_periodo_nomina(
                licencia.id,
                periodo_id_int,
                request.user
            )

            return Response({
                'mensaje': 'Licencia procesada en nómina',
                'resultado': resultado,
            })
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )