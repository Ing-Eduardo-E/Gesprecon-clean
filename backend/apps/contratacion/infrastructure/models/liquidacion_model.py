"""
Modelo ORM para Liquidación de Contratos
"""
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal

from apps.autenticacion.models import Usuario
from .contrato_model import ContratoModel


class LiquidacionModel(models.Model):
    """Modelo ORM que representa la liquidación de un contrato"""

    class Meta:
        db_table = 'contratacion_liquidacion'
        verbose_name = 'Liquidación de Contrato'
        verbose_name_plural = 'Liquidaciones de Contratos'
        ordering = ['-fecha_liquidacion']
        indexes = [
            models.Index(fields=['contrato']),
            models.Index(fields=['fecha_liquidacion']),
            models.Index(fields=['tipo_liquidacion']),
        ]

    TIPO_LIQUIDACION_CHOICES = [
        ('BILATERAL', 'Liquidación Bilateral'),
        ('UNILATERAL', 'Liquidación Unilateral'),
    ]

    contrato = models.OneToOneField(
        ContratoModel,
        on_delete=models.PROTECT,
        related_name='liquidacion',
        help_text="Contrato a liquidar"
    )
    numero_liquidacion = models.CharField(
        max_length=100,
        unique=True,
        help_text="Número del acta de liquidación"
    )
    tipo_liquidacion = models.CharField(
        max_length=20,
        choices=TIPO_LIQUIDACION_CHOICES,
        default='BILATERAL'
    )
    fecha_liquidacion = models.DateField(help_text="Fecha de la liquidación")

    # VALORES FINALES
    valor_final_contrato = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Valor final del contrato incluyendo modificaciones"
    )
    valor_ejecutado = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Valor total ejecutado"
    )
    valor_pagado = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Valor total pagado"
    )
    saldo = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Saldo a favor o en contra"
    )

    # ANÁLISIS Y CUMPLIMIENTO
    cumplimiento_objeto = models.TextField(
        help_text="Análisis del cumplimiento del objeto contractual"
    )
    cumplimiento_obligaciones = models.TextField(
        help_text="Análisis del cumplimiento de obligaciones"
    )
    incumplimientos = models.TextField(
        blank=True,
        null=True,
        help_text="Descripción de incumplimientos si los hubo"
    )

    # ACUERDOS Y DOCUMENTOS
    acuerdos_finales = models.TextField(
        blank=True,
        null=True,
        help_text="Acuerdos alcanzados en la liquidación"
    )
    paz_y_salvo = models.BooleanField(
        default=False,
        help_text="Indica si se otorgó paz y salvo"
    )
    observaciones = models.TextField(blank=True, null=True)

    # RESPONSABLES
    liquidado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        related_name='liquidaciones_realizadas'
    )

    # METADATOS
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.numero_liquidacion} - {self.contrato.numero_contrato}"
