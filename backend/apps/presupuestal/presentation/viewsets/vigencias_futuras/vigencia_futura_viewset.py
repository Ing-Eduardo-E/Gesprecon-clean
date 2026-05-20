"""
ViewSet para Vigencias Futuras Presupuestales
Ley 819/2003 Art. 10 - Decreto 111/1996
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum, Q
from django.core.exceptions import ValidationError
from decimal import Decimal

from apps.comun.permissions import HasPermiso
from apps.presupuestal.infrastructure.models.vigencias_futuras import (
    AutorizacionVigenciaFutura,
    DetalleVigenciaFutura,
)
from apps.presupuestal.domain.value_objects.estados_vigencia_futura import (
    EstadoVigenciaFutura,
)
from apps.presupuestal.presentation.serializers.vigencias_futuras import (
    AutorizacionVigenciaFuturaListSerializer,
    AutorizacionVigenciaFuturaDetailSerializer,
    AutorizacionVigenciaFuturaCreateSerializer,
    AprobarVigenciaFuturaSerializer,
    AnularVigenciaFuturaSerializer,
)


class AutorizacionVigenciaFuturaViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar Autorizaciones de Vigencias Futuras

    Endpoints:
    - GET  /api/presupuestal/vigencias-futuras/              - Listar
    - GET  /api/presupuestal/vigencias-futuras/{id}/         - Detalle
    - POST /api/presupuestal/vigencias-futuras/              - Crear
    - POST /api/presupuestal/vigencias-futuras/{id}/aprobar/ - Aprobar
    - POST /api/presupuestal/vigencias-futuras/{id}/anular/  - Anular
    - GET  /api/presupuestal/vigencias-futuras/resumen/      - Resumen estadístico
    """
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'resumen']:
            return [IsAuthenticated(), HasPermiso('presupuesto.ver')]
        elif self.action in ['create']:
            return [IsAuthenticated(), HasPermiso('presupuesto.crear')]
        elif self.action in ['aprobar', 'anular']:
            return [IsAuthenticated(), HasPermiso('presupuesto.aprobar')]
        elif self.action in ['update', 'partial_update']:
            return [IsAuthenticated(), HasPermiso('presupuesto.modificar')]
        elif self.action in ['destroy']:
            return [IsAuthenticated(), HasPermiso('presupuesto.aprobar')]
        return [IsAuthenticated()]

    def get_queryset(self):
        """Filtra por empresa del usuario autenticado (multi-tenancy)"""
        queryset = AutorizacionVigenciaFutura.objects.filter(
            empresa=self.request.user.empresa
        ).select_related(
            'empresa',
            'vigencia_solicitud',
            'rubro',
            'solicitante',
            'aprobador',
            'cdp_vinculado',
            'rp_vinculado',
        ).prefetch_related(
            'detalles',
        )

        # Filtros por query params
        tipo = self.request.query_params.get('tipo')
        if tipo:
            queryset = queryset.filter(tipo=tipo)

        estado = self.request.query_params.get('estado')
        if estado:
            queryset = queryset.filter(estado=estado)

        vigencia = self.request.query_params.get('vigencia_solicitud')
        if vigencia:
            queryset = queryset.filter(vigencia_solicitud_id=vigencia)

        rubro = self.request.query_params.get('rubro')
        if rubro:
            queryset = queryset.filter(rubro_id=rubro)

        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(numero_autorizacion__icontains=search) |
                Q(objeto__icontains=search) |
                Q(justificacion__icontains=search)
            )

        return queryset

    def get_serializer_class(self):
        if self.action == 'create':
            return AutorizacionVigenciaFuturaCreateSerializer
        elif self.action == 'retrieve':
            return AutorizacionVigenciaFuturaDetailSerializer
        elif self.action == 'aprobar':
            return AprobarVigenciaFuturaSerializer
        elif self.action == 'anular':
            return AnularVigenciaFuturaSerializer
        return AutorizacionVigenciaFuturaListSerializer

    @action(detail=True, methods=['post'], url_path='aprobar')
    def aprobar(self, request, pk=None):
        """Aprueba una autorización de vigencia futura"""
        autorizacion = self.get_object()
        serializer = AprobarVigenciaFuturaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            autorizacion.aprobar(
                usuario=request.user,
                numero_acto=serializer.validated_data['numero_acto_aprobacion'],
                observaciones=serializer.validated_data.get('observaciones', ''),
            )
        except ValidationError as e:
            return Response(
                {'detail': str(e.message if hasattr(e, 'message') else e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            AutorizacionVigenciaFuturaDetailSerializer(autorizacion).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=['post'], url_path='anular')
    def anular(self, request, pk=None):
        """Anula una autorización de vigencia futura"""
        autorizacion = self.get_object()
        serializer = AnularVigenciaFuturaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            autorizacion.anular(
                usuario=request.user,
                justificacion=serializer.validated_data['justificacion'],
            )
        except ValidationError as e:
            return Response(
                {'detail': str(e.message if hasattr(e, 'message') else e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            AutorizacionVigenciaFuturaDetailSerializer(autorizacion).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=['get'], url_path='resumen')
    def resumen(self, request):
        """Resumen estadístico de vigencias futuras por estado y tipo"""
        qs = self.get_queryset()

        from apps.presupuestal.domain.value_objects.estados_vigencia_futura import TipoVigenciaFutura

        por_estado = {
            estado_value: qs.filter(estado=estado_value).count()
            for estado_value, _ in EstadoVigenciaFutura.choices
        }

        por_tipo = {
            tipo_value: qs.filter(tipo=tipo_value).count()
            for tipo_value, _ in TipoVigenciaFutura.choices
        }

        total_valor = qs.aggregate(total=Sum('valor_total'))['total'] or Decimal('0')

        return Response({
            'total_autorizaciones': qs.count(),
            'total_valor': total_valor,
            'por_estado': por_estado,
            'por_tipo': por_tipo,
        })
