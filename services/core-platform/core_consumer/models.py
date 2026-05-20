"""Modelos del consumidor cross-servicio en core-platform.

``ConsumerCheckpoint`` persiste el último id leído de cada Redis Stream
producido por iam-service (o cualquier otro emisor). Gemelo simétrico del
modelo en `iam_consumer/` (iam-service).
"""

from __future__ import annotations

from django.db import models


class ConsumerCheckpoint(models.Model):
    stream_name = models.CharField(primary_key=True, max_length=200)
    last_id = models.CharField(max_length=64, default="0-0")
    events_processed = models.BigIntegerField(default=0)
    last_error = models.TextField(blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "core_consumer_checkpoint"
        ordering = ("stream_name",)

    def __str__(self) -> str:
        return f"{self.stream_name}@{self.last_id}"
