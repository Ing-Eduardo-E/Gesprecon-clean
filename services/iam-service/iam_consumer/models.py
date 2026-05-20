"""Modelos del consumidor cross-servicio.

``ConsumerCheckpoint`` persiste el último id leído de cada Redis Stream, de
modo que un restart del proceso continúe desde donde quedó (en vez de releer
todo). También se usa como llave de idempotencia frente a re-entregas.
"""

from __future__ import annotations

from django.db import models


class ConsumerCheckpoint(models.Model):
    """Cursor de lectura por Redis Stream.

    ``stream_name`` actúa como PK (no hay UUID). ``last_id`` guarda el id
    Redis Streams (ej. ``"1709152800123-0"``). ``"0-0"`` es el sentinel
    "leer desde el inicio".
    """

    stream_name = models.CharField(primary_key=True, max_length=200)
    last_id = models.CharField(max_length=64, default="0-0")

    events_processed = models.BigIntegerField(default=0)
    last_error = models.TextField(blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "iam_consumer_checkpoint"
        ordering = ("stream_name",)

    def __str__(self) -> str:
        return f"{self.stream_name}@{self.last_id}"
