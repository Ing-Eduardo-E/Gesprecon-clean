"""
Modelo de Comprobante de Pago PILA (Planilla Integrada de Liquidación de Aportes)

Registra los aportes de seguridad social y parafiscales por período de nómina,
vinculando contabilidad ↔ nómina ↔ presupuestal → PILA.
"""
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from apps.comun.models.empresa import Empresa
from apps.beneficiarios.models import Beneficiario


class EstadoPILA(models.TextChoices):
    BORRADOR = 'BORRADOR', 'Borrador'
    LIQUIDADO = 'LIQUIDADO', 'Liquidado'
    PAGADO = 'PAGADO', 'Pagado'
    ANULADO = 'ANULADO', 'Anulado'


class TipoAportePILA(models.TextChoices):
    SALUD = 'SALUD', 'Salud'
    PENSION = 'PENSION', 'Pensión'
    ARL = 'ARL', 'ARL'
    CAJA_COMPENSACION = 'CAJA_COMPENSACION', 'Caja Compensación'
    ICBF = 'ICBF', 'ICBF'
    SENA = 'SENA', 'SENA'
    ESAP = 'ESAP', 'ESAP'
    MEN = 'MEN', 'Ministerio de Educación'


class ComprobantePagoPILA(models.Model):
    """
    Cabecera del comprobante PILA. Uno por periodo de nómina.
    """
    empresa = models.ForeignKey(
        Empresa, on_delete=models.CASCADE,
        related_name='pagos_pila',
    )
    periodo_nomina = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.PROTECT,
        related_name='comprobantes_pila',
    )
    comprobante_contable = models.ForeignKey(
        'contabilidad.ComprobanteContable',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='pagos_pila',
        help_text="Comprobante contable generado (tipo CP/PILA)",
    )
    pago_presupuestal = models.ForeignKey(
        'presupuestal.PagoPresupuestal',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='pagos_pila',
        help_text="PP vinculado al pago PILA",
    )
    numero = models.PositiveIntegerField()
    fecha_liquidacion = models.DateField()
    fecha_pago = models.DateField(null=True, blank=True)
    periodo_cotizacion = models.CharField(
        max_length=7,
        help_text="Formato YYYY-MM"
    )
    numero_planilla = models.CharField(max_length=30, blank=True, default='')
    estado = models.CharField(
        max_length=15,
        choices=EstadoPILA.choices,
        default=EstadoPILA.BORRADOR,
    )
    total_aportes_salud = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    total_aportes_pension = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    total_aportes_arl = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    total_parafiscales = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    total_general = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))
    # Auditoría
    creado_por = models.ForeignKey(
        'autenticacion.Usuario', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='pagos_pila_creados',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_pago_pila'
        unique_together = ('empresa', 'numero')
        ordering = ['-fecha_liquidacion', '-numero']
        verbose_name = 'Comprobante Pago PILA'
        verbose_name_plural = 'Comprobantes Pago PILA'

    def __str__(self):
        return f"PILA-{self.numero} ({self.periodo_cotizacion})"


class DetalleEmpleadoPILA(models.Model):
    """Detalle PILA por empleado: suma de todas las contribuciones."""
    comprobante = models.ForeignKey(
        ComprobantePagoPILA, on_delete=models.CASCADE,
        related_name='detalles_empleado',
    )
    nomina_empleado = models.ForeignKey(
        'nomina.NominaEmpleado', on_delete=models.PROTECT,
        related_name='detalles_pila',
    )
    beneficiario = models.ForeignKey(
        Beneficiario, on_delete=models.PROTECT,
        related_name='detalles_pila',
    )
    ibc_salud = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    ibc_pension = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    ibc_arl = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    aporte_salud_empleado = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    aporte_salud_patronal = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    aporte_pension_empleado = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    aporte_pension_patronal = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    aporte_arl = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    aporte_caja = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    aporte_icbf = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    aporte_sena = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    aporte_esap = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    aporte_men = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    fondo_solidaridad = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    fondo_subsistencia = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    total_empleado = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        db_table = 'contabilidad_detalle_empleado_pila'
        verbose_name = 'Detalle Empleado PILA'
        verbose_name_plural = 'Detalles Empleado PILA'

    def __str__(self):
        return f"{self.beneficiario} - Total: {self.total_empleado}"
