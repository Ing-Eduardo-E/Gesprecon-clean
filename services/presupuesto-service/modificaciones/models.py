"""Modificaciones presupuestales — adición, reducción, traslado."""

from __future__ import annotations

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel
from gastos.models import GastoPresupuestal


class TipoModificacion(models.TextChoices):
    ADICION = "ADICION", "Adición"
    REDUCCION = "REDUCCION", "Reducción"
    TRASLADO = "TRASLADO", "Traslado"


class ModificacionPresupuestal(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    tipo = models.CharField(max_length=10, choices=TipoModificacion.choices)
    rubro_origen = models.ForeignKey(
        GastoPresupuestal,
        on_delete=models.PROTECT,
        null=True, blank=True,
        related_name="modificaciones_como_origen",
    )
    rubro_destino = models.ForeignKey(
        GastoPresupuestal,
        on_delete=models.PROTECT,
        null=True, blank=True,
        related_name="modificaciones_como_destino",
    )
    valor = models.DecimalField(
        max_digits=18, decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    fecha = models.DateField()
    descripcion = models.TextField(blank=True, default="")

    class Meta:
        db_table = "presupuesto_modificacion"
        ordering = ("tenant_id", "-fecha")
        indexes = [models.Index(fields=["tenant_id", "tipo"])]
