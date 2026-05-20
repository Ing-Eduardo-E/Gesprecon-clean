"""Emisores de eventos del dominio Tenant.

Llamar SIEMPRE dentro de `transaction.atomic()` junto al cambio de estado.

Schemas canónicos: `shared/events/core/tenant_*.schema.json`.
"""

from __future__ import annotations

from typing import Any, Iterable

from common.outbox import enqueue_event

from .models import Empresa


def emit_tenant_created(empresa: Empresa) -> None:
    enqueue_event(
        "core.tenant.created.v1",
        payload={
            "empresa_id":  str(empresa.id),
            "schema_name": empresa.schema_name,
            "nombre":      empresa.nombre,
            "nit":         empresa.nit,
        },
        tenant_id=empresa.id,
    )


def emit_tenant_updated(empresa: Empresa, cambios: Iterable[dict[str, Any]]) -> None:
    enqueue_event(
        "core.tenant.updated.v1",
        payload={
            "empresa_id": str(empresa.id),
            "cambios":    list(cambios),
        },
        tenant_id=empresa.id,
    )


__all__ = ["emit_tenant_created", "emit_tenant_updated"]
