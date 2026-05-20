"""Emisores de eventos del dominio Configuracion.

Schemas canónicos: `shared/events/core/festivo_*.schema.json`.
"""

from __future__ import annotations

from common.outbox import enqueue_event

from .models import FestivoEmpresa


def emit_festivo_created(festivo: FestivoEmpresa) -> None:
    enqueue_event(
        "core.festivo.created.v1",
        payload={
            "festivo_id": str(festivo.id),
            "empresa_id": str(festivo.empresa_id),
            "fecha":      festivo.fecha.isoformat() if festivo.fecha else None,
            "nombre":     festivo.nombre,
            "recurrente": festivo.es_recurrente,
        },
        tenant_id=festivo.empresa_id,
    )


def emit_festivo_deleted(festivo_id: str, empresa_id: str) -> None:
    enqueue_event(
        "core.festivo.deleted.v1",
        payload={
            "festivo_id": str(festivo_id),
            "empresa_id": str(empresa_id),
        },
        tenant_id=empresa_id,
    )


__all__ = ["emit_festivo_created", "emit_festivo_deleted"]
