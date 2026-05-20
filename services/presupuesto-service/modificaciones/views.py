from __future__ import annotations

from rest_framework import status, viewsets
from rest_framework.response import Response

from common.authentication import RemoteJWTAuthentication
from common.permissions import HasScopePerAction, IsAuthenticatedRemote
from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import SCOPES_LECTURA_ESCRITURA
from disponibilidad.services import aplicar_modificacion
from modificaciones.models import ModificacionPresupuestal
from modificaciones.serializers import (
    ModificacionCreateSerializer,
    ModificacionReadSerializer,
)


class ModificacionViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "head", "options"]
    queryset = ModificacionPresupuestal.objects.all()
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = SCOPES_LECTURA_ESCRITURA
    filterset_fields = ["tipo"]

    def get_queryset(self):
        return super().get_queryset().filter(
            tenant_id=tenant_id_from_request(self.request),
        )

    def get_serializer_class(self):
        if self.action == "create":
            return ModificacionCreateSerializer
        return ModificacionReadSerializer

    def create(self, request, *args, **kwargs):
        ser = ModificacionCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        mod = aplicar_modificacion(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            **ser.validated_data,
        )
        return Response(ModificacionReadSerializer(mod).data,
                         status=status.HTTP_201_CREATED)
