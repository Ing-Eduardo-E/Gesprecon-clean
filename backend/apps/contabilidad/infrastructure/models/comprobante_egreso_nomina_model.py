"""
Modelo de Comprobante de Egreso de Nómina

Registra el detalle por empleado del pago de nómina,
vinculando contabilidad ↔ nómina ↔ presupuestal.

INMUTABILIDAD: Una vez generado (generado=True), el campo `datos_comprobante`
contiene el snapshot completo del comprobante tal como fue al momento del pago.
Los firmantes quedan registrados permanentemente en FirmanteComprobanteEgreso.
"""
from decimal import Decimal

from django.db import models
from django.core.validators import MinValueValidator

from apps.comun.models.empresa import Empresa
from apps.beneficiarios.models import Beneficiario


class EstadoEgresoNomina(models.TextChoices):
    BORRADOR = 'BORRADOR', 'Borrador'
    APROBADO = 'APROBADO', 'Aprobado'
    PAGADO = 'PAGADO', 'Pagado'
    ANULADO = 'ANULADO', 'Anulado'


class TipoComprobanteEgreso(models.TextChoices):
    INDIVIDUAL = 'INDIVIDUAL', 'Individual (Empleado)'
    PLANILLA = 'PLANILLA', 'Planilla Seg. Social'
    CONSOLIDADO = 'CONSOLIDADO', 'Consolidado'


class ComprobanteEgresoNomina(models.Model):
    """
    Cabecera del comprobante de egreso de nómina.

    Puede haber N+1 comprobantes por período:
    - N individuales (uno por empleado, rubros TP1)
    - 1 planilla PILA (rubros TP2 + deducciones SS empleados)

    Una vez `generado=True`, los datos son INMUTABLES.
    """
    empresa = models.ForeignKey(
        Empresa, on_delete=models.CASCADE,
        related_name='egresos_nomina',
    )
    periodo_nomina = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.PROTECT,
        related_name='comprobantes_egreso',
        null=True, blank=True,
        help_text='Null para comprobantes de retroactivos (no están ligados a un periodo)',
    )
    comprobante_contable = models.ForeignKey(
        'contabilidad.ComprobanteContable',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='egresos_nomina',
        help_text="Comprobante contable generado (tipo CE/NO)",
    )
    pago_presupuestal = models.ForeignKey(
        'presupuestal.PagoPresupuestal',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='egresos_nomina',
        help_text="PP vinculado al desembolso",
    )
    liquidacion_prestaciones = models.ForeignKey(
        'nomina.LiquidacionPrestaciones',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='comprobantes_egreso',
        help_text='Para comprobantes de liquidaciones individuales de prestaciones',
    )

    # ── Tipo de comprobante ──
    tipo_comprobante = models.CharField(
        max_length=15,
        choices=TipoComprobanteEgreso.choices,
        default=TipoComprobanteEgreso.CONSOLIDADO,
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='comprobantes_egreso',
        help_text='Solo para comprobantes tipo INDIVIDUAL',
    )

    numero = models.PositiveIntegerField()
    fecha = models.DateField()
    concepto = models.TextField()
    estado = models.CharField(
        max_length=15,
        choices=EstadoEgresoNomina.choices,
        default=EstadoEgresoNomina.BORRADOR,
    )
    total_devengados = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal('0.00'),
    )
    total_deducciones = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal('0.00'),
    )
    total_neto = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal('0.00'),
    )

    # ── Snapshot inmutable del comprobante ──
    datos_comprobante = models.JSONField(
        default=dict, blank=True,
        help_text=(
            'Snapshot completo del comprobante al momento de confirmación de pago. '
            'Incluye: entidad, tercero, items, descuentos, firmantes, info_pago, etc. '
            'Una vez generado, este campo NO debe modificarse.'
        ),
    )
    generado = models.BooleanField(
        default=False,
        help_text='True cuando el snapshot fue generado al confirmar pago. Datos inmutables.',
    )

    # ── Auditoría ──
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='egresos_nomina_creados',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_egreso_nomina'
        unique_together = ('empresa', 'numero')
        ordering = ['-fecha', '-numero']
        verbose_name = 'Comprobante Egreso Nómina'
        verbose_name_plural = 'Comprobantes Egreso Nómina'

    def __str__(self):
        tipo = self.get_tipo_comprobante_display() if self.tipo_comprobante else ''
        return f"CE-NOM-{self.numero} ({self.fecha}) [{tipo}]"


class FirmanteComprobanteEgreso(models.Model):
    """
    Registro permanente de los firmantes del comprobante de egreso.
    Una vez creado, este registro es inmutable — representa quién firmó
    el documento al momento de su generación.
    """
    comprobante = models.ForeignKey(
        ComprobanteEgresoNomina,
        on_delete=models.CASCADE,
        related_name='firmantes_registrados',
    )
    nombre = models.CharField(max_length=200)
    cargo = models.CharField(max_length=200)
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = 'contabilidad_firmante_egreso_nomina'
        ordering = ['orden']
        verbose_name = 'Firmante Comprobante Egreso'
        verbose_name_plural = 'Firmantes Comprobante Egreso'

    def __str__(self):
        return f"{self.nombre} — {self.cargo}"


class DetalleEgresoNomina(models.Model):
    """
    Línea de detalle por empleado dentro de un comprobante de egreso.
    """

    class TipoConcepto(models.TextChoices):
        DEVENGADO = 'DEVENGADO', 'Devengado'
        DEDUCCION = 'DEDUCCION', 'Deducción'
        APORTE_PATRONAL = 'APORTE_PATRONAL', 'Aporte Patronal'

    egreso = models.ForeignKey(
        ComprobanteEgresoNomina,
        on_delete=models.CASCADE,
        related_name='detalles',
    )
    nomina_empleado = models.ForeignKey(
        'nomina.NominaEmpleado',
        on_delete=models.PROTECT,
        related_name='detalles_egreso',
        null=True, blank=True,
        help_text='Null para detalles de retroactivos (no tienen periodo de nómina)',
    )
    beneficiario = models.ForeignKey(
        Beneficiario,
        on_delete=models.PROTECT,
        related_name='detalles_egreso_nomina',
    )
    tipo_concepto = models.CharField(
        max_length=20, choices=TipoConcepto.choices,
    )
    concepto = models.CharField(max_length=200)
    valor = models.DecimalField(
        max_digits=18, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )

    class Meta:
        db_table = 'contabilidad_detalle_egreso_nomina'
        verbose_name = 'Detalle Egreso Nómina'
        verbose_name_plural = 'Detalles Egreso Nómina'

    def __str__(self):
        return f"{self.beneficiario} - {self.concepto}: {self.valor}"
