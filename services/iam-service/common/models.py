"""Modelos abstractos reutilizables (UUID PK + timestamps)."""

from __future__ import annotations

import uuid

from django.db import models


class UUIDPKModel(models.Model):
    """Modelo abstracto con PK UUID v4 (no expone IDs secuenciales)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimestampedModel(models.Model):
    """Modelo abstracto con created_at / updated_at."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
