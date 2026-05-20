"""
F3.6.5 — Outbox centralizado del monolito.

Pattern outbox transaccional: cada evento se persiste en la misma DB
que el dato de negocio, dentro de la misma transacción. Un proceso
externo (consumer) drena la tabla y publica al broker.

Multi-tenant: ``tenant_id`` referencia ``Empresa.pk`` o ``Tenant.pk``
según la convención del módulo emisor. Es nullable porque algunos
eventos globales (configuración del sistema) no pertenecen a un
tenant específico.

Idempotencia:
- ``dedupe_key`` único en BD evita doble inserción si la misma operación
  intenta emitir dos veces (ej. retry en pipeline de Excel).
"""
from __future__ import annotations

from django.db import models
from django.utils import timezone


class OutboxEvent(models.Model):
    """Evento pendiente de despacho hacia el broker."""

    topic = models.CharField(max_length=200, db_index=True)
    dedupe_key = models.CharField(max_length=300, db_index=True, unique=True)
    payload = models.JSONField()
    tenant_id = models.IntegerField(null=True, blank=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    available_at = models.DateTimeField(default=timezone.now)
    processed_at = models.DateTimeField(null=True, blank=True)
    attempts = models.IntegerField(default=0)

    class Meta:
        app_label = "comun"
        db_table = "comun_outbox_event"
        ordering = ["id"]
        indexes = [
            models.Index(fields=["processed_at", "available_at"], name="cmn_outbox_pend_idx"),
            models.Index(fields=["topic", "created_at"], name="cmn_outbox_topic_idx"),
        ]

    def __str__(self) -> str:  # pragma: no cover
        estado = "procesado" if self.processed_at else "pendiente"
        return f"{self.topic} ({estado})"


__all__ = ["OutboxEvent"]
