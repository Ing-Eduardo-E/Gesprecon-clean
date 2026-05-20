"""URL routing procurement-service."""

from __future__ import annotations

from django.db import connection
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)


def healthz(_request):
    return JsonResponse({"service": "procurement-service", "status": "ok"})


def readyz(_request):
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

    return JsonResponse(
        {
            "service": "procurement-service",
            "status": "ready" if overall_ok else "not_ready",
            "checks": checks,
        },
        status=200 if overall_ok else 503,
    )


urlpatterns = [
    path("healthz/", healthz, name="healthz"),
    path("readyz/", readyz, name="readyz"),

    path("api/contratacion/", include("procesos.urls", namespace="procesos")),
    path("api/contratacion/", include("contratos.urls", namespace="contratos")),
    path("api/contratacion/", include("estudios_previos.urls",
                                       namespace="estudios_previos")),
    path("api/contratacion/", include("garantias.urls", namespace="garantias")),
    path("api/contratacion/", include("modificaciones_contrato.urls",
                                       namespace="modificaciones_contrato")),
    path("api/contratacion/", include("supervision.urls", namespace="supervision")),
    path("api/contratacion/", include("liquidacion.urls", namespace="liquidacion")),

    path("api/contratacion/openapi.json", SpectacularAPIView.as_view(), name="schema"),
    path("api/contratacion/docs/",
         SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/contratacion/redoc/",
         SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
