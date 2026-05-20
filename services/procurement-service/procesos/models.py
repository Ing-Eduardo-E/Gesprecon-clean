"""ProcesoContratacion — etapa precontractual."""

from __future__ import annotations

from decimal import Decimal

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel


class ModalidadSeleccion(models.TextChoices):
    LICITACION_PUBLICA = "LICITACION_PUBLICA", "Licitación Pública"
    SELECCION_ABREVIADA = "SELECCION_ABREVIADA", "Selección Abreviada"
    CONCURSO_MERITOS = "CONCURSO_MERITOS", "Concurso de Méritos"
    CONTRATACION_DIRECTA = "CONTRATACION_DIRECTA", "Contratación Directa"
    MINIMA_CUANTIA = "MINIMA_CUANTIA", "Mínima Cuantía"
    ACUERDO_MARCO_PRECIOS = "ACUERDO_MARCO_PRECIOS", "Acuerdo Marco de Precios"
    REGIMEN_ESPECIAL = "REGIMEN_ESPECIAL", "Régimen Especial"
    ESAL = "ESAL", "ESAL Art. 355"


class EstadoProceso(models.TextChoices):
    BORRADOR = "BORRADOR", "Borrador"
    EN_ESTUDIO = "EN_ESTUDIO", "En estudio"
    PUBLICADO = "PUBLICADO", "Publicado"
    ADJUDICADO = "ADJUDICADO", "Adjudicado"
    CERRADO = "CERRADO", "Cerrado"
    ANULADO = "ANULADO", "Anulado"


class ProcesoContratacion(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    # FK remota a presupuesto-service (UUID libre).
    cdp_id = models.UUIDField(null=True, blank=True, db_index=True)
    objeto = models.TextField()
    modalidad = models.CharField(max_length=40, choices=ModalidadSeleccion.choices)
    valor_estimado = models.DecimalField(max_digits=18, decimal_places=2,
                                          default=Decimal("0.00"))
    estado = models.CharField(
        max_length=20, choices=EstadoProceso.choices, default=EstadoProceso.BORRADOR,
    )

    class Meta:
        db_table = "proceso_contratacion"
        ordering = ("tenant_id", "-created_at")
        indexes = [
            models.Index(fields=["tenant_id", "estado"]),
            models.Index(fields=["tenant_id", "modalidad"]),
        ]
