"""URL routing de iam-service — API pública consolidada (F2.2 B8).

Tabla de endpoints:

| Path                                          | Auth         | Scope mínimo |
|-----------------------------------------------|--------------|--------------|
| GET  /healthz/                                | público      | —            |
| GET  /readyz/                                 | público      | —            |
| GET  /.well-known/jwks.json                   | público      | —            |
| GET  /api/iam/jwks/                           | público      | —            |
| POST /api/iam/auth/login/                     | público      | —            |
| POST /api/iam/auth/refresh/                   | público      | —            |
| POST /api/iam/auth/logout/                    | público      | —            |
| POST /api/iam/auth/jwks/rotate/               | admin staff  | —            |
| /api/iam/users/...                            | JWT Bearer   | iam.read / iam.admin |
| /api/iam/roles/...                            | JWT Bearer   | iam.read / iam.admin |
| /api/iam/scopes/...                           | JWT Bearer   | iam.read / iam.admin |
| /api/iam/organizations/...                    | JWT Bearer   | iam.read / iam.admin |
| GET  /api/iam/openapi.json                    | público      | —            |
| GET  /api/iam/docs/                           | público      | —            |
| GET  /api/iam/redoc/                          | público      | —            |
| /admin/                                       | session      | django staff |

Rutas legacy (mantienen `/auth/...`, `/api/schema/`, `/api/docs/`) para no
romper integraciones existentes; nuevas integraciones deben usar `/api/iam/`.
"""

from __future__ import annotations

from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from jwks.views import JWKSAPIView, jwks_view


def healthz(_request):
    """Liveness probe — 200 si el proceso responde."""
    return JsonResponse({"service": "iam-service", "status": "ok"})


def readyz(_request):
    """Readiness probe — Postgres + Redis + JWKSKey activa.

    Devuelve 200 solo si:
    - Postgres responde `SELECT 1`.
    - Redis responde a `PING`.
    - Existe al menos una ``JWKSKey`` con ``is_active=True`` (sin esta clave
      el servicio no puede firmar JWT, así que no debe recibir tráfico).
    """
    checks: dict[str, str] = {}
    overall_ok = True

    try:
        with connection.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        checks["postgres"] = "ok"
    except Exception as exc:  # noqa: BLE001
        checks["postgres"] = f"error: {exc.__class__.__name__}"
        overall_ok = False

    try:
        from django.conf import settings as _s
        backend = _s.CACHES["default"]["BACKEND"]
        if "django_redis" not in backend:
            # En tests usamos LocMemCache; el check de redis no aplica.
            checks["redis"] = "skipped"
        else:
            from django_redis import get_redis_connection

            client = get_redis_connection("default")
            if client.ping():
                checks["redis"] = "ok"
            else:
                checks["redis"] = "error: ping_false"
                overall_ok = False
    except Exception as exc:  # noqa: BLE001
        checks["redis"] = f"error: {exc.__class__.__name__}"
        overall_ok = False

    try:
        from jwks.models import JWKSKey

        if JWKSKey.objects.filter(is_active=True).exists():
            checks["jwks_active_key"] = "ok"
        else:
            checks["jwks_active_key"] = "error: no_active_key"
            overall_ok = False
    except Exception as exc:  # noqa: BLE001
        checks["jwks_active_key"] = f"error: {exc.__class__.__name__}"
        overall_ok = False

    return JsonResponse(
        {
            "service": "iam-service",
            "status": "ready" if overall_ok else "not_ready",
            "checks": checks,
        },
        status=200 if overall_ok else 503,
    )


urlpatterns = [
    # ---- Probes + JWKS público ----
    path("healthz/", healthz, name="healthz"),
    path("readyz/", readyz, name="readyz"),
    path(".well-known/jwks.json", jwks_view, name="jwks"),

    # ---- API pública canónica ----
    path("api/iam/auth/", include("authn.urls", namespace="authn")),
    path("api/iam/", include("roles.urls", namespace="iam")),
    path("api/iam/", include("users.urls", namespace="iam-users")),
    path("api/iam/", include("organizations.urls", namespace="iam-organizations")),
    path("api/iam/jwks/", JWKSAPIView.as_view(), name="jwks-api"),

    # ---- Documentación ----
    path("api/iam/openapi.json", SpectacularAPIView.as_view(), name="iam-openapi"),
    path("api/iam/docs/", SpectacularSwaggerView.as_view(url_name="iam-openapi"),
         name="iam-swagger"),
    path("api/iam/redoc/", SpectacularRedocView.as_view(url_name="iam-openapi"),
         name="iam-redoc"),

    # ---- Aliases legacy (compatibilidad con clientes previos a B8) ----
    path("auth/", include(("authn.urls", "authn"), namespace="authn-legacy")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"),
         name="swagger-ui"),
    path("api/jwks/", JWKSAPIView.as_view(), name="jwks-api-legacy"),

    # ---- Django admin ----
    path("admin/", admin.site.urls),
]
