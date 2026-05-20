from django.db import models, transaction
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal

from apps.autenticacion.models import Usuario
from apps.comun.models.empresa import Empresa
from apps.comun.models.vigencia_fiscal import VigenciaFiscal
from apps.presupuestal.domain.value_objects.estados_pago_no_presupuestal import (
    TipoDeduccion,
    EstadoPagoNoPresupuestal,
    EstadoDeduccion,
    MedioPagoPNP,
)


class OrdenPagoNoPresupuestal(models.Model):
    """
    Orden de Pago No Presupuestal (PPNP).

    Agrupa deducciones acumuladas de un mismo tipo y beneficiario destino
    para generar un pago único (ej: transferir todas las retenciones de
    Retefuente del mes a la DIAN).

    No consume apropiación presupuestal porque son recursos de terceros
    que la entidad retiene y debe girar.

    Estados:
    - PENDIENTE: Orden creada, pendiente de ejecución
    - PAGADO: Pago ejecutado por Tesorería
    - ANULADO: Orden anulada, deducciones revertidas a CAUSADA
    """

    # === MULTI-TENANCY ===
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='ordenes_pago_no_presupuestal',
        verbose_name='Empresa',
    )
    vigencia = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.CASCADE,
        related_name='ordenes_pago_no_presupuestal',
        verbose_name='Vigencia Fiscal',
    )

    # === IDENTIFICACIÓN ===
    numero_orden = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Número de Orden',
        help_text='Formato: PPNP-YYYY-NNNN',
    )
    fecha_orden = models.DateField(
        verbose_name='Fecha de Elaboración',
    )
    fecha_pago = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Pago',
    )

    # === BENEFICIARIO Y TIPO ===
    beneficiario = models.ForeignKey(
        'beneficiarios.Beneficiario',
        on_delete=models.PROTECT,
        related_name='ordenes_pago_np_recibidas',
        verbose_name='Beneficiario',
        help_text='Entidad que recibe el pago (DIAN, municipio, EPS, etc.)',
    )
    tipo_deduccion = models.CharField(
        max_length=30,
        choices=TipoDeduccion.choices,
        verbose_name='Tipo de Deducción',
    )

    # === VALORES ===
    valor_total = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor Total',
    )

    # === ESTADO ===
    estado = models.CharField(
        max_length=20,
        choices=EstadoPagoNoPresupuestal.choices,
        default=EstadoPagoNoPresupuestal.PENDIENTE,
        verbose_name='Estado',
    )

    # === MEDIO DE PAGO ===
    medio_pago = models.CharField(
        max_length=20,
        choices=MedioPagoPNP.choices,
        default=MedioPagoPNP.TRANSFERENCIA,
        verbose_name='Medio de Pago',
    )
    numero_comprobante = models.CharField(
        max_length=50,
        blank=True,
        default='',
        verbose_name='Número de Comprobante',
    )
    cuenta_bancaria_destino = models.CharField(
        max_length=50,
        blank=True,
        default='',
        verbose_name='Cuenta Bancaria Destino',
    )
    banco_destino = models.CharField(
        max_length=100,
        blank=True,
        default='',
        verbose_name='Banco Destino',
    )

    # === OBSERVACIONES ===
    observaciones = models.TextField(
        blank=True,
        default='',
        verbose_name='Observaciones',
    )

    # === AUDITORÍA ===
    elaborado_por = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='ppnp_elaborados',
        verbose_name='Elaborado por',
    )
    pagado_por = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='ppnp_pagados',
        verbose_name='Pagado por',
    )

    # === FECHAS ===
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'presupuestal_orden_pago_no_presupuestal'
        verbose_name = 'Orden de Pago No Presupuestal'
        verbose_name_plural = 'Órdenes de Pago No Presupuestales'
        ordering = ['-fecha_orden', '-created_at']
        indexes = [
            models.Index(fields=['empresa', 'vigencia', 'estado']),
            models.Index(fields=['empresa', 'tipo_deduccion', 'estado']),
            models.Index(fields=['beneficiario', 'estado']),
        ]

    def __str__(self):
        return (
            f"{self.numero_orden} - {self.get_tipo_deduccion_display()} - "
            f"${self.valor_total:,.2f}"
        )

    def _generar_numero(self):
        """Auto-genera número con formato PPNP-YYYY-NNNN."""
        anio = self.vigencia.anio
        ultimo = (
            OrdenPagoNoPresupuestal.objects
            .filter(empresa=self.empresa, vigencia=self.vigencia)
            .order_by('-numero_orden')
            .values_list('numero_orden', flat=True)
            .first()
        )
        if ultimo:
            try:
                secuencia = int(ultimo.split('-')[-1]) + 1
            except (ValueError, IndexError):
                secuencia = 1
        else:
            secuencia = 1
        return f"PPNP-{anio}-{secuencia:04d}"

    def save(self, *args, **kwargs):
        if not self.numero_orden:
            self.numero_orden = self._generar_numero()
        super().save(*args, **kwargs)

    @transaction.atomic
    def pagar(self, usuario, numero_comprobante=''):
        """
        Transiciona a PAGADO y marca todas las deducciones vinculadas como PAGADA.
        """
        if self.estado != EstadoPagoNoPresupuestal.PENDIENTE:
            raise ValidationError(
                'Solo se pueden pagar órdenes en estado PENDIENTE.'
            )
        self.estado = EstadoPagoNoPresupuestal.PAGADO
        self.fecha_pago = timezone.now().date()
        self.pagado_por = usuario
        self.numero_comprobante = numero_comprobante
        self.save(update_fields=[
            'estado', 'fecha_pago', 'pagado_por', 'numero_comprobante', 'updated_at',
        ])
        self.deducciones.filter(
            estado=EstadoDeduccion.ACUMULADA
        ).update(estado=EstadoDeduccion.PAGADA)

    @transaction.atomic
    def anular(self, usuario, justificacion=''):
        """
        Transiciona a ANULADO y revierte deducciones vinculadas a CAUSADA.
        """
        if self.estado not in (
            EstadoPagoNoPresupuestal.PENDIENTE,
            EstadoPagoNoPresupuestal.PAGADO,
        ):
            raise ValidationError(
                'Solo se pueden anular órdenes en estado PENDIENTE o PAGADO.'
            )
        self.estado = EstadoPagoNoPresupuestal.ANULADO
        if justificacion:
            self.observaciones = (
                f"{self.observaciones}\n[ANULACIÓN] {justificacion}".strip()
            )
        self.save(update_fields=['estado', 'observaciones', 'updated_at'])
        self.deducciones.exclude(
            estado=EstadoDeduccion.ANULADA
        ).update(
            estado=EstadoDeduccion.CAUSADA,
            pago_no_presupuestal=None,
        )
