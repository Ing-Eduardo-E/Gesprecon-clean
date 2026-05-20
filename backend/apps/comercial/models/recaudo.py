from django.db import models
from .factura import Factura
from .suscriptor import Suscriptor


class MetodoPagoComercial(models.TextChoices):
    EFECTIVO = 'EFECTIVO', 'Efectivo'
    BANCO = 'BANCO', 'Banco/Consignación'
    PASARELA = 'PASARELA', 'Pasarela de Pagos (PSE)'
    TRANSFERENCIA = 'TRANSFERENCIA', 'Transferencia'
    CHEQUE = 'CHEQUE', 'Cheque'
    TARJETA = 'TARJETA', 'Tarjeta'
    OTRO = 'OTRO', 'Otro'


class TipoPagoComercial(models.TextChoices):
    """Tipo de pago realizado"""
    NORMAL = 'NORMAL', 'Pago Normal'
    ACUERDO = 'ACUERDO', 'Pago de Acuerdo'
    CUOTA_INICIAL = 'CUOTA_INICIAL', 'Cuota Inicial de Acuerdo'


class RecaudoComercial(models.Model):
    """
    Registro de pagos realizados por los suscriptores.

    FASE 3: Ampliado para soportar distribución FIFO automática.

    Un recaudo puede:
    - Aplicar a una sola factura (modo legacy)
    - Aplicar a múltiples facturas con distribución FIFO
    - Estar vinculado a un acuerdo de pago
    """
    # Relaciones
    factura = models.ForeignKey(
        Factura,
        on_delete=models.CASCADE,
        related_name='recaudos',
        null=True,  # Permitir null para pagos con distribución múltiple
        blank=True,
        help_text="Factura principal (si aplica a una sola factura)"
    )
    suscriptor = models.ForeignKey(
        Suscriptor,
        on_delete=models.CASCADE,
        related_name='recaudos',
        null=True,  # Nullable para migration, luego poblar desde factura.suscriptor
        blank=True,
        help_text="Suscriptor que realiza el pago"
    )

    # Información del pago
    fecha_pago = models.DateField()
    valor_pagado = models.DecimalField(max_digits=12, decimal_places=2)
    metodo_pago = models.CharField(max_length=20, choices=MetodoPagoComercial.choices)
    referencia = models.CharField(max_length=100, blank=True, null=True)
    comprobante = models.FileField(upload_to='recaudos/comercial/', blank=True, null=True)

    # FASE 3: Campos para distribución FIFO
    tipo_pago = models.CharField(
        max_length=20,
        choices=TipoPagoComercial.choices,
        default=TipoPagoComercial.NORMAL,
        help_text="Tipo de pago realizado"
    )
    distribucion_fifo = models.JSONField(
        default=dict,
        blank=True,
        help_text="Distribución del pago entre facturas (FIFO)"
    )
    acuerdo_pago = models.ForeignKey(
        'AcuerdoPago',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='recaudos',
        help_text="Acuerdo de pago asociado (si aplica)"
    )

    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='recaudos_registrados'
    )

    class Meta:
        db_table = 'comercial_recaudo'
        verbose_name = 'Recaudo Comercial'
        verbose_name_plural = 'Recaudos Comerciales'
        indexes = [
            models.Index(fields=['suscriptor', 'fecha_pago']),
            models.Index(fields=['factura', 'fecha_pago']),
            models.Index(fields=['acuerdo_pago']),
        ]

    def __str__(self):
        if self.factura:
            return f"Pago {self.factura.numero_factura} - ${self.valor_pagado}"
        return f"Pago {self.suscriptor.nuid} - ${self.valor_pagado} (FIFO)"

    @property
    def es_distribuido(self):
        """Indica si el pago fue distribuido entre múltiples facturas"""
        return bool(self.distribucion_fifo and len(self.distribucion_fifo.get('facturas', [])) > 1)
