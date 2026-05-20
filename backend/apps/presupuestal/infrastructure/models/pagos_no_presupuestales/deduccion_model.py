from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal

from apps.comun.models.empresa import Empresa
from apps.comun.models.vigencia_fiscal import VigenciaFiscal
from apps.presupuestal.domain.value_objects.estados_pago_no_presupuestal import (
    TipoDeduccion,
    EstadoDeduccion,
)


class DeduccionPresupuestal(models.Model):
    """
    Registra cada retención/deducción originada en un Pago Presupuestal (PP).

    Cuando Tesorería paga a un beneficiario, se le retienen conceptos como
    Retefuente, ReteIVA, ReteICA, estampillas, etc. Estos valores quedan
    registrados aquí y posteriormente se agrupan para generar Pagos No
    Presupuestales (transferencias a DIAN, municipio, etc.).

    Estados:
    - CAUSADA: Deducción registrada al confirmar un PP
    - ACUMULADA: Agrupada en una Orden de Pago No Presupuestal (pendiente)
    - PAGADA: La orden de pago fue ejecutada
    - ANULADA: Deducción anulada (por anulación del PP origen)
    """

    # === MULTI-TENANCY ===
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='deducciones_presupuestales',
        verbose_name='Empresa',
    )
    vigencia = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.CASCADE,
        related_name='deducciones_presupuestales',
        verbose_name='Vigencia Fiscal',
    )

    # === ORIGEN ===
    pago_origen = models.ForeignKey(
        'presupuestal.PagoPresupuestal',
        on_delete=models.PROTECT,
        related_name='deducciones',
        verbose_name='Pago Presupuestal Origen',
    )
    obligacion_origen = models.ForeignKey(
        'presupuestal.ObligacionPresupuestal',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='deducciones',
        verbose_name='Obligación Presupuestal Origen',
    )

    # === DEDUCCIÓN ===
    tipo_deduccion = models.CharField(
        max_length=30,
        choices=TipoDeduccion.choices,
        verbose_name='Tipo de Deducción',
    )
    concepto = models.CharField(
        max_length=200,
        verbose_name='Concepto',
        help_text='Descripción del concepto de la deducción',
    )
    base_gravable = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Base Gravable',
    )
    porcentaje = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        default=Decimal('0.0000'),
        validators=[MinValueValidator(Decimal('0.0000'))],
        verbose_name='Porcentaje',
    )
    valor = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor de la Deducción',
    )

    # === DESTINO ===
    beneficiario_destino = models.ForeignKey(
        'beneficiarios.Beneficiario',
        on_delete=models.PROTECT,
        related_name='deducciones_recibidas',
        verbose_name='Beneficiario Destino',
        help_text='Entidad que recibirá el pago (DIAN, municipio, EPS, AFP, etc.)',
    )

    # === ESTADO ===
    estado = models.CharField(
        max_length=20,
        choices=EstadoDeduccion.choices,
        default=EstadoDeduccion.CAUSADA,
        verbose_name='Estado',
    )

    # === RELACIÓN CON PAGO NO PRESUPUESTAL ===
    pago_no_presupuestal = models.ForeignKey(
        'presupuestal.OrdenPagoNoPresupuestal',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deducciones',
        verbose_name='Orden de Pago No Presupuestal',
    )

    # === FECHAS ===
    fecha_causacion = models.DateField(
        verbose_name='Fecha de Causación',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'presupuestal_deduccion_presupuestal'
        verbose_name = 'Deducción Presupuestal'
        verbose_name_plural = 'Deducciones Presupuestales'
        ordering = ['-fecha_causacion', '-created_at']
        indexes = [
            models.Index(fields=['empresa', 'vigencia', 'tipo_deduccion']),
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['beneficiario_destino', 'estado']),
        ]

    def __str__(self):
        return (
            f"{self.get_tipo_deduccion_display()} - "
            f"${self.valor:,.2f} - {self.get_estado_display()}"
        )
