"""TenantResolverMiddleware — guard explícito de 404 JSON para hosts desconocidos.

Se ejecuta ANTES de `django_tenants.middleware.main.TenantMainMiddleware`.
Su único trabajo es:
  - Validar que el `Host` corresponda a un `EmpresaDomain` registrado o a un host
    público conocido (localhost, testserver).
  - Si no, devolver 404 JSON estandarizado {"detail": "Tenant not found", ...}.

TenantMainMiddleware (siguiente en la cadena) se encarga de la activación real
del schema. No duplicamos esa lógica aquí.

Paths exentos (siempre permitidos sin requerir tenant):
  - /healthz, /readyz
  - /admin (sólo accesible desde public — superadmin)
  - /api/schema, /api/docs (drf-spectacular)
"""

from __future__ import annotations

import logging
from typing import Callable, Iterable

from django.http import HttpRequest, HttpResponse, JsonResponse

logger = logging.getLogger(__name__)

PUBLIC_HOSTS: frozenset[str] = frozenset({
    "localhost",
    "127.0.0.1",
    "testserver",
})

EXEMPT_PATH_PREFIXES: tuple[str, ...] = (
    "/healthz",
    "/readyz",
    "/admin",
    "/api/schema",
    "/api/docs",
)


class TenantResolverMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if self._is_exempt(request.path):
            return self.get_response(request)

        host = request.get_host().split(":")[0]
        if host in PUBLIC_HOSTS:
            return self.get_response(request)

        if not self._domain_exists(host):
            logger.info("Tenant no encontrado para host=%s path=%s", host, request.path)
            return JsonResponse(
                {"detail": "Tenant not found", "host": host},
                status=404,
            )

        return self.get_response(request)

    @staticmethod
    def _is_exempt(path: str) -> bool:
        return path.startswith(EXEMPT_PATH_PREFIXES)

    @staticmethod
    def _domain_exists(host: str) -> bool:
        # Import diferido — apps aún no listas al cargar el módulo.
        from tenants.models import EmpresaDomain

        try:
            return EmpresaDomain.objects.filter(domain=host).exists()
        except Exception as exc:
            # Fallo de DB no debe romper healthz/readyz — pero esos ya están exentos.
            logger.error("Error consultando EmpresaDomain: %s", exc)
            return False


__all__: Iterable[str] = ["TenantResolverMiddleware"]
