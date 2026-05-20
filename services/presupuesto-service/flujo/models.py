"""Flujo CDP → RP → OP → PP.

Cadena:
- CDP afecta `Gasto.valor_comprometido` cuando se CERTIFICA.
- RP detalla el compromiso (1 RP por CDP en MVP F3.3).
- OP causa la obligación (afecta `Gasto.valor_obligado`).
- PP paga la obligación (afecta `Gasto.valor_pagado`).
"""

from __future__ import annotations

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel
from gastos.models import GastoPresupuestal


class EstadoCDP(models.TextChoices):
    ELABORADO = "ELABORADO", "Elaborado"
    CERTIFICADO = "CERTIFICADO", "Certificado"
    ANULADO = "ANULADO", "Anulado"
    EXPIRADO = "EXPIRADO", "Expirado"


class EstadoRP(models.TextChoices):
    EXPEDIDO = "EXPEDIDO", "Expedido"
    ANULADO = "ANULADO", "Anulado"


class EstadoOP(models.TextChoices):
    CAUSADA = "CAUSADA", "Causada"
    ANULADA = "ANULADA", "Anulada"
    PAGADA = "PAGADA", "Pagada"


class EstadoPP(models.TextChoices):
    PAGADO = "PAGADO", "Pagado"
    ANULADO = "ANULADO", "Anulado"


_MONEY = dict(max_digits=18, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])


class CDP(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    gasto = models.ForeignKey(GastoPresupuestal, on_delete=models.PROTECT, related_name="cdps")
    valor = models.DecimalField(**_MONEY)
    fecha = models.DateField()
    estado = models.CharField(max_length=15, choices=EstadoCDP.choices,
                               default=EstadoCDP.CERTIFICADO)

    class Meta:
        db_table = "presupuesto_cdp"
        ordering = ("tenant_id", "-fecha")
        indexes = [models.Index(fields=["tenant_id", "estado"])]


class RP(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    cdp = models.ForeignKey(CDP, on_delete=models.PROTECT, related_name="rps")
    valor = models.DecimalField(**_MONEY)
    fecha = models.DateField()
    estado = models.CharField(max_length=15, choices=EstadoRP.choices,
                               default=EstadoRP.EXPEDIDO)

    class Meta:
        db_table = "presupuesto_rp"
        ordering = ("tenant_id", "-fecha")
        indexes = [models.Index(fields=["tenant_id", "estado"])]


class OP(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    rp = models.ForeignKey(RP, on_delete=models.PROTECT, related_name="ops")
    valor = models.DecimalField(**_MONEY)
    fecha = models.DateField()
    estado = models.CharField(max_length=15, choices=EstadoOP.choices,
                               default=EstadoOP.CAUSADA)

    class Meta:
        db_table = "presupuesto_op"
        ordering = ("tenant_id", "-fecha")
        indexes = [models.Index(fields=["tenant_id", "estado"])]


class PP(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    op = models.ForeignKey(OP, on_delete=models.PROTECT, related_name="pps")
    valor = models.DecimalField(**_MONEY)
    fecha = models.DateField()
    estado = models.CharField(max_length=15, choices=EstadoPP.choices,
                               default=EstadoPP.PAGADO)

    class Meta:
        db_table = "presupuesto_pp"
        ordering = ("tenant_id", "-fecha")
        indexes = [models.Index(fields=["tenant_id", "estado"])]
