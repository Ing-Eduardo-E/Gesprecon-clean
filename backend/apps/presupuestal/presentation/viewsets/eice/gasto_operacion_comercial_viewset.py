"""
ViewSet para Gastos de Operación Comercial EICE
"""
from django.db.models import Sum
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.comun.permissions import HasPermiso

from apps.presupuestal.models import GastoOperacionComercialEICE
from apps.presupuestal.presentation.serializers.eice import (
    GastoOperacionComercialListSerializer,
    GastoOperacionComercialDetailSerializer,
    GastoOperacionComercialCreateSerializer,
)


class GastoOperacionComercialViewSet(viewsets.ModelViewSet):
    """
    CRUD + resumen para Gastos de Operación Comercial EICE.

    Endpoints:
    - GET    /api/presupuestal/eice/gastos-comerciales/
    - POST   /api/presupuestal/eice/gastos-comerciales/
    - GET    /api/presupuestal/eice/gastos-comerciales/{id}/
    - PATCH  /api/presupuestal/eice/gastos-comerciales/{id}/
    - DELETE /api/presupuestal/eice/gastos-comerciales/{id}/
    - GET    /api/presupuestal/eice/gastos-comerciales/resumen/
    """
    permission_classes = [IsAuthenticated]
    filterset_fields = ['vigencia', 'categoria']

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'resumen']:
            return [IsAuthenticated(), HasPermiso('presupuesto.ver')]
        elif self.action in ['create']:
            return [IsAuthenticated(), HasPermiso('presupuesto.crear')]
        elif self.action in ['update', 'partial_update']:
            return [IsAuthenticated(), HasPermiso('presupuesto.modificar')]
        elif self.action in ['destroy']:
            return [IsAuthenticated(), HasPermiso('presupuesto.modificar')]
        return [IsAuthenticated()]

    def get_queryset(self):
        qs = GastoOperacionComercialEICE.objects.filter(
            empresa=self.request.user.empresa,
        ).select_related('vigencia', 'empresa', 'rubro')

        vigencia = self.request.query_params.get('vigencia')
        if vigencia:
            qs = qs.filter(vigencia_id=vigencia)

        categoria = self.request.query_params.get('categoria')
        if categoria:
            qs = qs.filter(categoria=categoria)

        return qs

    def get_serializer_class(self):
        if self.action == 'list':
            return GastoOperacionComercialListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return GastoOperacionComercialCreateSerializer
        return GastoOperacionComercialDetailSerializer

    @action(detail=False, methods=['get'])
    def resumen(self, request):
        """Resumen agrupado por categoría para la vigencia indicada."""
        vigencia_id = request.query_params.get('vigencia')
        if not vigencia_id:
            return Response(
                {'detail': 'Debe indicar el parámetro vigencia.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        qs = GastoOperacionComercialEICE.objects.filter(
            empresa=request.user.empresa,
            vigencia_id=vigencia_id,
        )

        resumen = qs.values('categoria').annotate(
            total_apropiado=Sum('valor_apropiado'),
            total_comprometido=Sum('valor_comprometido'),
            total_obligado=Sum('valor_obligado'),
            total_pagado=Sum('valor_pagado'),
        ).order_by('categoria')

        totales = qs.aggregate(
            total_apropiado=Sum('valor_apropiado'),
            total_comprometido=Sum('valor_comprometido'),
            total_obligado=Sum('valor_obligado'),
            total_pagado=Sum('valor_pagado'),
        )

        from apps.presupuestal.models import CategoriaGastoComercial
        categorias_map = dict(CategoriaGastoComercial.choices)

        for item in resumen:
            item['categoria_display'] = categorias_map.get(item['categoria'], item['categoria'])

        return Response({
            'por_categoria': list(resumen),
            'totales': totales,
        })
