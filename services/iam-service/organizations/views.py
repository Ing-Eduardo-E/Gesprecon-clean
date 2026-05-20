"""OrganizationViewSet — CRUD + soft-delete + assign/remove-user + outbox.

Reglas:
- soft-delete con ``deleted_at`` (la fila no se borra).
- ``schema_name`` inmutable tras creación.
- No eliminar (soft) una organización con usuarios ACTIVE en ``OrganizationUser``.
- Toda mutación encola un evento ``iam.tenant.<verbo>.v1`` en el outbox dentro
  de la misma ``transaction.atomic()`` que el cambio de dominio.
"""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from authn.authentication import IAMJWTAuthentication
from iam_outbox.publish import enqueue_event
from organizations.models import (
    Organization,
    OrganizationUser,
    OrganizationUserStatus,
)
from organizations.serializers import (
    AssignUserSerializer,
    OrganizationSerializer,
    OrganizationUserReadSerializer,
)
from roles.views import IsStaffOrHasScope


def _audit_user(request: Request):
    user = getattr(request, "user", None)
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    return user if getattr(user, "pk", None) else None


def _tenant_payload(org: Organization) -> dict:
    return {
        "tenant_id": str(org.id),
        "schema_name": org.schema_name,
        "domain": org.domain,
        "nombre": org.nombre,
        "nit": org.nit,
    }


@extend_schema_view(
    list=extend_schema(
        summary="Listar organizaciones",
        description="Excluye soft-deleted por defecto. `?include_deleted=1` las incluye.",
        tags=["organizations"],
    ),
    retrieve=extend_schema(summary="Detalle de organización", tags=["organizations"]),
    create=extend_schema(
        summary="Crear organización (emite `iam.tenant.created.v1`)",
        tags=["organizations"],
    ),
    update=extend_schema(
        summary="Reemplazar organización (emite `iam.tenant.updated.v1` si hay cambios)",
        tags=["organizations"],
    ),
    partial_update=extend_schema(
        summary="Actualizar parcialmente (emite `iam.tenant.updated.v1`)",
        tags=["organizations"],
    ),
    destroy=extend_schema(
        summary="Soft-delete (emite `iam.tenant.deleted.v1`)",
        description="No elimina si hay usuarios ACTIVE en la organización.",
        tags=["organizations"],
    ),
)
class OrganizationViewSet(viewsets.ModelViewSet):
    serializer_class = OrganizationSerializer
    authentication_classes = [IAMJWTAuthentication, SessionAuthentication]
    permission_classes = [IsStaffOrHasScope]
    lookup_field = "pk"

    def get_queryset(self):
        qs = Organization.objects.all().order_by("nombre")
        # Por defecto ocultamos los soft-deleted; con ?include_deleted=1 se incluyen.
        if self.request.query_params.get("include_deleted") != "1":
            qs = qs.filter(deleted_at__isnull=True)
        return qs

    @property
    def required_scopes(self) -> list[str]:
        if self.action in ("list", "retrieve", "members"):
            return ["iam.read"]
        return ["iam.admin"]

    # ---- Create / Update ----

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            actor = _audit_user(request)
            org = serializer.save(created_by=actor, updated_by=actor)
            enqueue_event(
                "iam.tenant.created.v1",
                _tenant_payload(org),
                tenant_id=org.id,
            )
        return Response(self.get_serializer(org).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        before = {
            "nombre": instance.nombre, "nit": instance.nit,
            "domain": instance.domain, "schema_name": instance.schema_name,
            "status": instance.status, "is_active": instance.is_active,
        }
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            org = serializer.save(updated_by=_audit_user(request))
            changed = sorted(
                f for f, v in before.items() if getattr(org, f) != v
            )
            if changed:
                enqueue_event(
                    "iam.tenant.updated.v1",
                    {**_tenant_payload(org), "changed_fields": changed},
                    tenant_id=org.id,
                )
        return Response(self.get_serializer(org).data)

    # ---- Soft-delete ----

    def destroy(self, request, *args, **kwargs):
        org = self.get_object()
        if org.deleted_at is not None:
            return Response(
                {"detail": "La organización ya estaba eliminada."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if OrganizationUser.objects.filter(
            organization=org, status=OrganizationUserStatus.ACTIVE,
        ).exists():
            return Response(
                {"detail": "No se puede eliminar una organización con usuarios activos."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            now = timezone.now()
            org.deleted_at = now
            org.is_active = False
            org.updated_by = _audit_user(request)
            org.save(update_fields=["deleted_at", "is_active", "updated_by", "updated_at"])
            enqueue_event(
                "iam.tenant.deleted.v1",
                {
                    "tenant_id": str(org.id),
                    "schema_name": org.schema_name,
                    "deleted_at": now.isoformat(),
                },
                tenant_id=org.id,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    # ---- Membership ----

    @extend_schema(
        request=AssignUserSerializer,
        responses={201: OpenApiResponse(description="Usuario asignado.")},
        tags=["organizations"],
    )
    @action(detail=True, methods=["post"], url_path="assign-user")
    def assign_user(self, request: Request, pk=None) -> Response:
        org = self.get_object()
        ser = AssignUserSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        membership, created = OrganizationUser.objects.update_or_create(
            organization=org,
            user_id=ser.validated_data["user_id"],
            defaults={
                "org_role": ser.validated_data.get("org_role", ""),
                "status": OrganizationUserStatus.ACTIVE,
                "assigned_by": _audit_user(request),
            },
        )
        return Response(
            OrganizationUserReadSerializer(membership).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    @extend_schema(
        request=AssignUserSerializer,
        responses={200: OpenApiResponse(description="Usuario removido (inactivado).")},
        tags=["organizations"],
    )
    @action(detail=True, methods=["post"], url_path="remove-user")
    def remove_user(self, request: Request, pk=None) -> Response:
        org = self.get_object()
        ser = AssignUserSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        updated = OrganizationUser.objects.filter(
            organization=org, user_id=ser.validated_data["user_id"],
        ).update(status=OrganizationUserStatus.INACTIVE)
        return Response(
            {"deactivated": updated},
            status=status.HTTP_200_OK if updated else status.HTTP_404_NOT_FOUND,
        )

    @action(detail=True, methods=["get"], url_path="members")
    def members(self, _request: Request, pk=None) -> Response:
        org = self.get_object()
        qs = (OrganizationUser.objects
              .filter(organization=org)
              .select_related("user", "organization")
              .order_by("user__email"))
        return Response(OrganizationUserReadSerializer(qs, many=True).data)
