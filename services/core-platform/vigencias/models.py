"""VigenciaFiscal — Decreto 111/1996.

Migrado desde `backend/apps/comun/models/vigencia_fiscal.py`.

Cambios B1:
- App TENANT (vive en cada schema de empresa).
- FK `empresa` → `tenants.Empresa` (cross-schema permitido por django-tenants
  cuando el modelo destino es SHARED).
- `clean()` ya no llama a `VigenciaValidator` (servicio del monolito). La validación
  de creación con reglas de negocio se reintroduce en B4 vía service explícito.
- IDs sin tocar (AutoField); UUID viene en B3.
"""

from __future__ import annotations

import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class EstadoVigencia(models.TextChoices):
    ABIERTA = "ABIERTA", "Abierta"
    CERRADA = "CERRADA", "Cerrada"
    FUTURA = "FUTURA", "Futura"


class TipoPeriodo(models.TextChoices):
    ANUAL = "ANUAL", "Anual"
    MENSUAL = "MENSUAL", "Mensual (12 periodos / año)"
    TRIMESTRAL = "TRIMESTRAL", "Trimestral (4 periodos / año) — legado"
    SEMESTRAL = "SEMESTRAL", "Semestral (2 periodos / año) — legado"


class VigenciaFiscal(models.Model):
    """Vigencia fiscal de una empresa. Una sola ABIERTA por empresa."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(
        "tenants.Empresa",
        on_delete=models.CASCADE,
        related_name="vigencias",
        verbose_name="Empresa",
    )

    anio = models.IntegerField(verbose_name="Año", help_text="Año fiscal (ej: 2026)")

    estado = models.CharField(
        max_length=10, choices=EstadoVigencia.choices,
        default=EstadoVigencia.ABIERTA, verbose_name="Estado",
    )

    tipo_periodo = models.CharField(
        max_length=10, choices=TipoPeriodo.choices,
        default=TipoPeriodo.ANUAL, verbose_name="Tipo de Periodo",
    )

    fecha_apertura = models.DateField(null=True, blank=True, verbose_name="Fecha de Apertura")
    fecha_cierre = models.DateField(null=True, blank=True, verbose_name="Fecha de Cierre")

    tiene_reservas = models.BooleanField(default=False, verbose_name="Tiene Reservas Presupuestales")
    tiene_cuentas_pagar = models.BooleanField(default=False, verbose_name="Tiene Cuentas Por Pagar")
    notas_cierre = models.TextField(blank=True, null=True, verbose_name="Notas de Cierre")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    DIA_APERTURA_VIGENCIA_FUTURA = 10

    class Meta:
        app_label = "vigencias"
        verbose_name = "Vigencia Fiscal"
        verbose_name_plural = "Vigencias Fiscales"
        db_table = "vigencias_fiscales"
        ordering = ["-anio"]
        unique_together = [("empresa", "anio")]
        indexes = [
            models.Index(fields=["empresa", "anio"], name="vigencias_empresa_anio_idx"),
            models.Index(fields=["empresa", "estado"], name="vigencias_empresa_estado_idx"),
            models.Index(fields=["estado"], name="vigencias_estado_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                check=Q(anio__gte=2025), name="vigencia_anio_minimo"
            ),
        ]

    def __str__(self) -> str:
        return f"Vigencia {self.anio} - {self.get_estado_display()}"

    @property
    def esta_abierta(self) -> bool:
        return self.estado == EstadoVigencia.ABIERTA

    @property
    def esta_cerrada(self) -> bool:
        return self.estado == EstadoVigencia.CERRADA

    @property
    def es_futura(self) -> bool:
        return self.estado == EstadoVigencia.FUTURA

    @property
    def es_editable(self) -> bool:
        return self.esta_abierta

    @property
    def tiene_rezago(self) -> bool:
        return self.tiene_reservas or self.tiene_cuentas_pagar

    def clean(self) -> None:
        super().clean()

        if self.estado == EstadoVigencia.CERRADA and not self.fecha_cierre:
            raise ValidationError(
                {"fecha_cierre": "Una vigencia CERRADA debe tener fecha de cierre"}
            )

        if self.estado == EstadoVigencia.ABIERTA and not self.fecha_apertura:
            raise ValidationError(
                {"fecha_apertura": "Una vigencia ABIERTA debe tener fecha de apertura"}
            )

        if self.estado == EstadoVigencia.ABIERTA and self.empresa_id:
            existe_otra = (
                VigenciaFiscal.objects
                .filter(empresa_id=self.empresa_id, estado=EstadoVigencia.ABIERTA)
                .exclude(pk=self.pk)
                .exists()
            )
            if existe_otra:
                raise ValidationError(
                    {"estado": "Ya existe una vigencia ABIERTA para esta empresa."}
                )
