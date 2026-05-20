"""
Middleware de Row Level Security (RLS) para GESPRECON.

Establece el rol de aplicación y la variable de sesión de PostgreSQL
(app.current_tenant) al inicio de cada request para que las políticas
RLS filtren automáticamente las filas por empresa_id.

Flujo:
1. Usuario autenticado CON empresa → SET ROLE gesprecon_app + SET tenant
2. Superadmin (sin empresa) → No cambia rol → bypasea RLS
3. No autenticado → No cambia rol → endpoints públicos sin RLS
4. Al final del request → RESET ROLE + limpiar variable

IMPORTANTE: Este middleware debe ir DESPUÉS de AuthenticationMiddleware
y TenantMiddleware para que request.user y request.empresa estén disponibles.
"""
import logging
from django.db import connection

logger = logging.getLogger(__name__)


class RLSMiddleware:
    """
    Middleware que activa Row Level Security en PostgreSQL por request.

    Solo se activa cuando:
    - La BD es PostgreSQL
    - El usuario está autenticado
    - El usuario tiene empresa asignada (no es superadmin)
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self._is_postgres = None

    def _check_postgres(self):
        """Verificar si estamos usando PostgreSQL (una sola vez)."""
        if self._is_postgres is None:
            self._is_postgres = connection.vendor == 'postgresql'
        return self._is_postgres

    def __call__(self, request):
        rls_active = False

        if self._check_postgres():
            empresa = getattr(request, 'empresa', None)

            if empresa is not None:
                try:
                    with connection.cursor() as cursor:
                        # SET ROLE primero: si esto falla no hay estado que limpiar.
                        cursor.execute("SET ROLE gesprecon_app")
                        # A partir de aquí hay session-state modificado → marcar
                        # rls_active antes del segundo SET para que el finally
                        # corra cleanup incluso si current_tenant falla.
                        rls_active = True
                        cursor.execute(
                            "SET app.current_tenant = %s",
                            [str(empresa.id)]
                        )
                except Exception as e:
                    logger.warning(
                        "⚠️ RLS: No se pudo activar para empresa %s: %s",
                        empresa.id, e
                    )

        try:
            response = self.get_response(request)
        finally:
            # Siempre limpiar al final del request
            if rls_active:
                try:
                    with connection.cursor() as cursor:
                        cursor.execute("RESET ROLE")
                        cursor.execute("SET app.current_tenant = ''")
                except Exception as e:
                    # Connection quedó con role/tenant stale — descartarla
                    # para que el pool (CONN_MAX_AGE) no la reutilice con
                    # estado de sesión tainted, lo que filtraría tenants.
                    logger.warning(
                        "⚠️ RLS: Error al resetear rol — cerrando conexión: %s", e
                    )
                    try:
                        connection.close()
                    except Exception:  # noqa: BLE001
                        pass

        return response
