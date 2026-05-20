"""URL routing de core-platform.

B4 expone los 14 endpoints de §4.1 del plan F2 bajo `/api/`:

  SHARED (acceso desde public schema vía superadmin):
    /api/empresas/                              Empresa CRUD
    /api/empresas-dominios/                     EmpresaDomain CRUD
    /api/departamentos/                         Catálogo DANE
    /api/municipios/                            Catálogo DANE
    /api/catalogos-entidades/                   Entidades genéricas (EPS, AFP, ...)

  TENANT (acceso bajo schema activo, resuelto por `TenantMainMiddleware`):
    /api/vigencias/                             Vigencia + acciones :cerrar :abrir
    /api/festivos/                              FestivoEmpresa
    /api/configuracion/dias-laborales/          Historial de configuración
    /api/configuracion/responsables/            Responsables del sistema (firmantes)
    /api/configuracion/responsables-rol-documento/   M:N rol×documento
"""

from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)


def healthz(_request):
    """Liveness probe — siempre 200 si el proceso responde."""
    return JsonResponse({"service": "core-platform", "status": "ok"})


def readyz(_request):
    """Readiness probe — verifica Postgres y Redis."""
    checks: dict[str, str] = {}
    overall_ok = True

    # Postgres
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        checks["postgres"] = "ok"
    except Exception as exc:  # noqa: BLE001
        checks["postgres"] = f"error: {exc.__class__.__name__}"
        overall_ok = False

    # Redis (vía django-redis si está disponible)
    try:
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

    status_code = 200 if overall_ok else 503
    return JsonResponse(
        {
            "service": "core-platform",
            "status": "ready" if overall_ok else "not_ready",
            "checks": checks,
        },
        status=status_code,
    )


urlpatterns = [
    path("healthz/", healthz, name="healthz"),
    path("readyz/", readyz, name="readyz"),
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),

    # Routers por app (registran su prefijo dentro del router)
    path("api/", include("tenants.urls")),
    path("api/", include("ubicaciones.urls")),
    path("api/", include("catalogos.urls")),
    path("api/", include("vigencias.urls")),
    path("api/", include("configuracion.urls")),

    # F3.1 — proyecciones read-only de tenants/usuarios para consumo externo.
    path("api/core/", include("user_readmodel.urls", namespace="core-readmodel")),
]
