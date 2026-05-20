"""Cache local de tenants y usuarios — contabilidad-service.

Proyecciones de dominio (CDP, RP, OP, PP, contratos, periodos de nómina)
se añadirán en fases posteriores conforme migremos los handlers.
"""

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
        db_table = "contabilidad_consumer_checkpoint"


class TenantCache(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    schema_name = models.CharField(max_length=63, blank=True, default="")
    nombre = models.CharField(max_length=200, blank=True, default="")
    nit = models.CharField(max_length=20, blank=True, default="")
    last_sync_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "contabilidad_tenant_cache"


class UserCache(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    email = models.EmailField(max_length=254, blank=True, default="")
    nombre_completo = models.CharField(max_length=200, blank=True, default="")
    tenant_id = models.UUIDField(null=True, blank=True, db_index=True)
    is_active = models.BooleanField(default=True)
    last_sync_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "contabilidad_user_cache"
