"""
Disponibilidad de Caja para EICE
Registra saldo inicial (31/dic año anterior) y proyección de cierre.
Las EICE deben reportar su disponibilidad de caja como parte
de la estructura presupuestal.
"""
from decimal import Decimal

from django.db import models
from django.core.validators import MinValueValidator


class DisponibilidadCajaEICE(models.Model):
    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='disponibilidades_caja_eice',
    )
    vigencia = models.ForeignKey(
        'comun.VigenciaFiscal',
        on_delete=models.CASCADE,
        related_name='disponibilidades_caja_eice',
    )

    # Disponibilidad Inicial (saldo bancario al 31/dic del año anterior)
    saldo_bancos = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Saldo en Bancos',
    )
    saldo_caja = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Saldo en Caja',
    )
    inversiones_temporales = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Inversiones Temporales',
    )
    otros_recursos = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    total_disponibilidad_inicial = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0.00'),
        editable=False,
    )

    # Disponibilidad Final (proyección)
    disponibilidad_final_proyectada = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    disponibilidad_final_real = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Se registra al cierre de vigencia',
    )

    fecha_corte = models.DateField(
        help_text='Fecha de corte del saldo (normalmente 31/dic)',
    )
    certificado_por = models.CharField(
        max_length=200,
        blank=True,
        help_text='Nombre del tesorero que certifica',
    )
    aprobado = models.BooleanField(default=False)
    observaciones = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.PROTECT,
        related_name='disponibilidades_caja_creadas',
    )

    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_disponibilidad_caja_eice'
        verbose_name = 'Disponibilidad de Caja EICE'
        verbose_name_plural = 'Disponibilidades de Caja EICE'
        unique_together = ['empresa', 'vigencia']
        ordering = ['-vigencia__anio']

    def __str__(self):
        return f'Disponibilidad Caja {self.vigencia} - {self.empresa}'

    def save(self, *args, **kwargs):
        self.total_disponibilidad_inicial = (
            self.saldo_bancos + self.saldo_caja
            + self.inversiones_temporales + self.otros_recursos
        )
        super().save(*args, **kwargs)
