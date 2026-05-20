"""Supervisión + informes."""

from __future__ import annotations

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel
from contratos.models import Contrato


class Supervision(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    contrato = models.ForeignKey(
        Contrato, on_delete=models.CASCADE, related_name="supervisiones",
    )
    supervisor_id = models.UUIDField(db_index=True)
    informes = models.JSONField(default=list)

    class Meta:
        db_table = "supervision"
        ordering = ("tenant_id", "contrato_id")
