"""Outbox transaccional para eventos emitidos por iam-service.

Mismo contrato que `core-platform.common.Outbox`: el dispatcher (worker)
lo lee, arma el `EventEnvelope` desde `payload` y publica en el broker.
"""

from __future__ import annotations

import uuid

from django.db import models


class Outbox(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    event_type = models.CharField(
        max_length=200,
        help_text="`<bounded-context>.<aggregate>.<verb>.<version>` — ej. `iam.tenant.created.v1`.",
    )
    payload = models.JSONField(
        help_text="`data` específico del evento. Envelope completo al publicar."
    )

    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(
        null=True, blank=True,
        help_text="Timestamp de publicación exitosa al broker. NULL = PENDIENTE.",
    )
    attempts = models.IntegerField(default=0)
    last_error = models.TextField(blank=True, default="")

    class Meta:
        db_table = "iam_outbox"
        ordering = ["created_at"]
        verbose_name = "Outbox event"
        verbose_name_plural = "Outbox events"
        indexes = [
            models.Index(fields=["created_at"], name="iam_outbox_created_idx"),
            models.Index(fields=["processed_at"], name="iam_outbox_processed_idx"),
            models.Index(fields=["event_type"], name="iam_outbox_event_type_idx"),
            models.Index(
                fields=["created_at"],
                name="iam_outbox_pending_idx",
                condition=models.Q(processed_at__isnull=True),
            ),
        ]

    def __str__(self) -> str:
        return f"{self.event_type} ({self.id})"
