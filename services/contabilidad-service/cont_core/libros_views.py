"""ViewSets read-only de libros contables + saldos."""

from __future__ import annotations

from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from common.authentication import RemoteJWTAuthentication
from common.permissions import HasScopePerAction, IsAuthenticatedRemote
from common.tenant import tenant_id_from_request

from .libros_serializers import (
    LibroAuxiliarBancosSerializer,
    LibroAuxiliarCajaSerializer,
    LibroDiarioSerializer,
    LibroMayorSerializer,
)
from .libros_service import LibrosContablesService
from .models import (
    LibroAuxiliarBancos,
    LibroAuxiliarCaja,
    LibroDiario,
    LibroMayor,
)

SCOPE_READ = "contabilidad.read"

LIBROS_SCOPES = {
    "list": SCOPE_READ,
    "retrieve": SCOPE_READ,
    "saldos": SCOPE_READ,
}


class _LibroBaseViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = LIBROS_SCOPES

    def get_queryset(self):
        qs = super().get_queryset()
        tenant_id = tenant_id_from_request(self.request)
        qs = qs.filter(tenant_id=tenant_id)

        params = self.request.query_params
        vigencia = params.get("vigencia")
        mes = params.get("mes")
        cuenta = params.get("cuenta")
        if vigencia:
            qs = qs.filter(vigencia=vigencia)
        if mes:
            qs = qs.filter(mes=mes)
        if cuenta:
            qs = qs.filter(cuenta_id=cuenta)
        return qs


class LibroDiarioViewSet(_LibroBaseViewSet):
    queryset = LibroDiario.objects.select_related("cuenta", "comprobante", "comprobante__tipo")
    serializer_class = LibroDiarioSerializer


class LibroMayorViewSet(_LibroBaseViewSet):
    queryset = LibroMayor.objects.select_related("cuenta")
    serializer_class = LibroMayorSerializer

    @action(detail=False, methods=["get"], url_path="saldos")
    def saldos(self, request):
        tenant_id = tenant_id_from_request(request)
        vigencia = request.query_params.get("vigencia")
        mes = request.query_params.get("mes")
        if not vigencia:
            raise ValidationError({"vigencia": "Parámetro requerido."})
        try:
            vigencia_int = int(vigencia)
        except (TypeError, ValueError) as exc:
            raise ValidationError({"vigencia": "Debe ser entero."}) from exc
        mes_int = None
        if mes is not None:
            try:
                mes_int = int(mes)
            except (TypeError, ValueError) as exc:
                raise ValidationError({"mes": "Debe ser entero."}) from exc
        saldos = LibrosContablesService.obtener_saldos(
            tenant_id=tenant_id, vigencia=vigencia_int, mes=mes_int,
        )
        return Response(saldos)


class LibroAuxiliarBancosViewSet(_LibroBaseViewSet):
    queryset = LibroAuxiliarBancos.objects.select_related("cuenta", "comprobante")
    serializer_class = LibroAuxiliarBancosSerializer


class LibroAuxiliarCajaViewSet(_LibroBaseViewSet):
    queryset = LibroAuxiliarCaja.objects.select_related("cuenta", "comprobante")
    serializer_class = LibroAuxiliarCajaSerializer
