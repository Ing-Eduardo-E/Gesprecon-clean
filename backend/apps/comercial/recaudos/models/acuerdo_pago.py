"""
Modelos de Acuerdos de Pago

Implementa acuerdos de pago según normativa colombiana:
- Resolución CRA 750/2016
- Ley 142 de 1994 Art. 140

Características:
- Cuota inicial mínima 20%
- Plazo máximo: 24 meses (36 para estratos 1-2)
- Solo 1 acuerdo activo por suscriptor
- Usuario debe estar al día en consumo nuevo
- Congelación de intereses al momento del acuerdo
"""

from decimal import Decimal
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db import transaction

from apps.comun.models import Empresa
from ...models.suscriptor import Suscriptor
from ...models.factura import Factura, EstadoFactura


class EstadoAcuerdo(models.TextChoices):
    """Estados del ciclo de vida de un acuerdo de pago"""
    ACTIVO = 'ACTIVO', 'Activo'
    CUMPLIDO = 'CUMPLIDO', 'Cumplido'
    INCUMPLIDO = 'INCUMPLIDO', 'Incumplido'
    ANULADO = 'ANULADO', 'Anulado'


class AcuerdoPago(models.Model):
    """
    Acuerdo de pago para gestionar deudas vencidas.

    Permite a un suscriptor pagar su deuda en cuotas,
    cumpliendo con las normativas CRA.

    Validaciones:
    - Cuota inicial ≥ 20% del total adeudado
    - Plazo máximo según estrato
    - Solo un acuerdo activo por suscriptor
    - Suscriptor debe estar activo comercialmente
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='acuerdos_pago_comercial'
    )
    suscriptor = models.ForeignKey(
        Suscriptor,
        on_delete=models.CASCADE,
        related_name='acuerdos_pago'
    )

    # Identificación
    codigo = models.CharField(
        max_length=50,
        unique=True,
        help_text="Código único del acuerdo (ej: AP-2025-0001)"
    )

    # Facturas incluidas en el acuerdo
    facturas = models.ManyToManyField(
        Factura,
        related_name='acuerdos_pago',
        help_text="Facturas vencidas incluidas en el acuerdo"
    )

    # Fechas
    fecha_acuerdo = models.DateField(
        help_text="Fecha de firma del acuerdo"
    )
    fecha_primer_vencimiento = models.DateField(
        help_text="Vencimiento de la primera cuota"
    )

    # Montos
    total_deuda = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Total adeudado (capital + intereses congelados)"
    )
    total_capital = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Capital (sin intereses)"
    )
    total_intereses_congelados = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Intereses calculados al momento del acuerdo (congelados)"
    )
    cuota_inicial = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Cuota inicial pagada (mínimo 20%)"
    )
    saldo_financiado = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Monto a pagar en cuotas (total_deuda - cuota_inicial)"
    )
    saldo_pendiente = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Saldo pendiente del acuerdo"
    )

    # Condiciones
    numero_cuotas = models.IntegerField(
        help_text="Número de cuotas para pagar el saldo financiado"
    )
    valor_cuota = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Valor de cada cuota (puede variar por residuos)"
    )
    aplica_intereses = models.BooleanField(
        default=False,
        help_text="Si aplica intereses sobre el saldo financiado"
    )
    tasa_interes_mensual = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Tasa de interés mensual (%) si aplica"
    )

    # Estado
    estado = models.CharField(
        max_length=20,
        choices=EstadoAcuerdo.choices,
        default=EstadoAcuerdo.ACTIVO
    )

    # Snapshot de datos al momento del acuerdo
    datos_snapshot = models.JSONField(
        default=dict,
        blank=True,
        help_text="Datos completos al momento de crear el acuerdo (facturas, intereses, etc.)"
    )

    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='acuerdos_pago_creados'
    )

    # Anulación
    fecha_anulacion = models.DateField(null=True, blank=True)
    anulado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='acuerdos_pago_anulados'
    )
    motivo_anulacion = models.TextField(blank=True, null=True)

    # Cumplimiento/Incumplimiento
    fecha_cumplimiento = models.DateField(null=True, blank=True)
    fecha_incumplimiento = models.DateField(null=True, blank=True)

    class Meta:
        db_table = 'comercial_acuerdo_pago'
        verbose_name = 'Acuerdo de Pago'
        verbose_name_plural = 'Acuerdos de Pago'
        indexes = [
            models.Index(fields=['empresa', 'suscriptor', 'estado']),
            models.Index(fields=['codigo']),
            models.Index(fields=['estado', 'fecha_acuerdo']),
        ]

    def __str__(self):
        return f"{self.codigo} - {self.suscriptor.nuid} - {self.get_estado_display()}"

    def clean(self):
        """Validaciones de negocio"""
        super().clean()

        # Validar cuota inicial mínima (20%)
        if self.cuota_inicial and self.total_deuda:
            porcentaje_minimo = Decimal('20')
            porcentaje_pagado = (self.cuota_inicial / self.total_deuda) * Decimal('100')

            if porcentaje_pagado < porcentaje_minimo:
                raise ValidationError(
                    f'La cuota inicial debe ser al menos el 20% del total adeudado. '
                    f'Cuota inicial: ${self.cuota_inicial:,.2f} ({porcentaje_pagado:.1f}%), '
                    f'Mínimo requerido: ${(self.total_deuda * Decimal("0.2")):,.2f}'
                )

        # Validar plazo máximo según estrato
        if self.numero_cuotas:
            estrato = getattr(self.suscriptor.deudor, 'estrato', None)

            if estrato in [1, 2]:
                plazo_maximo = 36  # 36 meses para estratos 1-2
            else:
                plazo_maximo = 24  # 24 meses para otros

            if self.numero_cuotas > plazo_maximo:
                raise ValidationError(
                    f'El número de cuotas excede el máximo permitido. '
                    f'Cuotas solicitadas: {self.numero_cuotas}, '
                    f'Máximo permitido (estrato {estrato}): {plazo_maximo} meses'
                )

        # Validar que no haya otro acuerdo activo
        if self.pk is None and self.suscriptor:  # Solo al crear
            acuerdos_activos = AcuerdoPago.objects.filter(
                suscriptor=self.suscriptor,
                estado=EstadoAcuerdo.ACTIVO
            ).exclude(pk=self.pk).count()

            if acuerdos_activos > 0:
                raise ValidationError(
                    f'El suscriptor {self.suscriptor.nuid} ya tiene un acuerdo de pago activo. '
                    f'Solo se permite un acuerdo activo por suscriptor.'
                )

    @property
    def porcentaje_avance(self):
        """Porcentaje de cuotas pagadas"""
        cuotas_pagadas = self.cuotas.filter(pagada=True).count()
        if self.numero_cuotas > 0:
            return (cuotas_pagadas / self.numero_cuotas) * 100
        return 0

    @property
    def cuotas_vencidas(self):
        """Número de cuotas vencidas no pagadas"""
        from django.utils import timezone
        return self.cuotas.filter(
            pagada=False,
            fecha_vencimiento__lt=timezone.now().date()
        ).count()

    @property
    def esta_al_dia(self):
        """Indica si el acuerdo está al día (sin cuotas vencidas)"""
        return self.cuotas_vencidas == 0

    def anular(self, usuario, motivo):
        """
        Anula el acuerdo de pago.

        Args:
            usuario: Usuario que anula
            motivo: Justificación
        """
        if self.estado == EstadoAcuerdo.ANULADO:
            raise ValidationError('El acuerdo ya está anulado')

        if not motivo:
            raise ValidationError('El motivo de anulación es obligatorio')

        self.estado = EstadoAcuerdo.ANULADO
        self.fecha_anulacion = timezone.now().date()
        self.anulado_por = usuario
        self.motivo_anulacion = motivo
        self.save()

    def marcar_cumplido(self):
        """Marca el acuerdo como cumplido (todas las cuotas pagadas)"""
        if self.saldo_pendiente > 0:
            raise ValidationError('No se puede marcar como cumplido con saldo pendiente')

        self.estado = EstadoAcuerdo.CUMPLIDO
        self.fecha_cumplimiento = timezone.now().date()
        self.save()

    def marcar_incumplido(self):
        """Marca el acuerdo como incumplido (cuotas vencidas no pagadas)"""
        if self.estado == EstadoAcuerdo.INCUMPLIDO:
            return  # Ya está incumplido

        self.estado = EstadoAcuerdo.INCUMPLIDO
        self.fecha_incumplimiento = timezone.now().date()
        self.save()


class CuotaAcuerdoPago(models.Model):
    """
    Cuota individual de un acuerdo de pago.

    Cada acuerdo se divide en N cuotas mensuales.
    """
    acuerdo = models.ForeignKey(
        AcuerdoPago,
        on_delete=models.CASCADE,
        related_name='cuotas'
    )

    # Identificación
    numero_cuota = models.IntegerField(
        help_text="Número de la cuota (1, 2, 3...)"
    )

    # Fechas
    fecha_vencimiento = models.DateField()

    # Montos
    valor_capital = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Porción de capital en esta cuota"
    )
    valor_interes = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Porción de interés en esta cuota (si aplica)"
    )
    valor_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Total de la cuota (capital + interés)"
    )
    saldo_pendiente = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Saldo pendiente de esta cuota"
    )

    # Estado
    pagada = models.BooleanField(
        default=False,
        help_text="Si la cuota ha sido pagada completamente"
    )
    fecha_pago = models.DateField(
        null=True,
        blank=True,
        help_text="Fecha en que se pagó completamente"
    )

    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'comercial_cuota_acuerdo_pago'
        verbose_name = 'Cuota de Acuerdo de Pago'
        verbose_name_plural = 'Cuotas de Acuerdos de Pago'
        unique_together = [['acuerdo', 'numero_cuota']]
        indexes = [
            models.Index(fields=['acuerdo', 'numero_cuota']),
            models.Index(fields=['fecha_vencimiento', 'pagada']),
        ]
        ordering = ['numero_cuota']

    def __str__(self):
        return f"{self.acuerdo.codigo} - Cuota {self.numero_cuota}"

    @property
    def esta_vencida(self):
        """Indica si la cuota está vencida y no pagada"""
        return not self.pagada and timezone.now().date() > self.fecha_vencimiento

    @property
    def dias_mora(self):
        """Días de mora si está vencida"""
        if self.esta_vencida:
            return (timezone.now().date() - self.fecha_vencimiento).days
        return 0


class PagoAcuerdo(models.Model):
    """
    Registro de pago aplicado a un acuerdo de pago.

    Los pagos se aplican a las cuotas más antiguas primero (FIFO).
    """
    acuerdo = models.ForeignKey(
        AcuerdoPago,
        on_delete=models.CASCADE,
        related_name='pagos'
    )

    # Pago
    fecha_pago = models.DateField()
    valor_pago = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Monto total del pago"
    )
    metodo_pago = models.CharField(
        max_length=50,
        help_text="Efectivo, Transferencia, Cheque, etc."
    )
    referencia = models.CharField(
        max_length=100,
        blank=True,
        help_text="Número de referencia del pago"
    )

    # Distribución del pago
    distribucion = models.JSONField(
        default=dict,
        help_text="Distribución del pago entre cuotas (JSON)"
    )

    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pagos_acuerdo_registrados'
    )

    class Meta:
        db_table = 'comercial_pago_acuerdo'
        verbose_name = 'Pago de Acuerdo'
        verbose_name_plural = 'Pagos de Acuerdos'
        indexes = [
            models.Index(fields=['acuerdo', 'fecha_pago']),
        ]
        ordering = ['-fecha_pago']

    def __str__(self):
        return f"Pago {self.acuerdo.codigo} - ${self.valor_pago}"
