from __future__ import annotations

from rest_framework import status, viewsets
from rest_framework.response import Response

from common.authentication import RemoteJWTAuthentication
from common.permissions import HasScopePerAction, IsAuthenticatedRemote
from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import SCOPES_LECTURA_ESCRITURA
from disponibilidad.services import crear_cdp, crear_op, crear_pp, crear_rp
from flujo.models import CDP, OP, PP, RP
from flujo.serializers import (
    CDPSerializer, OPSerializer, PPSerializer, RPSerializer,
)


class _BaseFlujoViewSet(viewsets.ModelViewSet):
    """Solo create/list/retrieve. Update/Delete del flujo se manejará en F3.4."""

    http_method_names = ["get", "post", "head", "options"]
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = SCOPES_LECTURA_ESCRITURA

    def get_queryset(self):
        return super().get_queryset().filter(
            tenant_id=tenant_id_from_request(self.request),
        )


class CDPViewSet(_BaseFlujoViewSet):
    queryset = CDP.objects.select_related("gasto").all()
    serializer_class = CDPSerializer
    filterset_fields = ["estado", "gasto"]

    def create(self, request, *args, **kwargs):
        ser = CDPSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        cdp = crear_cdp(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            gasto_id=ser.validated_data["gasto"].id,
            valor=ser.validated_data["valor"],
            fecha=ser.validated_data["fecha"],
        )
        return Response(CDPSerializer(cdp).data, status=status.HTTP_201_CREATED)


class RPViewSet(_BaseFlujoViewSet):
    queryset = RP.objects.select_related("cdp").all()
    serializer_class = RPSerializer
    filterset_fields = ["estado", "cdp"]

    def create(self, request, *args, **kwargs):
        ser = RPSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        rp = crear_rp(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            cdp_id=ser.validated_data["cdp"].id,
            valor=ser.validated_data["valor"],
            fecha=ser.validated_data["fecha"],
        )
        return Response(RPSerializer(rp).data, status=status.HTTP_201_CREATED)


class OPViewSet(_BaseFlujoViewSet):
    queryset = OP.objects.select_related("rp").all()
    serializer_class = OPSerializer
    filterset_fields = ["estado", "rp"]

    def create(self, request, *args, **kwargs):
        ser = OPSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        op = crear_op(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            rp_id=ser.validated_data["rp"].id,
            valor=ser.validated_data["valor"],
            fecha=ser.validated_data["fecha"],
        )
        return Response(OPSerializer(op).data, status=status.HTTP_201_CREATED)


class PPViewSet(_BaseFlujoViewSet):
    queryset = PP.objects.select_related("op").all()
    serializer_class = PPSerializer
    filterset_fields = ["estado", "op"]

    def create(self, request, *args, **kwargs):
        ser = PPSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        pp = crear_pp(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            op_id=ser.validated_data["op"].id,
            valor=ser.validated_data["valor"],
            fecha=ser.validated_data["fecha"],
        )
        return Response(PPSerializer(pp).data, status=status.HTTP_201_CREATED)
