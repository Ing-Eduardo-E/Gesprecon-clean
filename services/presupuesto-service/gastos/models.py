"""Presupuesto de Gastos — acumula compromiso/obligado/pagado.

``disponible = valor_modificado - valor_comprometido``
``saldo_obligado = valor_comprometido - valor_obligado``
``saldo_por_pagar = valor_obligado - valor_pagado``
"""

from __future__ import annotations

from decimal import Decimal

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel
from rubros.models import RubroPresupuestal


class EstadoGasto(models.TextChoices):
    ACTIVO = "ACTIVO", "Activo"
    CERRADO = "CERRADO", "Cerrado"


class GastoPresupuestal(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    rubro = models.ForeignKey(
        RubroPresupuestal,
        on_delete=models.PROTECT,
        related_name="gastos",
    )
    descripcion = models.TextField(blank=True, default="")

    valor_inicial = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    valor_modificado = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    valor_comprometido = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    valor_obligado = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    valor_pagado = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))

    estado = models.CharField(
        max_length=10, choices=EstadoGasto.choices, default=EstadoGasto.ACTIVO,
    )

    class Meta:
        db_table = "gasto_presupuestal"
        ordering = ("tenant_id", "rubro__codigo")
        indexes = [models.Index(fields=["tenant_id", "estado"])]

    @property
    def disponible(self) -> Decimal:
        return Decimal(self.valor_modificado) - Decimal(self.valor_comprometido)

    @property
    def saldo_por_obligar(self) -> Decimal:
        return Decimal(self.valor_comprometido) - Decimal(self.valor_obligado)

    @property
    def saldo_por_pagar(self) -> Decimal:
        return Decimal(self.valor_obligado) - Decimal(self.valor_pagado)
