"""Cache local de tenants y usuarios (proyección desde eventos)."""

from __future__ import annotations

import uuid

from django.db import models


class ConsumerCheckpoint(models.Model):
    stream_name = models.CharField(primary_key=True, max_length=200)
    last_id = models.CharField(max_length=64, default="0-0")
    events_processed = models.BigIntegerField(default=0)
    last_error = models.TextField(blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "presupuesto_consumer_checkpoint"
        ordering = ("stream_name",)


class TenantCache(models.Model):
    """Cache local mínima de tenants — alimentada por `iam.tenant.updated.v1`."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    schema_name = models.CharField(max_length=63, blank=True, default="")
    nombre = models.CharField(max_length=200, blank=True, default="")
    nit = models.CharField(max_length=20, blank=True, default="")
    domain = models.CharField(max_length=253, blank=True, default="")
    last_sync_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "presupuesto_tenant_cache"


class UserCache(models.Model):
    """Cache local mínima de usuarios — alimentada por `core.user.*`."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    email = models.EmailField(max_length=254, blank=True, default="")
    nombre_completo = models.CharField(max_length=200, blank=True, default="")
    tenant_id = models.UUIDField(null=True, blank=True, db_index=True)
    is_active = models.BooleanField(default=True)
    last_sync_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "presupuesto_user_cache"
