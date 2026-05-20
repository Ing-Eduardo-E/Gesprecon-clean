"""Endpoints internos `/api/core/tenants/internal/*` (F3.2).

Reservados para procesos administrativos: scripts de migración, jobs
de mantenimiento, pruebas de integración. **No deben publicarse al
frontend**.

Doble candado:
- ``IsAuthenticatedJWT`` + scope ``iam.admin`` (mismo control que el resto).
- Header obligatorio ``X-Internal-Token: <CORE_INTERNAL_TOKEN>``. Sin él
  la respuesta es 403, aunque el JWT sea válido.

El token se configura por env (``CORE_INTERNAL_TOKEN``) y, si no está,
ningún endpoint interno responde — diseño fail-closed.
"""

from __future__ import annotations

from django.conf import settings
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from common.outbox import enqueue_event
from core_platform.auth.jwt_validator import JWTAuthentication
from core_platform.auth.permissions import HasScope, IsAuthenticatedJWT
from tenants.models import Empresa, EmpresaDomain
from user_readmodel.migrator import migrate


class HasInternalToken(BasePermission):
    """Exige header ``X-Internal-Token`` igual a ``settings.CORE_INTERNAL_TOKEN``."""

    message = "Endpoint reservado a procesos internos."

    def has_permission(self, request, _view) -> bool:
        expected = getattr(settings, "CORE_INTERNAL_TOKEN", "") or ""
        if not expected:
            return False
        received = request.META.get("HTTP_X_INTERNAL_TOKEN", "") or ""
        return received == expected


class _InternalView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticatedJWT, HasScope, HasInternalToken]
    required_scope = "iam.admin"


class InternalTenantsSyncView(_InternalView):
    """``POST /api/core/tenants/internal/sync/`` — corre el migrador con un body JSON."""

    @extend_schema(
        request=dict,
        responses={
            200: OpenApiResponse(description="Reporte de migración."),
            400: OpenApiResponse(description="Body inválido."),
        },
        tags=["internal"],
    )
    def post(self, request: Request) -> Response:
        body = request.data
        rows = body.get("rows") if isinstance(body, dict) else body
        dry_run = bool(body.get("dry_run") if isinstance(body, dict) else False)

        if not isinstance(rows, list):
            return Response(
                {"detail": "Se esperaba `rows` lista o JSON array."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        report = migrate(rows, apply=not dry_run)
        return Response(report.as_dict(), status=status.HTTP_200_OK)


class InternalTenantsRefreshView(_InternalView):
    """``POST /api/core/tenants/internal/refresh/`` — re-emite eventos `iam.tenant.created.v1`
    para todas las Empresas locales activas (útil para replay de consumers downstream)."""

    @extend_schema(
        request=None,
        responses={200: OpenApiResponse(description="Cantidad de eventos encolados.")},
        tags=["internal"],
    )
    def post(self, _request: Request) -> Response:
        emitted = 0
        for empresa in Empresa.objects.filter(activa=True):
            dom = EmpresaDomain.objects.filter(tenant=empresa, is_primary=True).first()
            enqueue_event(
                "iam.tenant.created.v1",
                {
                    "tenant_id": str(empresa.id),
                    "schema_name": empresa.schema_name,
                    "domain": dom.domain if dom else "",
                    "nombre": empresa.nombre,
                    "nit": empresa.nit,
                },
                tenant_id=empresa.id,
            )
            emitted += 1
        return Response({"emitted": emitted}, status=status.HTTP_200_OK)


class InternalDomainsListView(_InternalView):
    """``GET /api/core/tenants/internal/domains/`` — lista todos los dominios."""

    @extend_schema(
        responses={200: OpenApiResponse(description="Lista de dominios registrados.")},
        tags=["internal"],
    )
    def get(self, _request: Request) -> Response:
        data = [
            {
                "tenant_id": str(d.tenant_id),
                "domain": d.domain,
                "is_primary": d.is_primary,
            }
            for d in EmpresaDomain.objects.select_related("tenant").all()
        ]
        return Response(data, status=status.HTTP_200_OK)
