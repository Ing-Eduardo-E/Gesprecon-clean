"""ViewSets de Estados Financieros (F3.5.d).

Tres "viewsets reporte" (read-only, sin queryset CRUD) y tres CRUD para
notas / políticas / parametrización.
"""

from __future__ import annotations

from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import action

from common.authentication import RemoteJWTAuthentication
from common.permissions import HasScopePerAction, IsAuthenticatedRemote
from common.tenant import tenant_id_from_request

from .eeff_serializers import (
    NotaEstadosFinancierosSerializer,
    ParametrizacionEntidadSerializer,
    PoliticaContableSerializer,
)
from .eeff_service import (
    BalanceComprobacionService,
    ECPNService,
    EFEService,
    NotasEstadosFinancierosService,
)
from .event_emitter import emit
from .events import EVENT_ESTADO_FINANCIERO_GENERADO
from .models import (
    NotaEstadosFinancieros,
    ParametrizacionEntidad,
    PoliticaContable,
)

SCOPE_READ = "contabilidad.read"
SCOPE_WRITE = "contabilidad.write"


def _vigencia_int(request, requerido: bool = True) -> int | None:
    v = request.query_params.get("vigencia")
    if v is None:
        if requerido:
            raise ValidationError({"vigencia": "Parámetro requerido."})
        return None
    try:
        return int(v)
    except (TypeError, ValueError) as exc:
        raise ValidationError({"vigencia": "Debe ser entero."}) from exc


def _mes_int(request) -> int | None:
    m = request.query_params.get("mes")
    if m is None:
        return None
    try:
        mes = int(m)
    except (TypeError, ValueError) as exc:
        raise ValidationError({"mes": "Debe ser entero."}) from exc
    if not (1 <= mes <= 12):
        raise ValidationError({"mes": "Debe estar entre 1 y 12."})
    return mes


# ----------------------------------------------------------------------
# Reportes (APIView)
# ----------------------------------------------------------------------


class _ReadScopedAPIView(APIView):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    required_scope = SCOPE_READ


class BalanceComprobacionView(_ReadScopedAPIView):
    def get(self, request):
        vigencia = _vigencia_int(request)
        mes = _mes_int(request)
        tenant_id = tenant_id_from_request(request)
        data = BalanceComprobacionService.generar(
            tenant_id=tenant_id, vigencia=vigencia, mes=mes,
        )
        emit(
            EVENT_ESTADO_FINANCIERO_GENERADO,
            tenant_id=tenant_id,
            payload={"tipo": "BALANCE", "vigencia": vigencia, "mes": mes},
            dedupe_key=f"eeff:BALANCE:{tenant_id}:{vigencia}:{mes}",
        )
        return Response(data)


class ECPNView(_ReadScopedAPIView):
    def get(self, request):
        vigencia = _vigencia_int(request)
        comparativa = request.query_params.get("vigencia_comparativa")
        comparativa_int = None
        if comparativa is not None:
            try:
                comparativa_int = int(comparativa)
            except (TypeError, ValueError) as exc:
                raise ValidationError(
                    {"vigencia_comparativa": "Debe ser entero."}
                ) from exc
        tenant_id = tenant_id_from_request(request)
        data = ECPNService.generar(
            tenant_id=tenant_id,
            vigencia=vigencia,
            vigencia_comparativa=comparativa_int,
        )
        emit(
            EVENT_ESTADO_FINANCIERO_GENERADO,
            tenant_id=tenant_id,
            payload={
                "tipo": "ECPN",
                "vigencia": vigencia,
                "vigencia_comparativa": comparativa_int,
            },
            dedupe_key=f"eeff:ECPN:{tenant_id}:{vigencia}:{comparativa_int}",
        )
        return Response(data)


class EFEView(_ReadScopedAPIView):
    def get(self, request):
        vigencia = _vigencia_int(request)
        metodo = request.query_params.get("metodo", "DIRECTO")
        tenant_id = tenant_id_from_request(request)
        try:
            data = EFEService.generar(
                tenant_id=tenant_id, vigencia=vigencia, metodo=metodo,
            )
        except ValueError as exc:
            raise ValidationError({"metodo": str(exc)}) from exc
        emit(
            EVENT_ESTADO_FINANCIERO_GENERADO,
            tenant_id=tenant_id,
            payload={"tipo": "EFE", "vigencia": vigencia, "metodo": metodo},
            dedupe_key=f"eeff:EFE:{tenant_id}:{vigencia}:{metodo}",
        )
        return Response(data)


# ----------------------------------------------------------------------
# CRUD: parametrización / políticas / notas
# ----------------------------------------------------------------------


CRUD_SCOPES = {
    "list": SCOPE_READ,
    "retrieve": SCOPE_READ,
    "create": SCOPE_WRITE,
    "update": SCOPE_WRITE,
    "partial_update": SCOPE_WRITE,
    "destroy": SCOPE_WRITE,
    "arbol": SCOPE_READ,
}


class _BaseEEFFViewSet(viewsets.ModelViewSet):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = CRUD_SCOPES

    def get_queryset(self):
        qs = super().get_queryset()
        tenant_id = tenant_id_from_request(self.request)
        return qs.filter(tenant_id=tenant_id)


class ParametrizacionEntidadViewSet(_BaseEEFFViewSet):
    queryset = ParametrizacionEntidad.objects.all()
    serializer_class = ParametrizacionEntidadSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]


class PoliticaContableViewSet(_BaseEEFFViewSet):
    queryset = PoliticaContable.objects.prefetch_related("cuentas_afectadas")
    serializer_class = PoliticaContableSerializer


class NotaEstadosFinancierosViewSet(_BaseEEFFViewSet):
    queryset = NotaEstadosFinancieros.objects.prefetch_related("cuentas_referenciadas")
    serializer_class = NotaEstadosFinancierosSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        vigencia = self.request.query_params.get("vigencia")
        if vigencia:
            qs = qs.filter(vigencia=vigencia)
        return qs

    @action(detail=False, methods=["get"], url_path="arbol")
    def arbol(self, request):
        vigencia = _vigencia_int(request)
        tenant_id = tenant_id_from_request(request)
        arbol = NotasEstadosFinancierosService.listar_arbol(tenant_id, vigencia)
        return Response(arbol)
