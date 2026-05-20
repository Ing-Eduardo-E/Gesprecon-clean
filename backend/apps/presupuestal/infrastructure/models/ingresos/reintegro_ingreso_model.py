"""
Modelo ReintegroIngreso - Devolución de ingresos recaudados
Decreto 111/1996 y normativa de tesorería
"""
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal


class EstadoReintegro(models.TextChoices):
    SOLICITADO = 'SOLICITADO', 'Solicitado'
    APROBADO = 'APROBADO', 'Aprobado'
    PAGADO = 'PAGADO', 'Pagado'
    RECHAZADO = 'RECHAZADO', 'Rechazado'
    ANULADO = 'ANULADO', 'Anulado'


class MotivoReintegro(models.TextChoices):
    PAGO_DUPLICADO = 'PAGO_DUPLICADO', 'Pago Duplicado'
    PAGO_EXCESIVO = 'PAGO_EXCESIVO', 'Pago en Exceso'
    ORDEN_JUDICIAL = 'ORDEN_JUDICIAL', 'Orden Judicial'
    ERROR_CLASIFICACION = 'ERROR_CLASIFICACION', 'Error de Clasificación'
    DEVOLUCION_GARANTIA = 'DEVOLUCION_GARANTIA', 'Devolución de Garantía'
    OTRO = 'OTRO', 'Otro Motivo'


