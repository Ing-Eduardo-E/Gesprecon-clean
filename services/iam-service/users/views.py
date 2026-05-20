"""UserViewSet — CRUD + set-password.

Reglas de seguridad:
- No self-delete: un usuario autenticado no puede borrarse a sí mismo.
- No eliminar / desactivar usuarios ``is_system=True``.
- ``password`` solo cambia vía ``POST /users/{id}/set-password/``.
- Auditoría: created_by/updated_by se rellenan automáticamente.
"""

from __future__ import annotations

from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from authn.authentication import IAMJWTAuthentication
from roles.views import IsStaffOrHasScope
from users.models import User
from users.serializers import (
    SetPasswordSerializer,
    UserCreateSerializer,
    UserUpdateSerializer,
)


def _audit_user(request: Request) -> User | None:
    user = getattr(request, "user", None)
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    return user if getattr(user, "pk", None) else None


@extend_schema_view(
    list=extend_schema(summary="Listar usuarios", tags=["users"]),
    retrieve=extend_schema(summary="Detalle de usuario", tags=["users"]),
    create=extend_schema(
        summary="Crear usuario",
        description="Crea un usuario con `password` (Argon2). Solo aquí se acepta `password` por body.",
        tags=["users"],
    ),
    update=extend_schema(summary="Reemplazar usuario", tags=["users"]),
    partial_update=extend_schema(summary="Actualizar parcialmente", tags=["users"]),
    destroy=extend_schema(
        summary="Eliminar usuario",
        description="No permite self-delete ni eliminar usuarios `is_system=True`.",
        tags=["users"],
    ),
)
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("email")
    authentication_classes = [IAMJWTAuthentication, SessionAuthentication]
    permission_classes = [IsStaffOrHasScope]
    lookup_field = "pk"

    @property
    def required_scopes(self) -> list[str]:
        if self.action in ("list", "retrieve"):
            return ["iam.read"]
        return ["iam.admin"]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserUpdateSerializer

    # ---- Auditoría ----

    def perform_create(self, serializer):
        actor = _audit_user(self.request)
        serializer.save(created_by=actor, updated_by=actor)

    def perform_update(self, serializer):
        serializer.save(updated_by=_audit_user(self.request))

    # ---- Borrado ----

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        actor = _audit_user(request)
        if actor and actor.pk == instance.pk:
            return Response(
                {"detail": "No puedes eliminar tu propio usuario."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if instance.is_system:
            return Response(
                {"detail": "No se puede eliminar un usuario de sistema."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)

    # ---- Cambio de password ----

    @extend_schema(
        request=SetPasswordSerializer,
        responses={204: OpenApiResponse(description="Contraseña actualizada.")},
        tags=["users"],
    )
    @action(detail=True, methods=["post"], url_path="set-password")
    def set_password(self, request: Request, pk=None) -> Response:
        target = self.get_object()
        ser = SetPasswordSerializer(data=request.data, context={"user": target})
        ser.is_valid(raise_exception=True)
        target.set_password(ser.validated_data["new_password"])
        target.updated_by = _audit_user(request)
        target.save(update_fields=["password", "updated_by", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)
