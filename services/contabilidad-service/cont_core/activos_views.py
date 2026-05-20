"""ViewSets de activos fijos + depreciación (F3.5.e)."""

from __future__ import annotations

from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response

from common.authentication import RemoteJWTAuthentication
from common.permissions import HasScopePerAction, IsAuthenticatedRemote
from common.tenant import tenant_id_from_request, user_id_from_request

from .activos_serializers import (
    ActivoFijoSerializer,
    DepreciacionMensualSerializer,
    GenerarDepreciacionSerializer,
)
from .activos_service import (
    ActivoNoDepreciableError,
    DepreciacionDuplicadaError,
    DepreciacionService,
    PeriodoCerradoError,
)
from .models import ActivoFijo, DepreciacionMensual, PeriodoContable

SCOPE_READ = "contabilidad.read"
SCOPE_WRITE = "contabilidad.write"

DEFAULT_SCOPES = {
    "list": SCOPE_READ,
    "retrieve": SCOPE_READ,
    "create": SCOPE_WRITE,
    "update": SCOPE_WRITE,
    "partial_update": SCOPE_WRITE,
    "destroy": SCOPE_WRITE,
    "depreciacion": SCOPE_WRITE,
}


class ActivoFijoViewSet(viewsets.ModelViewSet):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = DEFAULT_SCOPES
    serializer_class = ActivoFijoSerializer
    queryset = ActivoFijo.objects.select_related(
        "cuenta_activo",
        "cuenta_depreciacion_acumulada",
        "cuenta_gasto_depreciacion",
    )

    def get_queryset(self):
        qs = super().get_queryset()
        tenant_id = tenant_id_from_request(self.request)
        return qs.filter(tenant_id=tenant_id)

    @action(
        detail=True,
        methods=["post"],
        url_path="depreciacion",
        serializer_class=GenerarDepreciacionSerializer,
    )
    def depreciacion(self, request, pk=None):
        activo = self.get_object()
        body = GenerarDepreciacionSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        vigencia = body.validated_data["vigencia"]
        mes = body.validated_data["mes"]

        try:
            periodo = PeriodoContable.objects.get(
                tenant_id=activo.tenant_id, vigencia=vigencia, mes=mes,
            )
        except PeriodoContable.DoesNotExist as exc:
            raise NotFound(
                f"No existe período {vigencia}-{mes:02d}."
            ) from exc

        try:
            dep = DepreciacionService.generar_asiento_depreciacion(
                activo, periodo, user_id=user_id_from_request(request),
            )
        except DepreciacionDuplicadaError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except (ActivoNoDepreciableError, PeriodoCerradoError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc

        return Response(
            DepreciacionMensualSerializer(dep).data,
            status=status.HTTP_201_CREATED,
        )


class DepreciacionMensualViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = {"list": SCOPE_READ, "retrieve": SCOPE_READ}
    serializer_class = DepreciacionMensualSerializer
    queryset = DepreciacionMensual.objects.select_related("activo", "asiento_contable")

    def get_queryset(self):
        qs = super().get_queryset()
        tenant_id = tenant_id_from_request(self.request)
        qs = qs.filter(tenant_id=tenant_id)
        params = self.request.query_params
        vigencia = params.get("vigencia")
        mes = params.get("mes")
        activo = params.get("activo")
        if vigencia:
            qs = qs.filter(vigencia=vigencia)
        if mes:
            qs = qs.filter(mes=mes)
        if activo:
            qs = qs.filter(activo_id=activo)
        return qs
