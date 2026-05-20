"""
Modelo de cronograma de pagos heredado en Obligación Presupuestal
"""

from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone


class EstadoCuotaOP(models.TextChoices):
    """Estados de cuota en cronograma de OP"""
    PENDIENTE = 'PENDIENTE', 'Pendiente de Pago'
    PAGADA = 'PAGADA', 'Pagada'
    VENCIDA = 'VENCIDA', 'Vencida'
    ANULADA = 'ANULADA', 'Anulada'


class CronogramaPagoOP(models.Model):
    """
    Cronograma de pagos heredado en una Obligación Presupuestal

    Este modelo representa las cuotas del cronograma que la OP heredó del RP.
    Es una copia inmutable del cronograma original al momento de crear la OP,
    lo que permite mantener trazabilidad e independencia entre RP y OP.

    Flujo:
    - Al crear una OP desde un RP con cronograma, se copian todas las cuotas
    - Cada cuota mantiene referencia a su cuota origen en el RP
    - Las modificaciones al cronograma del RP no afectan al de la OP

    Ejemplo:
        >>> from apps.presupuestal.infrastructure.models.op import ObligacionPresupuestal, CronogramaPagoOP
        >>> op = ObligacionPresupuestal.objects.get(id=1)
        >>> cuotas = CronogramaPagoOP.objects.filter(op=op)
        >>> print(f"OP {op.numero_op} tiene {cuotas.count()} cuotas")
    """

    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)

    # === RELACIONES ===
    op = models.ForeignKey(
        'presupuestal.ObligacionPresupuestal',
        on_delete=models.CASCADE,
        related_name='cronograma_pagos_op',
        verbose_name='Obligación Presupuestal',
        help_text='OP a la que pertenece esta cuota'
    )

    cuota_origen_rp = models.ForeignKey(
        'presupuestal.CronogramaPago',
        on_delete=models.PROTECT,
        related_name='cuotas_heredadas_en_ops',
        verbose_name='Cuota Origen en RP',
        help_text='Cuota del cronograma del RP que originó esta cuota en la OP'
    )

    # === INFORMACIÓN DE CUOTA (HEREDADA DEL RP) ===
    numero_cuota = models.PositiveIntegerField(
        verbose_name='Número de Cuota',
        help_text='Número secuencial de la cuota (1, 2, 3, ...)'
    )

    valor_cuota = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor de la Cuota',
        help_text='Valor monetario de esta cuota'
    )

    porcentaje_cuota = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name='Porcentaje de la Cuota',
        help_text='Porcentaje que representa esta cuota del total de la OP'
    )

    descripcion = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción',
        help_text='Descripción heredada de la cuota original del RP'
    )

    # === FECHAS ===
    fecha_pago_programada = models.DateField(
        verbose_name='Fecha de Pago Programada',
        help_text='Fecha heredada del cronograma del RP'
    )

    fecha_pago_real = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Pago Real',
        help_text='Fecha en que efectivamente se pagó la cuota'
    )

    # === ESTADO ===
    estado = models.CharField(
        max_length=20,
        choices=EstadoCuotaOP.choices,
        default=EstadoCuotaOP.PENDIENTE,
        verbose_name='Estado',
        db_index=True
    )

    # === SNAPSHOT DE CONFIGURACIÓN ===
    config_dias_laborales_snapshot = models.JSONField(
        null=True,
        blank=True,
        verbose_name='Snapshot Config Días Laborales',
        help_text='Configuración de días laborales heredada del RP. '
                  'Preserva el contexto histórico al momento de crear el cronograma.'
    )

    # === AUDITORÍA ===
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de Actualización'
    )

    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_cronograma_pago_op'
        verbose_name = 'Cronograma de Pago de OP'
        verbose_name_plural = 'Cronogramas de Pago de OP'
        ordering = ['op', 'numero_cuota']
        indexes = [
            models.Index(fields=['op', 'numero_cuota'], name='idx_cronop_op_num'),
            models.Index(fields=['cuota_origen_rp'], name='idx_cronop_origen'),
            models.Index(fields=['fecha_pago_programada'], name='idx_cronop_fecha'),
            models.Index(fields=['estado'], name='idx_cronop_estado'),
        ]
        unique_together = [['op', 'numero_cuota']]

    def __str__(self):
        return f"OP {self.op.numero_op} - Cuota {self.numero_cuota} (${self.valor_cuota})"

    @property
    def esta_vencida(self) -> bool:
        """
        Verifica si la cuota está vencida

        Returns:
            bool: True si está vencida y no pagada
        """
        if self.estado == EstadoCuotaOP.PAGADA:
            return False
        return timezone.now().date() > self.fecha_pago_programada

    @property
    def dias_hasta_pago(self) -> int:
        """
        Calcula días hasta el pago programado

        Returns:
            int: Días restantes (0 si ya venció)
        """
        hoy = timezone.now().date()
        if hoy > self.fecha_pago_programada:
            return 0
        return (self.fecha_pago_programada - hoy).days

    def marcar_pagada(self, fecha_pago=None) -> None:
        """
        Marca la cuota como pagada

        Args:
            fecha_pago: Fecha del pago (hoy si no se especifica)

        Raises:
            ValidationError: Si la cuota ya está pagada
        """
        if self.estado == EstadoCuotaOP.PAGADA:
            raise ValidationError('Esta cuota ya está pagada')

        self.estado = EstadoCuotaOP.PAGADA
        self.fecha_pago_real = fecha_pago or timezone.now().date()
        self.save()

    def marcar_vencida(self) -> None:
        """
        Marca la cuota como vencida si corresponde

        No afecta cuotas ya pagadas o anuladas.
        """
        if self.estado in [EstadoCuotaOP.PAGADA, EstadoCuotaOP.ANULADA]:
            return

        if self.esta_vencida:
            self.estado = EstadoCuotaOP.VENCIDA
            self.save()

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar valor positivo
        if self.valor_cuota <= 0:
            raise ValidationError({
                'valor_cuota': 'El valor de la cuota debe ser mayor a cero'
            })

        # Validar porcentaje
        if self.porcentaje_cuota < 0 or self.porcentaje_cuota > 100:
            raise ValidationError({
                'porcentaje_cuota': 'El porcentaje debe estar entre 0 y 100'
            })

        # Validar número de cuota
        if self.numero_cuota <= 0:
            raise ValidationError({
                'numero_cuota': 'El número de cuota debe ser mayor a cero'
            })

        # Validar que la cuota pertenezca al RP de la OP
        if self.cuota_origen_rp and self.op:
            if self.cuota_origen_rp.rp_id != self.op.rp_id:
                raise ValidationError({
                    'cuota_origen_rp': 'La cuota origen no pertenece al RP de la OP'
                })

        # Validar fecha de pago real si está pagada
        if self.estado == EstadoCuotaOP.PAGADA and not self.fecha_pago_real:
            raise ValidationError({
                'fecha_pago_real': 'Una cuota PAGADA debe tener fecha de pago real'
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
