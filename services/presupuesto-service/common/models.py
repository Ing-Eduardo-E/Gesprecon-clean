"""Mixins reutilizables."""

from __future__ import annotations

import uuid

from django.db import models


class UUIDPKModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TenantOwnedModel(models.Model):
    """Modelo con `tenant_id` UUID libre, indexado."""

    tenant_id = models.UUIDField(db_index=True)

    class Meta:
        abstract = True


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class AuditedModel(models.Model):
    """``created_by``/``updated_by`` como UUID — provienen del JWT (no FK)."""

    created_by = models.UUIDField(null=True, blank=True)
    updated_by = models.UUIDField(null=True, blank=True)

    class Meta:
        abstract = True
