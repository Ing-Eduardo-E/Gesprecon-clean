"""Contrato — etapa contractual."""

from __future__ import annotations

from decimal import Decimal

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel
from procesos.models import ProcesoContratacion


class EstadoContrato(models.TextChoices):
    BORRADOR = "BORRADOR", "Borrador"
    PERFECCIONADO = "PERFECCIONADO", "Perfeccionado"
    EN_EJECUCION = "EN_EJECUCION", "En ejecución"
    SUSPENDIDO = "SUSPENDIDO", "Suspendido"
    TERMINADO = "TERMINADO", "Terminado"
    LIQUIDADO = "LIQUIDADO", "Liquidado"
    ANULADO = "ANULADO", "Anulado"


class Contrato(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    rp_id = models.UUIDField(null=True, blank=True, db_index=True)
    proceso = models.ForeignKey(
        ProcesoContratacion, on_delete=models.PROTECT, related_name="contratos",
    )
    contratista_id = models.UUIDField(db_index=True)
    supervisor_id = models.UUIDField(null=True, blank=True, db_index=True)
    fecha_inicio = models.DateField(null=True, blank=True)
    fecha_fin = models.DateField(null=True, blank=True)
    valor = models.DecimalField(max_digits=18, decimal_places=2,
                                  default=Decimal("0.00"))
    estado = models.CharField(
        max_length=20, choices=EstadoContrato.choices, default=EstadoContrato.BORRADOR,
    )

    class Meta:
        db_table = "contrato"
        ordering = ("tenant_id", "-created_at")
        indexes = [
            models.Index(fields=["tenant_id", "estado"]),
            models.Index(fields=["tenant_id", "contratista_id"]),
        ]
