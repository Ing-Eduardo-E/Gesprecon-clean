"""
Excedentes Financieros EICE
Los excedentes son la diferencia entre ingresos y gastos de la vigencia,
que deben ser distribuidos según decisión de la Junta Directiva.
"""
from decimal import Decimal

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class TipoDistribucion(models.TextChoices):
    RESERVA_LEGAL = 'RESERVA_LEGAL', 'Reserva Legal'
    RESERVA_ESTATUTARIA = 'RESERVA_ESTATUTARIA', 'Reserva Estatutaria'
    TRANSFERENCIA_NACION = 'TRANSFERENCIA_NACION', 'Transferencia a la Nación'
    TRANSFERENCIA_ET = 'TRANSFERENCIA_ET', 'Transferencia a Entidad Territorial'
    REINVERSION = 'REINVERSION', 'Reinversión'
    CAPITALIZACION = 'CAPITALIZACION', 'Capitalización'


class EstadoExcedente(models.TextChoices):
    CALCULADO = 'CALCULADO', 'Calculado'
    APROBADO = 'APROBADO', 'Aprobado por Junta'
    DISTRIBUIDO = 'DISTRIBUIDO', 'Distribuido'
    EJECUTADO = 'EJECUTADO', 'Ejecutado'


class ExcedenteFinancieroEICE(models.Model):
    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='excedentes_financieros',
    )
    vigencia = models.ForeignKey(
        'comun.VigenciaFiscal',
        on_delete=models.CASCADE,
        related_name='excedentes_financieros',
    )

    total_ingresos = models.DecimalField(
        max_digits=20, decimal_places=2, default=Decimal('0.00'),
    )
    total_gastos = models.DecimalField(
        max_digits=20, decimal_places=2, default=Decimal('0.00'),
    )
    excedente_bruto = models.DecimalField(
        max_digits=20, decimal_places=2, default=Decimal('0.00'),
    )

    # Después de deducciones
    provisiones = models.DecimalField(
        max_digits=20, decimal_places=2, default=Decimal('0.00'),
    )
    excedente_neto = models.DecimalField(
        max_digits=20, decimal_places=2, default=Decimal('0.00'),
    )

    estado = models.CharField(
        max_length=15,
        choices=EstadoExcedente.choices,
        default=EstadoExcedente.CALCULADO,
    )
    fecha_calculo = models.DateField()
    fecha_aprobacion = models.DateField(null=True, blank=True)
    numero_acta_junta = models.CharField(max_length=50, blank=True)
    observaciones = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_excedente_financiero_eice'
        verbose_name = 'Excedente Financiero EICE'
        verbose_name_plural = 'Excedentes Financieros EICE'
        unique_together = ['empresa', 'vigencia']
        ordering = ['-vigencia__anio']

    def __str__(self):
        return f'Excedente {self.vigencia} - {self.empresa} ({self.estado})'

    def calcular(self):
        self.excedente_bruto = self.total_ingresos - self.total_gastos
        self.excedente_neto = self.excedente_bruto - self.provisiones
        self.save()


class DistribucionExcedente(models.Model):
    excedente = models.ForeignKey(
        ExcedenteFinancieroEICE,
        on_delete=models.CASCADE,
        related_name='distribuciones',
    )
    tipo_distribucion = models.CharField(
        max_length=25,
        choices=TipoDistribucion.choices,
    )
    valor = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00')), MaxValueValidator(Decimal('100.00'))],
        help_text='Porcentaje del excedente neto',
    )
    beneficiario = models.CharField(max_length=200, blank=True)
    observaciones = models.TextField(blank=True)

    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_distribucion_excedente'
        verbose_name = 'Distribución de Excedente'
        verbose_name_plural = 'Distribuciones de Excedente'

    def __str__(self):
        return f'{self.get_tipo_distribucion_display()} - {self.valor}'
