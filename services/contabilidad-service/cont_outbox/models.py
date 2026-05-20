from __future__ import annotations

import uuid

from django.db import models


class Outbox(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_type = models.CharField(max_length=200)
    payload = models.JSONField()
    dedupe_key = models.CharField(max_length=300, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    attempts = models.IntegerField(default=0)
    last_error = models.TextField(blank=True, default="")

    class Meta:
        db_table = "contabilidad_outbox"
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["created_at"], name="cont_out_created_idx"),
            models.Index(fields=["processed_at"], name="cont_out_processed_idx"),
            models.Index(fields=["event_type"], name="cont_out_evtype_idx"),
            models.Index(
                fields=["created_at"], name="cont_out_pending_idx",
                condition=models.Q(processed_at__isnull=True),
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["dedupe_key"],
                condition=models.Q(dedupe_key__isnull=False),
                name="cont_outbox_dedupe_key_uniq",
            ),
        ]
