"""Modificaciones contractuales — otrosíes, adiciones, prórrogas."""

from __future__ import annotations

from decimal import Decimal

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel
from contratos.models import Contrato


class TipoModificacionContrato(models.TextChoices):
    ADICION = "ADICION", "Adición"
    PRORROGA = "PRORROGA", "Prórroga"
    OTROSI = "OTROSI", "Otrosí"
    REDUCCION = "REDUCCION", "Reducción"


class ModificacionContrato(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    contrato = models.ForeignKey(
        Contrato, on_delete=models.CASCADE, related_name="modificaciones",
    )
    tipo = models.CharField(max_length=15, choices=TipoModificacionContrato.choices)
    valor = models.DecimalField(max_digits=18, decimal_places=2,
                                  default=Decimal("0.00"))
    dias = models.IntegerField(default=0)
    descripcion = models.TextField(blank=True, default="")
    fecha = models.DateField()

    class Meta:
        db_table = "modificacion_contrato"
        ordering = ("tenant_id", "-fecha")
