"""Liquidación contractual — acta final."""

from __future__ import annotations

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel
from contratos.models import Contrato


class Liquidacion(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    contrato = models.OneToOneField(
        Contrato, on_delete=models.CASCADE, related_name="liquidacion",
    )
    acta = models.JSONField(default=dict)
    fecha = models.DateField()

    class Meta:
        db_table = "liquidacion"
