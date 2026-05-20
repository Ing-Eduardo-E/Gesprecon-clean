"""Outbox transaccional."""

from __future__ import annotations

import uuid

from django.db import models


class Outbox(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_type = models.CharField(max_length=200)
    payload = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    attempts = models.IntegerField(default=0)
    last_error = models.TextField(blank=True, default="")

    class Meta:
        db_table = "presupuesto_outbox"
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["created_at"], name="pres_out_created_idx"),
            models.Index(fields=["processed_at"], name="pres_out_processed_idx"),
            models.Index(fields=["event_type"], name="pres_out_evtype_idx"),
            models.Index(
                fields=["created_at"], name="pres_out_pending_idx",
                condition=models.Q(processed_at__isnull=True),
            ),
        ]

    def __str__(self) -> str:
        return f"{self.event_type} ({self.id})"
