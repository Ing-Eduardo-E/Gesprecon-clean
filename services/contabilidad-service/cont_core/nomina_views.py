"""ViewSets nómina contable (F3.5.f)."""

from __future__ import annotations

from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.authentication import RemoteJWTAuthentication
from common.permissions import HasScopePerAction, IsAuthenticatedRemote
from common.tenant import tenant_id_from_request

from .models import (
    ComprobanteEgresoNomina,
    ComprobantePagoPILA,
    DetalleEgresoNomina,
    DetalleEmpleadoPILA,
    FirmanteComprobanteEgreso,
)
from .nomina_serializers import (
    ComprobanteEgresoNominaSerializer,
    ComprobantePagoPILASerializer,
    DetalleEgresoNominaSerializer,
    DetalleEmpleadoPILASerializer,
    FirmanteComprobanteEgresoSerializer,
)

SCOPE_READ = "contabilidad.read"
SCOPE_WRITE = "contabilidad.write"

CRUD_SCOPES = {
    "list": SCOPE_READ,
    "retrieve": SCOPE_READ,
    "create": SCOPE_WRITE,
    "update": SCOPE_WRITE,
    "partial_update": SCOPE_WRITE,
    "destroy": SCOPE_WRITE,
    "detalles": SCOPE_READ,
}


class _BaseNomViewSet(viewsets.ModelViewSet):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = CRUD_SCOPES

    def get_queryset(self):
        qs = super().get_queryset()
        tenant_id = tenant_id_from_request(self.request)
        return qs.filter(tenant_id=tenant_id)


class ComprobanteEgresoNominaViewSet(_BaseNomViewSet):
    queryset = ComprobanteEgresoNomina.objects.prefetch_related("detalles", "firmantes")
    serializer_class = ComprobanteEgresoNominaSerializer

    @action(detail=True, methods=["get"], url_path="detalles")
    def detalles(self, request, pk=None):
        egreso = self.get_object()
        qs = egreso.detalles.all()
        return Response(DetalleEgresoNominaSerializer(qs, many=True).data)


class FirmanteComprobanteEgresoViewSet(_BaseNomViewSet):
    queryset = FirmanteComprobanteEgreso.objects.select_related("comprobante")
    serializer_class = FirmanteComprobanteEgresoSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        egreso_id = self.request.query_params.get("egreso")
        if egreso_id:
            qs = qs.filter(comprobante_id=egreso_id)
        return qs


class ComprobantePagoPILAViewSet(_BaseNomViewSet):
    queryset = ComprobantePagoPILA.objects.prefetch_related("detalles")
    serializer_class = ComprobantePagoPILASerializer

    @action(detail=True, methods=["get"], url_path="detalles")
    def detalles(self, request, pk=None):
        pila = self.get_object()
        qs = pila.detalles.all()
        return Response(DetalleEmpleadoPILASerializer(qs, many=True).data)
