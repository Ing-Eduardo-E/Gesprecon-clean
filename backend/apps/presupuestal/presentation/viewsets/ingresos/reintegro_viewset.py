"""
ViewSet para ReintegroIngreso (REI-YYYY-NNNN)
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from apps.presupuestal.infrastructure.models.ingresos.reintegro_ingreso_model import (
    ReintegroIngreso,
    EstadoReintegro,
)
from apps.presupuestal.models import IngresoRecaudado, RubroPresupuestal
from apps.presupuestal.presentation.serializers.ingresos.reintegro_serializers import (
    ReintegroListSerializer,
    ReintegroDetailSerializer,
    ReintegroCreateSerializer,
    AprobarReintegroSerializer,
    PagarReintegroSerializer,
    RechazarReintegroSerializer,
    AnularReintegroSerializer,
)


class ReintegroViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar reintegros de ingresos (REI-YYYY-NNNN)

    Endpoints:
    - GET    /api/presupuestal/ingresos/reintegros/          - Listar
    - POST   /api/presupuestal/ingresos/reintegros/          - Crear solicitud
    - GET    /api/presupuestal/ingresos/reintegros/{id}/     - Detalle
    - POST   /api/presupuestal/ingresos/reintegros/{id}/aprobar/   - Aprobar
    - POST   /api/presupuestal/ingresos/reintegros/{id}/pagar/     - Registrar pago
    - POST   /api/presupuestal/ingresos/reintegros/{id}/rechazar/  - Rechazar
    - POST   /api/presupuestal/ingresos/reintegros/{id}/anular/    - Anular
    """

    queryset = ReintegroIngreso.objects.select_related(
        'empresa',
        'vigencia',
        'rubro_ingreso',
        'beneficiario',
        'ingreso_recaudado',
        'solicitado_por',
        'aprobado_por',
    ).all()
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ReintegroDetailSerializer
        elif self.action == 'create':
            return ReintegroCreateSerializer
        elif self.action == 'aprobar':
            return AprobarReintegroSerializer
        elif self.action == 'pagar':
            return PagarReintegroSerializer
        elif self.action == 'rechazar':
            return RechazarReintegroSerializer
        elif self.action == 'anular':
            return AnularReintegroSerializer
        return ReintegroListSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        empresa = getattr(self.request.user, 'empresa', None)
        if empresa:
            queryset = queryset.filter(empresa=empresa)

        # Filtros opcionales
        estado = self.request.query_params.get('estado')
        motivo = self.request.query_params.get('motivo')
        vigencia_id = self.request.query_params.get('vigencia_id')
        recaudo_id = self.request.query_params.get('recaudo_id')
        beneficiario_id = self.request.query_params.get('beneficiario_id')
        fecha_desde = self.request.query_params.get('fecha_desde')
        fecha_hasta = self.request.query_params.get('fecha_hasta')

        if estado:
            queryset = queryset.filter(estado=estado)
        if motivo:
            queryset = queryset.filter(motivo=motivo)
        if vigencia_id:
            queryset = queryset.filter(vigencia_id=vigencia_id)
        if recaudo_id:
            queryset = queryset.filter(ingreso_recaudado_id=recaudo_id)
        if beneficiario_id:
            queryset = queryset.filter(beneficiario_id=beneficiario_id)
        if fecha_desde:
            queryset = queryset.filter(fecha_solicitud__gte=fecha_desde)
        if fecha_hasta:
            queryset = queryset.filter(fecha_solicitud__lte=fecha_hasta)

        return queryset.order_by('-fecha_solicitud', '-numero_reintegro')

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data

        try:
            recaudo = IngresoRecaudado.objects.get(
                pk=data['ingreso_recaudado_id'], empresa=empresa
            )
        except IngresoRecaudado.DoesNotExist:
            return Response(
                {'error': 'Recaudo no encontrado'},
                status=status.HTTP_404_NOT_FOUND,
            )

        from apps.beneficiarios.models import Beneficiario

        try:
            beneficiario = Beneficiario.objects.get(
                pk=data['beneficiario_id'], empresa=empresa
            )
        except Beneficiario.DoesNotExist:
            return Response(
                {'error': 'Beneficiario no encontrado'},
                status=status.HTTP_404_NOT_FOUND,
            )

        reintegro = ReintegroIngreso(
            empresa=empresa,
            vigencia=recaudo.vigencia,
            ingreso_recaudado=recaudo,
            rubro_ingreso=recaudo.rubro_ingreso,
            beneficiario=beneficiario,
            valor_reintegro=data['valor_reintegro'],
            motivo=data['motivo'],
            justificacion=data['justificacion'],
            fecha_solicitud=data['fecha_solicitud'],
            observaciones=data.get('observaciones', ''),
            solicitado_por=request.user,
        )

        try:
            reintegro.full_clean()
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        reintegro.save()

        return Response(
            ReintegroDetailSerializer(reintegro).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def aprobar(self, request, pk=None):
        reintegro = self.get_object()
        serializer = AprobarReintegroSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            reintegro.aprobar(
                usuario=request.user,
                numero_acto=serializer.validated_data['numero_acto'],
            )
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(ReintegroDetailSerializer(reintegro).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def pagar(self, request, pk=None):
        reintegro = self.get_object()
        serializer = PagarReintegroSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            reintegro.pagar(
                medio_pago=serializer.validated_data['medio_pago'],
                numero_comprobante=serializer.validated_data['numero_comprobante'],
            )
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(ReintegroDetailSerializer(reintegro).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def rechazar(self, request, pk=None):
        reintegro = self.get_object()
        serializer = RechazarReintegroSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            reintegro.rechazar(
                observacion=serializer.validated_data.get('observacion', '')
            )
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(ReintegroDetailSerializer(reintegro).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def anular(self, request, pk=None):
        reintegro = self.get_object()
        serializer = AnularReintegroSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            reintegro.anular(
                observacion=serializer.validated_data.get('observacion', '')
            )
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(ReintegroDetailSerializer(reintegro).data)
