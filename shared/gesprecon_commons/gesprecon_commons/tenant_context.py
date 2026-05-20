"""Context manager para activar el tenant actual en código async/sync.

Pensado para workers que procesan jobs/eventos: el handler activa el tenant
del payload antes de ejecutar la lógica de negocio.

Uso:

    with tenant_context(tenant_id=uuid):
        ... lógica que asume tenant activo ...

    tid = get_current_tenant_id()  # devuelve el UUID actual o None
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_current_tenant_id: ContextVar[uuid.UUID | None] = ContextVar("gesprecon_tenant_id", default=None)


def get_current_tenant_id() -> uuid.UUID | None:
    return _current_tenant_id.get()


@contextmanager
def tenant_context(tenant_id: uuid.UUID) -> Iterator[None]:
    """Activa `tenant_id` en el contexto actual. Restaura el anterior al salir."""
    token = _current_tenant_id.set(tenant_id)
    try:
        yield
    finally:
        _current_tenant_id.reset(token)


class TenantNotActiveError(RuntimeError):
    """Se intentó usar `require_current_tenant_id()` sin tenant activo."""


def require_current_tenant_id() -> uuid.UUID:
    """Devuelve el tenant actual o lanza `TenantNotActiveError`."""
    tid = _current_tenant_id.get()
    if tid is None:
        raise TenantNotActiveError(
            "No hay tenant activo en el contexto. Usar `tenant_context(...)` antes."
        )
    return tid


__all__ = [
    "tenant_context",
    "get_current_tenant_id",
    "require_current_tenant_id",
    "TenantNotActiveError",
]
