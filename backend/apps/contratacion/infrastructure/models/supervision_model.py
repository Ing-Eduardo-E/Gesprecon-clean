"""
Modelo ORM para Supervisión de Contratos
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal

from apps.autenticacion.models import Usuario
from .contrato_model import ContratoModel


class SupervisionModel(models.Model):
    """Modelo ORM que representa un acta o informe de supervisión de contrato"""

    class Meta:
        db_table = 'contratacion_supervision'
        verbose_name = 'Acta de Supervisión'
        verbose_name_plural = 'Actas de Supervisión'
        ordering = ['-fecha_supervision']
        indexes = [
            models.Index(fields=['contrato', 'tipo_supervision']),
            models.Index(fields=['supervisor']),
            models.Index(fields=['fecha_supervision']),
        ]

    TIPO_SUPERVISION_CHOICES = [
        ('INFORME_MENSUAL', 'Informe Mensual'),
        ('ACTA_PARCIAL', 'Acta Parcial'),
        ('ACTA_FINAL', 'Acta Final'),
        ('NOVEDAD', 'Reporte de Novedad'),
    ]

    contrato = models.ForeignKey(
        ContratoModel,
        on_delete=models.CASCADE,
        related_name='supervisiones'
    )
    numero_acta = models.CharField(
        max_length=100,
        help_text="Número del acta o informe"
    )
    tipo_supervision = models.CharField(
        max_length=20,
        choices=TIPO_SUPERVISION_CHOICES,
        default='INFORME_MENSUAL'
    )
    fecha_supervision = models.DateField(help_text="Fecha de la supervisión")
    periodo_inicio = models.DateField(help_text="Inicio del período supervisado")
    periodo_fin = models.DateField(help_text="Fin del período supervisado")

    # AVANCE Y EJECUCIÓN
    porcentaje_avance = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Porcentaje de avance del contrato"
    )
    valor_ejecutado = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Valor ejecutado en el período"
    )

    # OBSERVACIONES Y HALLAZGOS
    actividades_realizadas = models.TextField(
        help_text="Descripción de actividades realizadas"
    )
    hallazgos = models.TextField(
        blank=True,
        null=True,
        help_text="Hallazgos identificados durante la supervisión"
    )
    recomendaciones = models.TextField(
        blank=True,
        null=True,
        help_text="Recomendaciones del supervisor"
    )
    conforme = models.BooleanField(
        default=True,
        help_text="Indica si la ejecución está conforme"
    )

    # SUPERVISOR
    supervisor = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='supervisiones_realizadas'
    )

    # METADATOS
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.numero_acta} - {self.contrato.numero_contrato}"
