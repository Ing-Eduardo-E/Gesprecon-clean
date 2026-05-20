"""Views SIA + SUI (F3.5.i)."""

from __future__ import annotations

from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from common.authentication import RemoteJWTAuthentication
from common.permissions import HasScopePerAction, IsAuthenticatedRemote
from common.tenant import tenant_id_from_request

from .models import MapeoTaxonomiaSUI, ReglaMapeoPUC, TaxonomiaSUI
from .sia_service import SIAF01Service, SIAF03Service, SIAF06AService
from .sui_serializers import (
    MapeoTaxonomiaSUISerializer,
    ReglaMapeoPUCSerializer,
    TaxonomiaSUISerializer,
)
from .sui_service import (
    SUIFC01Service,
    SUIFC03Service,
    SUIFC04Service,
    SUIFC09Service,
    SUIFC15Service,
)
from .event_emitter import emit
from .events import (
    EVENT_SIA_F01_GENERADO,
    EVENT_SIA_F03_GENERADO,
    EVENT_SIA_F06A_GENERADO,
    EVENT_SUI_FC01_GENERADO,
    EVENT_SUI_FC03_GENERADO,
    EVENT_SUI_FC04_GENERADO,
    EVENT_SUI_FC09_GENERADO,
    EVENT_SUI_FC15_GENERADO,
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
}


class _BaseSUIViewSet(viewsets.ModelViewSet):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = CRUD_SCOPES

    def get_queryset(self):
        qs = super().get_queryset()
        tenant_id = tenant_id_from_request(self.request)
        return qs.filter(tenant_id=tenant_id)


class TaxonomiaSUIViewSet(_BaseSUIViewSet):
    queryset = TaxonomiaSUI.objects.all()
    serializer_class = TaxonomiaSUISerializer


class MapeoTaxonomiaSUIViewSet(_BaseSUIViewSet):
    queryset = MapeoTaxonomiaSUI.objects.select_related("codigo_sui", "cuenta_puc", "regla")
    serializer_class = MapeoTaxonomiaSUISerializer


class ReglaMapeoPUCViewSet(_BaseSUIViewSet):
    queryset = ReglaMapeoPUC.objects.all()
    serializer_class = ReglaMapeoPUCSerializer


# ----------------------------------------------------------------------
# Generación de reportes
# ----------------------------------------------------------------------


def _parse_int(request, key, requerido=True, *, min_v=None, max_v=None):
    v = request.query_params.get(key)
    if v is None:
        if requerido:
            raise ValidationError({key: "Parámetro requerido."})
        return None
    try:
        n = int(v)
    except (TypeError, ValueError) as exc:
        raise ValidationError({key: "Debe ser entero."}) from exc
    if min_v is not None and n < min_v:
        raise ValidationError({key: f"Debe ser >= {min_v}."})
    if max_v is not None and n > max_v:
        raise ValidationError({key: f"Debe ser <= {max_v}."})
    return n


class _ReporteAPIView(APIView):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    required_scope = SCOPE_READ
    service_class = None
    event_type: str | None = None

    def get(self, request):
        vigencia = _parse_int(request, "vigencia")
        mes = _parse_int(request, "mes", requerido=False, min_v=1, max_v=12) or 12
        tenant_id = tenant_id_from_request(request)
        contenido, hash_ = self.service_class.generar(
            tenant_id=tenant_id, vigencia=vigencia, mes=mes,
        )
        if self.event_type:
            emit(
                self.event_type,
                tenant_id=tenant_id,
                payload={
                    "vigencia": vigencia,
                    "mes": mes,
                    "hash_sha256": hash_,
                    "bytes": len(contenido),
                },
                dedupe_key=f"{self.event_type}:{tenant_id}:{vigencia}:{mes:02d}:{hash_}",
            )
        return Response({
            "vigencia": vigencia,
            "mes": mes,
            "hash_sha256": hash_,
            "csv": contenido.decode("utf-8"),
        })


# SIA
class SIAF01View(_ReporteAPIView):
    service_class = SIAF01Service
    event_type = EVENT_SIA_F01_GENERADO


class SIAF03View(_ReporteAPIView):
    service_class = SIAF03Service
    event_type = EVENT_SIA_F03_GENERADO


class SIAF06AView(_ReporteAPIView):
    service_class = SIAF06AService
    event_type = EVENT_SIA_F06A_GENERADO


# SUI
class SUIFC01View(_ReporteAPIView):
    service_class = SUIFC01Service
    event_type = EVENT_SUI_FC01_GENERADO


class SUIFC03View(_ReporteAPIView):
    service_class = SUIFC03Service
    event_type = EVENT_SUI_FC03_GENERADO


class SUIFC04View(_ReporteAPIView):
    service_class = SUIFC04Service
    event_type = EVENT_SUI_FC04_GENERADO


class SUIFC09View(_ReporteAPIView):
    service_class = SUIFC09Service
    event_type = EVENT_SUI_FC09_GENERADO


class SUIFC15View(_ReporteAPIView):
    service_class = SUIFC15Service
    event_type = EVENT_SUI_FC15_GENERADO
