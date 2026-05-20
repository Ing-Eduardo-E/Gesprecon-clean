from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal

from apps.autenticacion.models import Usuario
from apps.comun.models.empresa import Empresa
from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal


class EstadoOP(models.TextChoices):
    ELABORADA = 'ELABORADA', 'Elaborada'
    CAUSADA = 'CAUSADA', 'Causada'
    PAGADA = 'PAGADA', 'Pagada'
    ANULADA = 'ANULADA', 'Anulada'


class ObligacionPresupuestal(models.Model):
    """
    Representa una Obligación Presupuestal (OP)
    
    Es el acto administrativo mediante el cual se perfecciona el compromiso,
    cumpliendo con la entrega de los bienes o servicios contratados.
    
    Flujo: RP -> Obligación -> Pago
    """
    
    # === IDENTIFICACIÓN ===
    numero_op = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Número de OP'
    )
    vigencia_fiscal = models.PositiveIntegerField(
        verbose_name='Vigencia Fiscal'
    )
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.PROTECT,
        related_name='obligaciones_presupuestales',
        verbose_name='Empresa'
    )
    
    # === RELACIÓN CON RP (OBLIGATORIA) ===
    rp = models.ForeignKey(
        RegistroPresupuestal,
        on_delete=models.PROTECT,
        related_name='obligaciones',
        verbose_name='Registro Presupuestal'
    )
    
    # === RELACIÓN CON CUOTA DEL CRONOGRAMA (OPCIONAL) ===
    cuota_cronograma = models.ForeignKey(
        'presupuestal.CronogramaPago',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='obligacion_generada',
        verbose_name='Cuota del Cronograma',
        help_text='Cuota del cronograma que origina esta obligación (si aplica)'
    )
    
    # === DOCUMENTO SOPORTE (OPCIONAL - Se verifica en Contratación) ===
    documento_tipo = models.CharField(
        max_length=50,
        choices=[
            ('FACTURA', 'Factura'),
            ('CUENTA_COBRO', 'Cuenta de Cobro'),
            ('ACTA_RECEPCION', 'Acta de Recepción'),
            ('NOMINA', 'Nómina'),
            ('OTRO', 'Otro')
        ],
        null=True,
        blank=True,
        verbose_name='Tipo de Documento',
        help_text='Opcional - El documento se verifica en el módulo de Contratación'
    )
    documento_numero = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='Número de Documento'
    )
    documento_fecha = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Documento'
    )
    documento_archivo = models.FileField(
        upload_to='presupuestal/ops/documentos/',
        null=True,
        blank=True,
        verbose_name='Archivo de Soporte'
    )
    
    # === DESCRIPCIÓN Y VALOR ===
    objeto_obligacion = models.TextField(
        verbose_name='Objeto de la Obligación'
    )
    valor_total = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor Total de la Obligación'
    )
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones'
    )
    
    # === ESTADO Y FECHAS DE CONTROL ===
    estado = models.CharField(
        max_length=20,
        choices=EstadoOP.choices,
        default=EstadoOP.ELABORADA,
        verbose_name='Estado'
    )
    fecha_expedicion = models.DateField(
        verbose_name='Fecha de Expedición',
        help_text='Fecha oficial de expedición del documento OP',
        null=True,
        blank=True
    )
    fecha_elaboracion = models.DateField(
        auto_now_add=True,
        verbose_name='Fecha de Elaboración'
    )
    fecha_causacion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Causación'
    )
    fecha_pago = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Pago'
    )
    fecha_anulacion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Anulación'
    )
    motivo_anulacion = models.TextField(
        null=True,
        blank=True,
        verbose_name='Motivo de Anulación'
    )

    # === CRONOGRAMA HEREDADO ===
    tiene_cronograma_heredado = models.BooleanField(
        default=False,
        verbose_name='Tiene Cronograma Heredado',
        help_text='Indica si esta OP heredó el cronograma del RP',
        db_index=True
    )

    # === AUDITORÍA ===
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='ops_creadas'
    )
    causado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ops_causadas'
    )
    anulado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ops_anuladas'
    )

    class Meta:
        db_table = 'presupuestal_obligacion_presupuestal'
        verbose_name = 'Obligación Presupuestal'
        verbose_name_plural = 'Obligaciones Presupuestales'
        ordering = ['-fecha_elaboracion', '-numero_op']

    def __str__(self):
        return f"{self.numero_op} - {self.rp.numero_rp} (${self.valor_total})"

    @property
    def saldo_pendiente_rp(self) -> Decimal:
        """Calcula cuánto falta por obligar en el RP relacionado"""
        # Obtenemos todas las OPs no anuladas de este RP
        total_obligado = ObligacionPresupuestal.objects.filter(
            rp=self.rp,
            estado__exclude=EstadoOP.ANULADA
        ).aggregate(
            total=models.Sum('valor_total')
        )['total'] or Decimal('0.00')

        # El saldo pendiente del RP es su valor contractual menos lo ya obligado
        return max(self.rp.valor_contrato - total_obligado, Decimal('0.00'))

    @property
    def saldo_pendiente(self) -> Decimal:
        """Valor de la OP que aún no ha sido pagado (suma de PPs en estado PAGADO)."""
        from apps.presupuestal.infrastructure.models.pagos.pago_model import EstadoPP
        total_pagado = self.pagos.filter(
            estado=EstadoPP.PAGADO
        ).aggregate(total=models.Sum('valor_pago'))['total'] or Decimal('0.00')
        return max(self.valor_total - total_pagado, Decimal('0.00'))

    def clean(self):
        """Validaciones de negocio"""
        # Validar coherencia con cuota del cronograma
        if self.cuota_cronograma:
            # Validar que el valor no exceda la cuota
            if self.valor_total > self.cuota_cronograma.valor_cuota:
                raise ValidationError({
                    'valor_total': f'El valor de la OP ({self.valor_total}) excede el valor de la cuota del cronograma ({self.cuota_cronograma.valor_cuota})'
                })
            
            # Validar que la cuota pertenezca al RP seleccionado
            if self.cuota_cronograma.rp_id != self.rp_id:
                raise ValidationError({
                    'cuota_cronograma': 'La cuota del cronograma no pertenece al RP seleccionado'
                })
            
            # Validar que la cuota no tenga ya otra OP asociada (excepto esta misma)
            if self.cuota_cronograma.obligacion and self.cuota_cronograma.obligacion.pk != self.pk:
                raise ValidationError({
                    'cuota_cronograma': f'La cuota {self.cuota_cronograma.numero_cuota} ya tiene una OP asociada: {self.cuota_cronograma.obligacion.numero_op}'
                })
        
        if self.pk is None: # Solo al crear
            if self.valor_total > self.saldo_pendiente_rp:
                raise ValidationError({
                    'valor_total': f'El valor de la obligación ({self.valor_total}) excede el saldo pendiente del RP ({self.saldo_pendiente_rp})'
                })

    def causar(self, usuario: Usuario):
        """
        Transición ELABORADA -> CAUSADA

        NOTA: La obligación NO afecta el rubro presupuestal.
        El rubro ya fue afectado DEFINITIVAMENTE al crear el RP.
        La obligación solo reconoce la deuda y valida el saldo disponible del RP.
        (Según Decreto 111 de 1996 - Estatuto Orgánico del Presupuesto)
        """
        if self.estado != EstadoOP.ELABORADA:
            raise ValidationError('Solo se pueden causar obligaciones en estado ELABORADA')

        # Al crearse en ELABORADA, esta OP ya queda incluida en valor_obligado del RP.
        # La validación de saldo debe excluir esta misma OP para no comparar contra cero.
        from django.db.models import Sum
        otros_obligados = self.rp.obligaciones.exclude(
            pk=self.pk
        ).exclude(estado='ANULADA').aggregate(
            total=Sum('valor_total')
        )['total'] or Decimal('0.00')
        saldo_efectivo = max(self.rp.valor_contrato - otros_obligados, Decimal('0.00'))

        if self.valor_total > saldo_efectivo:
            raise ValidationError(
                f'El valor de la OP ({self.valor_total}) excede el saldo disponible del RP ({saldo_efectivo})'
            )

        # Validar cupo PAC para el mes de causación
        from apps.presupuestal.infrastructure.models.pagos.pac_model import ProgramaAnualCaja
        fecha_causacion = timezone.now().date()
        pac = ProgramaAnualCaja.objects.filter(
            empresa=self.empresa,
            vigencia_fiscal=self.vigencia_fiscal,
            mes=fecha_causacion.month,
            activo=True,
        ).first()
        if pac:
            pac.validar_cupo(self.valor_total)
        
        self.estado = EstadoOP.CAUSADA
        self.fecha_causacion = fecha_causacion
        self.causado_por = usuario
        self.save()

    def anular(self, usuario: Usuario, motivo: str):
        """
        Transición a ANULADA
        
        NOTA: Al anular, NO se revierte afectación en rubros porque
        la obligación nunca afectó el rubro (eso lo hizo el RP).
        """
        if self.estado == EstadoOP.PAGADA:
            raise ValidationError('No se puede anular una obligación ya pagada')

        if len(motivo) < 10:
            raise ValidationError('El motivo de anulación debe tener al menos 10 caracteres')

        self.estado = EstadoOP.ANULADA
        self.fecha_anulacion = timezone.now().date()
        self.motivo_anulacion = motivo
        self.anulado_por = usuario
        self.save()

    def crear_detalles_rubro(self, usuario=None, num_cuotas: int = 1):
        """
        Crea OPDetalleRubro heredando valores del RPDetalleRubro.
        
        Si num_cuotas > 1, divide cada rubro entre el número de cuotas.
        Los valores son enteros (sin decimales).
        
        Args:
            usuario: Usuario que crea los detalles
            num_cuotas: Número de cuotas del cronograma (1 si no hay cronograma)
        """
        from .op_detalle_rubro_model import OPDetalleRubro
        from decimal import Decimal
        
        detalles_creados = []
        
        for detalle_rp in self.rp.detalles_rubro.all():
            # Calcular valor de esta cuota (entero)
            valor_total_rubro = int(detalle_rp.valor)
            valor_cuota = valor_total_rubro // num_cuotas
            
            detalle_op = OPDetalleRubro.objects.create(
                op=self,
                rubro_presupuestal=detalle_rp.rubro_presupuestal,
                rp_detalle_rubro=detalle_rp,
                valor=Decimal(valor_cuota),
                created_by=usuario
            )
            detalles_creados.append(detalle_op)
        
        return detalles_creados

    def tiene_detalles_rubro(self) -> bool:
        """Verifica si la OP tiene detalles de rubro"""
        return self.detalles_rubro.exists()

    @property
    def total_por_rubros(self) -> 'Decimal':
        """Suma de todos los detalles de rubro"""
        from django.db.models import Sum
        total = self.detalles_rubro.aggregate(total=Sum('valor'))['total']
        return total or Decimal('0')


    @property
    def total_cuotas_cronograma(self) -> int:
        """
        Retorna el número de cuotas en el cronograma heredado

        Returns:
            int: Número de cuotas, 0 si no hay cronograma heredado
        """
        if hasattr(self, 'cronograma_pagos_op'):
            return self.cronograma_pagos_op.count()
        return 0

    @property
    def cuotas_pendientes_pago(self) -> int:
        """
        Retorna el número de cuotas pendientes de pago

        Returns:
            int: Número de cuotas en estado PENDIENTE
        """
        if hasattr(self, 'cronograma_pagos_op'):
            from apps.presupuestal.infrastructure.models.op.cronograma_op_model import EstadoCuotaOP
            return self.cronograma_pagos_op.filter(estado=EstadoCuotaOP.PENDIENTE).count()
        return 0

    @property
    def cuotas_pagadas(self) -> int:
        """
        Retorna el número de cuotas pagadas

        Returns:
            int: Número de cuotas en estado PAGADA
        """
        if hasattr(self, 'cronograma_pagos_op'):
            from apps.presupuestal.infrastructure.models.op.cronograma_op_model import EstadoCuotaOP
            return self.cronograma_pagos_op.filter(estado=EstadoCuotaOP.PAGADA).count()
        return 0

    @property
    def cuotas_vencidas(self) -> int:
        """
        Retorna el número de cuotas vencidas

        Returns:
            int: Número de cuotas en estado VENCIDA
        """
        if hasattr(self, 'cronograma_pagos_op'):
            from apps.presupuestal.infrastructure.models.op.cronograma_op_model import EstadoCuotaOP
            return self.cronograma_pagos_op.filter(estado=EstadoCuotaOP.VENCIDA).count()
        return 0