class ReintegroIngreso(models.Model):
    """
    Reintegro de Ingreso - Devolución de dinero previamente recaudado.
    Documento REI-YYYY-NNNN.

    Reduce la ejecución presupuestal del rubro de ingreso y genera un pago
    al tercero beneficiario.
    """

    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='reintegros_ingresos',
        verbose_name='Empresa',
    )
    vigencia = models.ForeignKey(
        'comun.VigenciaFiscal',
        on_delete=models.CASCADE,
        related_name='reintegros_ingresos',
        verbose_name='Vigencia',
    )
    numero_reintegro = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Número de Reintegro',
        help_text='Formato: REI-YYYY-NNNN',
    )
    fecha_solicitud = models.DateField(verbose_name='Fecha de Solicitud')
    fecha_aprobacion = models.DateField(
        null=True, blank=True, verbose_name='Fecha de Aprobación'
    )
    fecha_pago = models.DateField(
        null=True, blank=True, verbose_name='Fecha de Pago'
    )
    ingreso_recaudado = models.ForeignKey(
        'presupuestal.IngresoRecaudado',
        on_delete=models.PROTECT,
        related_name='reintegros',
        verbose_name='Recaudo Original',
        help_text='Recaudo original que se devuelve',
    )
    rubro_ingreso = models.ForeignKey(
        'presupuestal.RubroPresupuestal',
        on_delete=models.PROTECT,
        related_name='reintegros',
        verbose_name='Rubro de Ingreso',
    )
    beneficiario = models.ForeignKey(
        'beneficiarios.Beneficiario',
        on_delete=models.PROTECT,
        related_name='reintegros_ingresos',
        verbose_name='Beneficiario',
        help_text='Tercero a quien se devuelve',
    )
    valor_reintegro = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor del Reintegro',
    )
    motivo = models.CharField(
        max_length=25,
        choices=MotivoReintegro.choices,
        verbose_name='Motivo',
    )
    justificacion = models.TextField(verbose_name='Justificación')
    estado = models.CharField(
        max_length=15,
        choices=EstadoReintegro.choices,
        default=EstadoReintegro.SOLICITADO,
        verbose_name='Estado',
    )
    numero_acto_aprobacion = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Número Acto Aprobación',
    )
    medio_pago = models.CharField(
        max_length=20,
        blank=True,
        choices=[
            ('TRANSFERENCIA', 'Transferencia'),
            ('CHEQUE', 'Cheque'),
            ('CONSIGNACION', 'Consignación'),
        ],
        verbose_name='Medio de Pago',
    )
    numero_comprobante_pago = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Número Comprobante de Pago',
    )
    observaciones = models.TextField(blank=True, verbose_name='Observaciones')
    solicitado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.PROTECT,
        related_name='reintegros_solicitados',
        verbose_name='Solicitado Por',
    )
    aprobado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='reintegros_aprobados',
        verbose_name='Aprobado Por',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'presupuestal_reintegro_ingreso'
        verbose_name = 'Reintegro de Ingreso'
        verbose_name_plural = 'Reintegros de Ingresos'
        ordering = ['-fecha_solicitud', '-numero_reintegro']

    def __str__(self):
        return f'{self.numero_reintegro} - {self.get_estado_display()}'

    def clean(self):
        if self.valor_reintegro and self.ingreso_recaudado_id:
            saldo_disponible = self.ingreso_recaudado.valor_recaudado - self._total_reintegros_previos()
            if self.valor_reintegro > saldo_disponible:
                raise ValidationError(
                    {'valor_reintegro': 'El valor del reintegro excede el saldo disponible del recaudo'}
                )

    def _total_reintegros_previos(self):
        return (
            ReintegroIngreso.objects.filter(
                ingreso_recaudado=self.ingreso_recaudado,
                estado__in=[
                    EstadoReintegro.SOLICITADO,
                    EstadoReintegro.APROBADO,
                    EstadoReintegro.PAGADO,
                ],
            )
            .exclude(pk=self.pk)
            .aggregate(total=models.Sum('valor_reintegro'))['total']
            or Decimal('0.00')
        )

    def aprobar(self, usuario, numero_acto):
        if self.estado != EstadoReintegro.SOLICITADO:
            raise ValidationError('Solo se pueden aprobar reintegros en estado SOLICITADO')
        self.estado = EstadoReintegro.APROBADO
        self.aprobado_por = usuario
        self.numero_acto_aprobacion = numero_acto
        self.fecha_aprobacion = timezone.now().date()
        self.save()

    def pagar(self, medio_pago, numero_comprobante):
        if self.estado != EstadoReintegro.APROBADO:
            raise ValidationError('Solo se pueden pagar reintegros aprobados')
        self.estado = EstadoReintegro.PAGADO
        self.medio_pago = medio_pago
        self.numero_comprobante_pago = numero_comprobante
        self.fecha_pago = timezone.now().date()
        # Reducir el valor recaudado del recaudo original
        self.ingreso_recaudado.valor_recaudado -= self.valor_reintegro
        self.ingreso_recaudado.save()
        self.save()

    def rechazar(self, observacion=''):
        if self.estado != EstadoReintegro.SOLICITADO:
            raise ValidationError('Solo se pueden rechazar reintegros en estado SOLICITADO')
        self.estado = EstadoReintegro.RECHAZADO
        if observacion:
            self.observaciones = f'{self.observaciones}\nRechazo: {observacion}'.strip()
        self.save()

    def anular(self, observacion=''):
        if self.estado not in [EstadoReintegro.SOLICITADO, EstadoReintegro.APROBADO]:
            raise ValidationError('Solo se pueden anular reintegros en estado SOLICITADO o APROBADO')
        self.estado = EstadoReintegro.ANULADO
        if observacion:
            self.observaciones = f'{self.observaciones}\nAnulación: {observacion}'.strip()
        self.save()

    def _generar_numero(self):
        anio = timezone.now().year
        ultimo = (
            ReintegroIngreso.objects.filter(
                empresa=self.empresa,
                numero_reintegro__startswith=f'REI-{anio}-',
            )
            .order_by('-numero_reintegro')
            .first()
        )
        if ultimo:
            try:
                ultimo_num = int(ultimo.numero_reintegro.split('-')[-1])
                nuevo_num = ultimo_num + 1
            except (ValueError, IndexError):
                nuevo_num = 1
        else:
            nuevo_num = 1
        return f'REI-{anio}-{nuevo_num:04d}'

    def save(self, *args, **kwargs):
        if not self.numero_reintegro:
            self.numero_reintegro = self._generar_numero()
        super().save(*args, **kwargs)
