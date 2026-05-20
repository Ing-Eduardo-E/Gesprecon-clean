"""Presupuesto de Ingresos."""

from __future__ import annotations

from decimal import Decimal

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel
from rubros.models import RubroPresupuestal


CENTAVO = Decimal("0.01")


class EstadoIngreso(models.TextChoices):
    ACTIVO = "ACTIVO", "Activo"
    CERRADO = "CERRADO", "Cerrado"


class IngresoPresupuestal(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    rubro = models.ForeignKey(
        RubroPresupuestal,
        on_delete=models.PROTECT,
        related_name="ingresos",
    )
    descripcion = models.TextField(blank=True, default="")
    valor_inicial = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    valor_modificado = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    valor_recaudado = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    estado = models.CharField(
        max_length=10, choices=EstadoIngreso.choices, default=EstadoIngreso.ACTIVO,
    )

    class Meta:
        db_table = "ingreso_presupuestal"
        ordering = ("tenant_id", "rubro__codigo")
        indexes = [models.Index(fields=["tenant_id", "estado"])]
