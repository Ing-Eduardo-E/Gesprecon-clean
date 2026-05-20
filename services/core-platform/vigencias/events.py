"""Emisores de eventos del dominio Vigencia.

Schemas canónicos: `shared/events/core/vigencia_*.schema.json`.
"""

from __future__ import annotations

from common.outbox import enqueue_event

from .models import VigenciaFiscal


def emit_vigencia_opened(vigencia: VigenciaFiscal) -> None:
    enqueue_event(
        "core.vigencia.opened.v1",
        payload={
            "vigencia_id":    str(vigencia.id),
            "empresa_id":     str(vigencia.empresa_id),
            "anio":           vigencia.anio,
            "fecha_apertura": vigencia.fecha_apertura.isoformat() if vigencia.fecha_apertura else None,
        },
        tenant_id=vigencia.empresa_id,
    )


def emit_vigencia_closed(vigencia: VigenciaFiscal) -> None:
    enqueue_event(
        "core.vigencia.closed.v1",
        payload={
            "vigencia_id":  str(vigencia.id),
            "empresa_id":   str(vigencia.empresa_id),
            "anio":         vigencia.anio,
            "fecha_cierre": vigencia.fecha_cierre.isoformat() if vigencia.fecha_cierre else None,
        },
        tenant_id=vigencia.empresa_id,
    )


__all__ = ["emit_vigencia_opened", "emit_vigencia_closed"]
