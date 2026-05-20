"""Garantía — pólizas que respaldan el contrato."""

from __future__ import annotations

from decimal import Decimal

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel
from contratos.models import Contrato


class TipoGarantia(models.TextChoices):
    CUMPLIMIENTO = "CUMPLIMIENTO", "Cumplimiento"
    CALIDAD = "CALIDAD", "Calidad"
    SALARIOS = "SALARIOS", "Pago de salarios"
    SERIEDAD_OFERTA = "SERIEDAD_OFERTA", "Seriedad de la oferta"
    RESPONSABILIDAD_CIVIL = "RESP_CIVIL", "Responsabilidad civil"
    ANTICIPO = "ANTICIPO", "Buen manejo del anticipo"
    ESTABILIDAD_OBRA = "ESTABILIDAD_OBRA", "Estabilidad de la obra"


class EstadoGarantia(models.TextChoices):
    VIGENTE = "VIGENTE", "Vigente"
    EXPIRADA = "EXPIRADA", "Expirada"
    EJECUTADA = "EJECUTADA", "Ejecutada"
    ANULADA = "ANULADA", "Anulada"


class Garantia(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    contrato = models.ForeignKey(
        Contrato, on_delete=models.CASCADE, related_name="garantias",
    )
    tipo = models.CharField(max_length=30, choices=TipoGarantia.choices)
    aseguradora = models.CharField(max_length=200)
    numero_poliza = models.CharField(max_length=100)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    valor_asegurado = models.DecimalField(max_digits=18, decimal_places=2,
                                            default=Decimal("0.00"))
    estado = models.CharField(
        max_length=15, choices=EstadoGarantia.choices, default=EstadoGarantia.VIGENTE,
    )

    class Meta:
        db_table = "garantia"
        ordering = ("tenant_id", "contrato_id", "tipo")
