"""Modelos de la app common — `MigrationIdMap` (B3) + `Outbox` (B6)."""

from __future__ import annotations

import uuid

from django.db import models


class MigrationIdMap(models.Model):
    """Mapeo histórico BigInt(monolito) ↔ UUID(servicio).

    Tabla SHARED — vive en `public`. Cualquier servicio que importe del monolito
    consulta y poblá esta tabla durante el import.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model = models.CharField(
        max_length=100,
        help_text='Etiqueta canónica del modelo: "<app_label>.<ModelName>" (ej. "tenants.Empresa").',
    )
    old_id = models.BigIntegerField(help_text="ID legacy (BigInt) del monolito.")
    new_id = models.UUIDField(help_text="ID nuevo (UUID) en el servicio.")
    migrated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "common"
        db_table = "common_migration_id_map"
        verbose_name = "Mapeo de ID migrado"
        verbose_name_plural = "Mapeo de IDs migrados"
        constraints = [
            models.UniqueConstraint(fields=["model", "old_id"], name="uniq_migration_model_old_id"),
            models.UniqueConstraint(fields=["model", "new_id"], name="uniq_migration_model_new_id"),
        ]
        indexes = [
            models.Index(fields=["model", "old_id"], name="migration_model_old_idx"),
            models.Index(fields=["model", "new_id"], name="migration_model_new_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.model}: {self.old_id} → {self.new_id}"


# ============================================================================
# Outbox transaccional (B6)
# ============================================================================

class Outbox(models.Model):
    """Outbox transaccional para eventos de dominio.

    Patrón: cada operación de negocio que cambie estado escribe un row aquí
    DENTRO de la misma `transaction.atomic()`. Un dispatcher externo lee filas
    con `processed_at IS NULL` y las publica en Redis Streams.

    Garantiza at-least-once delivery: si el commit falla, no hay evento;
    si el publish falla, queda PENDIENTE y se reintenta.

    Tabla SHARED — vive en `public`. Eventos cross-tenant (`core.tenant.*`)
    y per-tenant comparten la tabla; el discriminador es `payload.tenant_id`.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_type = models.CharField(
        max_length=200,
        help_text="Tipo canónico: `<bounded-context>.<aggregate>.<verb>.<version>` (ej. `core.tenant.created.v1`).",
    )
    payload = models.JSONField(
        help_text="`data` específico del evento. El envelope completo se arma al publicar.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(
        null=True, blank=True,
        help_text="Timestamp de publicación exitosa al broker. NULL = PENDIENTE.",
    )
    attempts = models.IntegerField(
        default=0, help_text="Número de intentos de publicación (incluye fallos).",
    )
    last_error = models.TextField(blank=True, default="")

    class Meta:
        app_label = "common"
        db_table = "common_outbox"
        verbose_name = "Outbox event"
        verbose_name_plural = "Outbox events"
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["created_at"], name="outbox_created_idx"),
            models.Index(fields=["processed_at"], name="outbox_processed_idx"),
            models.Index(fields=["event_type"], name="outbox_event_type_idx"),
            # Cubre la consulta del dispatcher: WHERE processed_at IS NULL ORDER BY created_at
            models.Index(
                fields=["created_at"],
                name="outbox_pending_idx",
                condition=models.Q(processed_at__isnull=True),
            ),
        ]

    def __str__(self) -> str:
        marca = "✓" if self.processed_at else "⧗"
        return f"{marca} {self.event_type} ({self.id})"

    @property
    def is_pending(self) -> bool:
        return self.processed_at is None
