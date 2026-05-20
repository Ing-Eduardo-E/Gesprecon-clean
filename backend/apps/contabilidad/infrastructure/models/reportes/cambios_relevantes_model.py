"""
Modelo: Cambios Relevantes CGN2025_005

Persiste las explicaciones manuales que el contador agrega sobre las
variaciones significativas entre vigencias, para el formulario CHIP
CGN2025_005_CAMBIOS_RELEVANTES_ESTADISTICAS_GFP.

La detección automática la hace ChipCambiosRelevantesService comparando
saldos del LibroMayor; este modelo solo guarda las explicaciones
cualitativas que el usuario escribe por cada cuenta significativa.
"""
from django.db import models

from apps.comun.models.empresa import Empresa
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class TipoCambio(models.TextChoices):
    SIGNIFICATIVO = 'SIGNIFICATIVO', 'Significativo'
    MENOR = 'MENOR', 'Menor'


class ImpactoCambio(models.TextChoices):
    POSITIVO = 'POSITIVO', 'Positivo'
    NEGATIVO = 'NEGATIVO', 'Negativo'
    NEUTRO = 'NEUTRO', 'Neutro'


class CambioRelevanteCGN(models.Model):
    """
    Explicación de un cambio significativo en el saldo de una cuenta
    entre dos vigencias, para reportar al CHIP (CGN2025_005).
    """

    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='cambios_relevantes_cgn',
    )
    vigencia = models.IntegerField(help_text="Año de la vigencia actual")
    cuenta = models.ForeignKey(CatalogoContable, on_delete=models.CASCADE)

    # Valores calculados automáticamente desde LibroMayor
    saldo_anterior = models.DecimalField(
        max_digits=20, decimal_places=2, default=0,
        help_text="Saldo al cierre de la vigencia anterior"
    )
    saldo_actual = models.DecimalField(
        max_digits=20, decimal_places=2, default=0,
        help_text="Saldo al cierre de la vigencia actual"
    )
    variacion_absoluta = models.DecimalField(
        max_digits=20, decimal_places=2, default=0
    )
    variacion_porcentual = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text="Variación en porcentaje"
    )

    tipo_cambio = models.CharField(
        max_length=20,
        choices=TipoCambio.choices,
        default=TipoCambio.SIGNIFICATIVO,
    )
    impacto = models.CharField(
        max_length=20,
        choices=ImpactoCambio.choices,
        default=ImpactoCambio.NEUTRO,
    )

    # Input del usuario
    explicacion = models.TextField(blank=True)
    revisado = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Cambio Relevante CGN"
        verbose_name_plural = "Cambios Relevantes CGN"
        unique_together = ('empresa', 'vigencia', 'cuenta')
        ordering = ['-vigencia', 'cuenta__codigo']
        db_table = 'contabilidad_cambio_relevante_cgn'
        indexes = [
            models.Index(fields=['empresa', 'vigencia']),
            models.Index(fields=['revisado']),
        ]

    def __str__(self) -> str:
        return f"{self.cuenta.codigo} | {self.vigencia} | {self.variacion_porcentual}%"
