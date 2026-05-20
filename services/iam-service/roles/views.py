"""CRUD + acciones para Role / Scope.

Scopes requeridos:
- ``iam.admin``  → todas las mutaciones (create/update/delete + assign/remove).
- ``iam.read``   → list/retrieve.

Sesiones de Django admin (``is_staff``) eluden el chequeo de scope para
permitir bootstrap manual sin tener todavía un token con ``iam.admin``.
"""

from __future__ import annotations

from django.db import IntegrityError
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.response import Response

from authn.authentication import IAMJWTAuthentication
from authn.permissions import HasScope
from roles.models import Role, RoleScope, Scope, UserRole
from roles.serializers import (
    AssignRoleSerializer,
    RoleScopeMutationSerializer,
    RoleSerializer,
    ScopeSerializer,
)
from rest_framework.authentication import SessionAuthentication


class IsStaffOrHasScope(BasePermission):
    """Permite acceso a usuarios staff (sesión admin) o con los scopes requeridos.

    `view.required_scopes` define los scopes para el camino no-staff.
    """

    def has_permission(self, request: Request, view) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if getattr(request.user, "is_staff", False):
            return True
        return HasScope().has_permission(request, view)


@extend_schema_view(
    list=extend_schema(summary="Listar roles", tags=["roles"]),
    retrieve=extend_schema(summary="Detalle de rol", tags=["roles"]),
    create=extend_schema(summary="Crear rol", tags=["roles"]),
    update=extend_schema(summary="Reemplazar rol", tags=["roles"]),
    partial_update=extend_schema(summary="Actualizar parcialmente", tags=["roles"]),
    destroy=extend_schema(summary="Eliminar rol (no `is_system`)", tags=["roles"]),
)
class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.all().order_by("code")
    serializer_class = RoleSerializer
    authentication_classes = [IAMJWTAuthentication, SessionAuthentication]
    permission_classes = [IsStaffOrHasScope]
    lookup_field = "pk"

    @property
    def required_scopes(self) -> list[str]:
        if self.action in ("list", "retrieve", "assigned_users"):
            return ["iam.read"]
        return ["iam.admin"]

    def perform_destroy(self, instance: Role) -> None:
        if instance.is_system:
            raise IntegrityError("No se puede eliminar un rol de sistema.")
        instance.delete()

    # ---- Asignación rol ↔ usuario ----

    @extend_schema(
        request=AssignRoleSerializer,
        responses={201: OpenApiResponse(description="Rol asignado.")},
        tags=["roles"],
    )
    @action(detail=True, methods=["post"], url_path="assign")
    def assign(self, request: Request, pk=None) -> Response:
        role = self.get_object()
        ser = AssignRoleSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ur, created = UserRole.objects.get_or_create(
            user_id=ser.validated_data["user_id"],
            role=role,
            defaults={"assigned_by": request.user
                      if getattr(request.user, "id", None) else None},
        )
        return Response(
            {"id": str(ur.id), "user_id": str(ur.user_id), "role": role.code,
             "created": created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    @extend_schema(
        request=AssignRoleSerializer,
        responses={204: OpenApiResponse(description="Rol removido.")},
        tags=["roles"],
    )
    @action(detail=True, methods=["post"], url_path="remove")
    def remove(self, request: Request, pk=None) -> Response:
        role = self.get_object()
        ser = AssignRoleSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        deleted, _ = UserRole.objects.filter(
            user_id=ser.validated_data["user_id"], role=role
        ).delete()
        return Response(
            {"deleted": deleted},
            status=status.HTTP_200_OK if deleted else status.HTTP_404_NOT_FOUND,
        )

    # ---- Asignación scope ↔ rol ----

    @extend_schema(
        request=RoleScopeMutationSerializer,
        responses={201: OpenApiResponse(description="Scope agregado al rol.")},
        tags=["roles"],
    )
    @action(detail=True, methods=["post"], url_path="scopes/add")
    def add_scope(self, request: Request, pk=None) -> Response:
        role = self.get_object()
        ser = RoleScopeMutationSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        scope = Scope.objects.get(code=ser.validated_data["scope_code"])
        rs, created = RoleScope.objects.get_or_create(
            role=role, scope=scope,
            defaults={"granted_by": request.user
                      if getattr(request.user, "id", None) else None},
        )
        return Response(
            {"id": str(rs.id), "role": role.code, "scope": scope.code,
             "created": created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    @extend_schema(
        request=RoleScopeMutationSerializer,
        responses={200: OpenApiResponse(description="Scope removido del rol.")},
        tags=["roles"],
    )
    @action(detail=True, methods=["post"], url_path="scopes/remove")
    def remove_scope(self, request: Request, pk=None) -> Response:
        role = self.get_object()
        ser = RoleScopeMutationSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        deleted, _ = RoleScope.objects.filter(
            role=role, scope__code=ser.validated_data["scope_code"]
        ).delete()
        return Response(
            {"deleted": deleted},
            status=status.HTTP_200_OK if deleted else status.HTTP_404_NOT_FOUND,
        )


@extend_schema_view(
    list=extend_schema(summary="Listar scopes", tags=["roles"]),
    retrieve=extend_schema(summary="Detalle de scope", tags=["roles"]),
    create=extend_schema(summary="Crear scope", tags=["roles"]),
    update=extend_schema(summary="Reemplazar scope", tags=["roles"]),
    partial_update=extend_schema(summary="Actualizar parcialmente", tags=["roles"]),
    destroy=extend_schema(summary="Eliminar scope (no `is_system`)", tags=["roles"]),
)
class ScopeViewSet(viewsets.ModelViewSet):
    queryset = Scope.objects.all().order_by("code")
    serializer_class = ScopeSerializer
    authentication_classes = [IAMJWTAuthentication, SessionAuthentication]
    permission_classes = [IsStaffOrHasScope]

    @property
    def required_scopes(self) -> list[str]:
        if self.action in ("list", "retrieve"):
            return ["iam.read"]
        return ["iam.admin"]

    def perform_destroy(self, instance: Scope) -> None:
        if instance.is_system:
            raise IntegrityError("No se puede eliminar un scope de sistema.")
        instance.delete()
