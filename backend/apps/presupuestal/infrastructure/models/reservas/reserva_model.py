"""
Modelo Django: ReservaPresupuestal y CuentaPorPagar
Sistema de Gestión Presupuestal - GESPRECON

Basado en el Artículo 89 del Decreto 111 de 1996 (Estatuto Orgánico del Presupuesto):

"Al cierre de la vigencia fiscal cada órgano constituirá las reservas presupuestales 
con los compromisos que al 31 de diciembre no se hayan cumplido, siempre y cuando 
estén legalmente contraídos y desarrollen el objeto de la apropiación. Las reservas 
presupuestales sólo podrán utilizarse para cancelar los compromisos que les dieron origen.

Igualmente, cada órgano constituirá al 31 de diciembre del año cuentas por pagar 
con las obligaciones correspondientes a los anticipos pactados en los contratos 
y a la entrega de bienes y servicios."

DEFINICIONES:
- RESERVA PRESUPUESTAL: RP expedido pero NO pagado totalmente al 31/dic. 
  El compromiso existe pero la obligación no se ha causado.
  
- CUENTA POR PAGAR: OP causada pero NO pagada al 31/dic.
  La obligación ya existe (bienes/servicios recibidos o anticipo pactado).

El Artículo 78 establece límites:
- Reservas de funcionamiento: máximo 2% del presupuesto anterior
- Reservas de inversión: máximo 15% del presupuesto de inversión anterior
"""
from django.db import models, transaction
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Sum, Q
from decimal import Decimal
from apps.comun.utils.money import m2
from typing import Optional, List, Dict, Any

from apps.autenticacion.models import Usuario
from apps.comun.models.empresa import Empresa
from apps.comun.models.vigencia_fiscal import VigenciaFiscal


class TipoReserva(models.TextChoices):
    """
    Tipos de rezago presupuestal según Art. 89 D.111/96
    """
    RESERVA_PRESUPUESTAL = 'RESERVA', 'Reserva Presupuestal'
    CUENTA_POR_PAGAR = 'CUENTA_PAGAR', 'Cuenta por Pagar'


class EstadoReserva(models.TextChoices):
    """
    Estados del ciclo de vida de una reserva
    """
    CONSTITUIDA = 'CONSTITUIDA', 'Constituida'
    EN_EJECUCION = 'EN_EJECUCION', 'En Ejecución'
    EJECUTADA = 'EJECUTADA', 'Ejecutada'
    CANCELADA = 'CANCELADA', 'Cancelada'
    FENECIDA = 'FENECIDA', 'Fenecida'


class TipoGastoReserva(models.TextChoices):
    """
    Clasificación del gasto para control de límites (Art. 78)
    """
    FUNCIONAMIENTO = 'FUNCIONAMIENTO', 'Funcionamiento'
    INVERSION = 'INVERSION', 'Inversión'
    SERVICIO_DEUDA = 'SERVICIO_DEUDA', 'Servicio de la Deuda'


class ReservaPresupuestal(models.Model):
    """
    Modelo para Reservas Presupuestales y Cuentas por Pagar
    
    Según Art. 89 D.111/96:
    - Las reservas se constituyen al 31 de diciembre de cada año
    - Solo pueden utilizarse para cancelar los compromisos que les dieron origen
    - Las cuentas por pagar corresponden a obligaciones causadas o anticipos
    
    Ciclo de vida:
    1. CONSTITUIDA: Se crea al cierre de vigencia (31/dic)
    2. EN_EJECUCION: Tiene pagos parciales en la nueva vigencia
    3. EJECUTADA: Se pagó totalmente
    4. CANCELADA: Se anuló por decisión administrativa
    5. FENECIDA: Venció el plazo legal sin ejecutarse (se libera al presupuesto)
    """
    
    # === IDENTIFICACIÓN ===
    numero_reserva = models.CharField(
        max_length=25,
        unique=True,
        verbose_name='Número de Reserva',
        help_text='Formato: RES-YYYY-NNNN o CPP-YYYY-NNNN'
    )
    
    tipo_reserva = models.CharField(
        max_length=20,
        choices=TipoReserva.choices,
        verbose_name='Tipo de Reserva',
        help_text='Reserva Presupuestal o Cuenta por Pagar según Art. 89'
    )
    
    tipo_gasto = models.CharField(
        max_length=20,
        choices=TipoGastoReserva.choices,
        verbose_name='Tipo de Gasto',
        help_text='Para control de límites según Art. 78 D.111/96'
    )
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.PROTECT,
        related_name='reservas_presupuestales',
        verbose_name='Empresa'
    )
    
    # === VIGENCIAS ===
    vigencia_origen = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.PROTECT,
        related_name='reservas_constituidas',
        verbose_name='Vigencia de Origen',
        help_text='Vigencia fiscal donde se constituyó la reserva (año que cierra)'
    )
    
    vigencia_ejecucion = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.PROTECT,
        related_name='reservas_a_ejecutar',
        verbose_name='Vigencia de Ejecución',
        help_text='Vigencia fiscal donde se ejecutará la reserva (año siguiente)'
    )
    
    # === RELACIÓN CON DOCUMENTOS ORIGEN ===
    # Para RESERVA_PRESUPUESTAL: viene de un RP con saldo pendiente
    rp_origen = models.ForeignKey(
        'presupuestal.RegistroPresupuestal',
        on_delete=models.PROTECT,
        related_name='reservas',
        null=True,
        blank=True,
        verbose_name='RP de Origen',
        help_text='Registro Presupuestal que origina la reserva (para tipo RESERVA)'
    )
    
    # Para CUENTA_POR_PAGAR: viene de una OP con saldo pendiente
    op_origen = models.ForeignKey(
        'presupuestal.ObligacionPresupuestal',
        on_delete=models.PROTECT,
        related_name='cuentas_por_pagar',
        null=True,
        blank=True,
        verbose_name='OP de Origen',
        help_text='Obligación Presupuestal que origina la cuenta por pagar'
    )
    
    # === RUBRO PRESUPUESTAL ===
    rubro = models.ForeignKey(
        'presupuestal.RubroPresupuestal',
        on_delete=models.PROTECT,
        related_name='reservas',
        verbose_name='Rubro Presupuestal'
    )
    
    # === VALORES ===
    valor_constituido = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor Constituido',
        help_text='Valor total de la reserva al momento de constitución'
    )
    
    valor_ejecutado = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Valor Ejecutado',
        help_text='Valor pagado de la reserva'
    )
    
    valor_cancelado = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Valor Cancelado',
        help_text='Valor anulado/cancelado de la reserva'
    )
    
    # === ESTADO ===
    estado = models.CharField(
        max_length=20,
        choices=EstadoReserva.choices,
        default=EstadoReserva.CONSTITUIDA,
        db_index=True,
        verbose_name='Estado'
    )
    
    # === FECHAS DE CONTROL ===
    fecha_constitucion = models.DateField(
        verbose_name='Fecha de Constitución',
        help_text='Normalmente 31 de diciembre del año de origen'
    )
    
    fecha_limite_ejecucion = models.DateField(
        verbose_name='Fecha Límite de Ejecución',
        help_text='Fecha máxima para ejecutar la reserva'
    )
    
    fecha_ejecucion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Ejecución Total',
        help_text='Fecha en que se ejecutó totalmente la reserva'
    )
    
    fecha_cancelacion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Cancelación/Fenecimiento'
    )
    
    # === JUSTIFICACIÓN Y OBSERVACIONES ===
    concepto = models.TextField(
        verbose_name='Concepto',
        help_text='Descripción del compromiso u obligación que origina la reserva'
    )
    
    justificacion_constitucion = models.TextField(
        verbose_name='Justificación de Constitución',
        help_text='Razón por la cual no se ejecutó en la vigencia de origen'
    )
    
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones'
    )
    
    # === ACTO ADMINISTRATIVO ===
    acto_constitucion = models.ForeignKey(
        'presupuestal.ActoAdministrativo',
        on_delete=models.PROTECT,
        related_name='reservas_constituidas',
        null=True,
        blank=True,
        verbose_name='Acto de Constitución',
        help_text='Resolución o acto que formaliza la constitución de reservas'
    )
    
    # === AUDITORÍA ===
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='reservas_creadas',
        verbose_name='Creado por'
    )
    ejecutado_por = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='reservas_ejecutadas',
        null=True,
        blank=True,
        verbose_name='Ejecutado por'
    )
    cancelado_por = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='reservas_canceladas',
        null=True,
        blank=True,
        verbose_name='Cancelado por'
    )
    
    class Meta:
        verbose_name = 'Reserva Presupuestal'
        verbose_name_plural = 'Reservas Presupuestales'
        db_table = 'presupuestal_reserva'
        ordering = ['-fecha_constitucion', '-numero_reserva']
        
        indexes = [
            models.Index(fields=['empresa', 'vigencia_origen'], name='reserva_empresa_vig_origen_idx'),
            models.Index(fields=['empresa', 'vigencia_ejecucion'], name='reserva_empresa_vig_ejec_idx'),
            models.Index(fields=['empresa', 'estado'], name='reserva_empresa_estado_idx'),
            models.Index(fields=['tipo_reserva', 'estado'], name='reserva_tipo_estado_idx'),
        ]
        
        constraints = [
            # Valor ejecutado no puede exceder el constituido
            models.CheckConstraint(
                check=Q(valor_ejecutado__lte=models.F('valor_constituido')),
                name='reserva_ejecutado_lte_constituido'
            ),
            # Valor cancelado no puede exceder el pendiente
            models.CheckConstraint(
                check=Q(valor_cancelado__lte=models.F('valor_constituido') - models.F('valor_ejecutado')),
                name='reserva_cancelado_lte_pendiente'
            ),
        ]
    
    def __str__(self):
        return f"{self.numero_reserva} - {self.get_tipo_reserva_display()} - ${self.valor_constituido:,.2f}"
    
    # === PROPIEDADES CALCULADAS ===
    
    @property
    def valor_pendiente(self) -> Decimal:
        """Valor pendiente de ejecutar"""
        return self.valor_constituido - self.valor_ejecutado - self.valor_cancelado
    
    @property
    def porcentaje_ejecucion(self) -> Decimal:
        """Porcentaje de ejecución de la reserva"""
        if self.valor_constituido == 0:
            return Decimal('0.00')
        return (self.valor_ejecutado / self.valor_constituido) * 100
    
    @property
    def esta_vencida(self) -> bool:
        """Indica si la reserva ha vencido su plazo de ejecución"""
        if self.estado in [EstadoReserva.EJECUTADA, EstadoReserva.CANCELADA, EstadoReserva.FENECIDA]:
            return False
        return timezone.now().date() > self.fecha_limite_ejecucion
    
    @property
    def dias_para_vencimiento(self) -> int:
        """Días restantes para el vencimiento"""
        if self.estado in [EstadoReserva.EJECUTADA, EstadoReserva.CANCELADA, EstadoReserva.FENECIDA]:
            return 0
        delta = self.fecha_limite_ejecucion - timezone.now().date()
        return delta.days
    
    # === VALIDACIONES ===
    
    def clean(self):
        """Validaciones de negocio"""
        errors = {}
        
        # Validar que la vigencia de ejecución sea posterior a la de origen
        if self.vigencia_origen and self.vigencia_ejecucion:
            if self.vigencia_ejecucion.anio <= self.vigencia_origen.anio:
                errors['vigencia_ejecucion'] = (
                    'La vigencia de ejecución debe ser posterior a la de origen'
                )
        
        # Validar documento origen según tipo
        if self.tipo_reserva == TipoReserva.RESERVA_PRESUPUESTAL and not self.rp_origen:
            errors['rp_origen'] = (
                'Las Reservas Presupuestales deben tener un RP de origen'
            )
        
        if self.tipo_reserva == TipoReserva.CUENTA_POR_PAGAR and not self.op_origen:
            errors['op_origen'] = (
                'Las Cuentas por Pagar deben tener una OP de origen'
            )
        
        # Validar que la fecha límite sea en la vigencia de ejecución
        if self.fecha_limite_ejecucion and self.vigencia_ejecucion:
            if self.fecha_limite_ejecucion.year != self.vigencia_ejecucion.anio:
                errors['fecha_limite_ejecucion'] = (
                    'La fecha límite debe estar dentro de la vigencia de ejecución'
                )
        
        if errors:
            raise ValidationError(errors)
    
    def save(self, *args, **kwargs):
        # Generar número de reserva si no existe
        if not self.numero_reserva:
            self.numero_reserva = self._generar_numero_reserva()
        
        self.full_clean()
        super().save(*args, **kwargs)
    
    def _generar_numero_reserva(self) -> str:
        """Genera el número consecutivo de reserva"""
        prefijo = 'RES' if self.tipo_reserva == TipoReserva.RESERVA_PRESUPUESTAL else 'CPP'
        anio = self.vigencia_origen.anio
        
        # Obtener el último número para esta empresa y tipo
        ultimo = ReservaPresupuestal.objects.filter(
            empresa=self.empresa,
            tipo_reserva=self.tipo_reserva,
            vigencia_origen__anio=anio
        ).aggregate(
            max_num=models.Max('numero_reserva')
        )['max_num']
        
        if ultimo:
            try:
                ultimo_num = int(ultimo.split('-')[-1])
                nuevo_num = ultimo_num + 1
            except (ValueError, IndexError):
                nuevo_num = 1
        else:
            nuevo_num = 1
        
        return f"{prefijo}-{anio}-{nuevo_num:04d}"
    
    # === MÉTODOS DE NEGOCIO ===
    
    @transaction.atomic
    def ejecutar(self, valor: Decimal, usuario: Usuario, observacion: str = None):
        """
        Registra un pago/ejecución parcial o total de la reserva
        """
        if self.estado not in [EstadoReserva.CONSTITUIDA, EstadoReserva.EN_EJECUCION]:
            raise ValidationError(
                f'No se puede ejecutar una reserva en estado {self.get_estado_display()}'
            )
        
        if valor <= 0:
            raise ValidationError('El valor a ejecutar debe ser positivo')
        
        if valor > self.valor_pendiente:
            raise ValidationError(
                f'El valor a ejecutar ({valor}) excede el pendiente ({self.valor_pendiente})'
            )
        
        self.valor_ejecutado += valor
        
        # Actualizar estado
        if self.valor_pendiente == 0:
            self.estado = EstadoReserva.EJECUTADA
            self.fecha_ejecucion = timezone.now().date()
            self.ejecutado_por = usuario
        else:
            self.estado = EstadoReserva.EN_EJECUCION
        
        if observacion:
            self.observaciones = f"{self.observaciones or ''}\n[{timezone.now()}] Ejecución: {observacion}"
        
        self.save()
        
        # Crear registro de movimiento
        MovimientoReserva.objects.create(
            reserva=self,
            tipo_movimiento='EJECUCION',
            valor=valor,
            observacion=observacion or f'Ejecución por ${valor:,.2f}',
            usuario=usuario
        )
        
        return self
    
    @transaction.atomic
    def cancelar(self, valor: Decimal, usuario: Usuario, justificacion: str):
        """
        Cancela parcial o totalmente una reserva.
        El valor cancelado se libera al presupuesto (disponible).
        """
        if self.estado in [EstadoReserva.EJECUTADA, EstadoReserva.FENECIDA]:
            raise ValidationError(
                f'No se puede cancelar una reserva en estado {self.get_estado_display()}'
            )
        
        if not justificacion:
            raise ValidationError('Debe proporcionar una justificación para la cancelación')
        
        if valor <= 0:
            raise ValidationError('El valor a cancelar debe ser positivo')
        
        if valor > self.valor_pendiente:
            raise ValidationError(
                f'El valor a cancelar ({valor}) excede el pendiente ({self.valor_pendiente})'
            )
        
        self.valor_cancelado += valor
        
        # Si se cancela todo el pendiente
        if self.valor_pendiente == 0:
            self.estado = EstadoReserva.CANCELADA
            self.fecha_cancelacion = timezone.now().date()
            self.cancelado_por = usuario
        
        self.observaciones = f"{self.observaciones or ''}\n[{timezone.now()}] Cancelación: {justificacion}"
        self.save()
        
        # Liberar el valor al rubro (incrementar disponible)
        self.rubro.disponible += valor
        self.rubro.save()
        
        # Crear registro de movimiento
        MovimientoReserva.objects.create(
            reserva=self,
            tipo_movimiento='CANCELACION',
            valor=valor,
            observacion=justificacion,
            usuario=usuario
        )
        
        return self
    
    @transaction.atomic
    def fenecer(self, usuario: Usuario, justificacion: str = None):
        """
        Fenece la reserva por vencimiento del plazo.
        Todo el saldo pendiente se libera al presupuesto.
        """
        if self.estado in [EstadoReserva.EJECUTADA, EstadoReserva.CANCELADA, EstadoReserva.FENECIDA]:
            raise ValidationError(
                f'No se puede fenecer una reserva en estado {self.get_estado_display()}'
            )
        
        valor_a_liberar = self.valor_pendiente
        
        self.valor_cancelado += valor_a_liberar
        self.estado = EstadoReserva.FENECIDA
        self.fecha_cancelacion = timezone.now().date()
        self.cancelado_por = usuario
        self.observaciones = (
            f"{self.observaciones or ''}\n"
            f"[{timezone.now()}] FENECIMIENTO por vencimiento de plazo. "
            f"Valor liberado: ${valor_a_liberar:,.2f}. "
            f"{justificacion or ''}"
        )
        self.save()
        
        # Liberar al rubro
        self.rubro.disponible += valor_a_liberar
        self.rubro.save()
        
        # Crear registro de movimiento
        MovimientoReserva.objects.create(
            reserva=self,
            tipo_movimiento='FENECIMIENTO',
            valor=valor_a_liberar,
            observacion=f'Fenecimiento por vencimiento. {justificacion or ""}',
            usuario=usuario
        )
        
        return self
    
    # === MÉTODOS DE CLASE PARA CONSTITUCIÓN MASIVA ===
    
    @classmethod
    def constituir_reservas_vigencia(
        cls,
        empresa: Empresa,
        vigencia_cierre: VigenciaFiscal,
        vigencia_nueva: VigenciaFiscal,
        usuario: Usuario,
        acto_administrativo=None,
        fecha_limite: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        Proceso automático de constitución de reservas al cierre de vigencia.
        
        Según Art. 89 D.111/96:
        - RESERVAS: RPs con saldo pendiente (compromisos no cumplidos)
        - CUENTAS POR PAGAR: OPs con saldo pendiente (obligaciones causadas)
        
        Args:
            empresa: Empresa para la cual constituir reservas
            vigencia_cierre: Vigencia que se cierra (ej: 2025)
            vigencia_nueva: Vigencia donde se ejecutarán (ej: 2026)
            usuario: Usuario que realiza el proceso
            acto_administrativo: Acto que formaliza la constitución
            fecha_limite: Fecha límite de ejecución (por defecto 31/dic vigencia nueva)
        
        Returns:
            Dict con resumen del proceso
        """
        from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal, EstadoRP
        from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal, EstadoOP
        
        if not fecha_limite:
            from datetime import date
            fecha_limite = date(vigencia_nueva.anio, 12, 31)
        
        fecha_constitucion = timezone.now().date()
        
        resultado = {
            'reservas_creadas': 0,
            'cuentas_pagar_creadas': 0,
            'valor_reservas': Decimal('0.00'),
            'valor_cuentas_pagar': Decimal('0.00'),
            'errores': [],
            'reservas': [],
            'cuentas_pagar': []
        }
        
        with transaction.atomic():
            # 1. Constituir RESERVAS PRESUPUESTALES desde RPs con saldo.
            # RP puede distribuir su valor entre múltiples rubros vía
            # detalles_rubro; se crea una reserva por rubro prorrateando
            # el saldo pendiente según el peso del detalle sobre el total.
            rps_pendientes = RegistroPresupuestal.objects.filter(
                empresa=empresa,
                vigencia_fiscal=vigencia_cierre.anio,
                estado__in=[EstadoRP.EXPEDIDO, EstadoRP.PARCIALMENTE_EJECUTADO]
            ).prefetch_related('detalles_rubro__rubro_presupuestal', 'obligaciones')

            for rp in rps_pendientes:
                try:
                    saldo_pendiente = rp.saldo_disponible
                    if saldo_pendiente <= 0:
                        continue
                    # Descontar OPs pendientes (se vuelven CxP, no reserva)
                    valor_ops_pendientes = rp.obligaciones.filter(
                        estado__in=[EstadoOP.ELABORADA, EstadoOP.CAUSADA]
                    ).aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')

                    valor_reserva_total = saldo_pendiente - valor_ops_pendientes
                    if valor_reserva_total <= 0:
                        continue

                    detalles = list(rp.detalles_rubro.all())
                    if not detalles:
                        resultado['errores'].append(
                            f"RP {rp.numero_rp} sin detalles de rubro — no se constituyó reserva"
                        )
                        continue

                    valor_contrato = rp.valor_contrato or Decimal('0.00')
                    acumulado = Decimal('0.00')
                    for idx, detalle in enumerate(detalles):
                        rubro = detalle.rubro_presupuestal
                        # Último detalle absorbe el residuo de redondeo
                        if idx == len(detalles) - 1:
                            valor_reserva_detalle = valor_reserva_total - acumulado
                        elif valor_contrato > 0:
                            valor_reserva_detalle = (
                                valor_reserva_total * detalle.valor / valor_contrato
                            ).quantize(Decimal('0.01'))
                        else:
                            valor_reserva_detalle = (
                                valor_reserva_total / len(detalles)
                            ).quantize(Decimal('0.01'))
                        if valor_reserva_detalle <= 0:
                            continue

                        reserva = cls.objects.create(
                            tipo_reserva=TipoReserva.RESERVA_PRESUPUESTAL,
                            tipo_gasto=cls._determinar_tipo_gasto(rubro),
                            empresa=empresa,
                            vigencia_origen=vigencia_cierre,
                            vigencia_ejecucion=vigencia_nueva,
                            rp_origen=rp,
                            rubro=rubro,
                            valor_constituido=valor_reserva_detalle,
                            estado=EstadoReserva.CONSTITUIDA,
                            fecha_constitucion=fecha_constitucion,
                            fecha_limite_ejecucion=fecha_limite,
                            concepto=f"Reserva de RP {rp.numero_rp} — rubro {rubro.codigo_completo}: {rp.objeto_contrato[:150] if rp.objeto_contrato else 'N/A'}",
                            justificacion_constitucion=(
                                f"Compromiso vigente al cierre de vigencia {vigencia_cierre.anio}. "
                                f"Saldo pendiente de obligar: ${valor_reserva_detalle:,.2f}"
                            ),
                            acto_constitucion=acto_administrativo,
                            created_by=usuario
                        )

                        resultado['reservas_creadas'] += 1
                        resultado['valor_reservas'] += valor_reserva_detalle
                        resultado['reservas'].append(reserva)
                        acumulado += valor_reserva_detalle

                except Exception as e:
                    resultado['errores'].append(f"Error en RP {rp.numero_rp}: {str(e)}")

            # 2. Constituir CUENTAS POR PAGAR desde OPs causadas con saldo.
            # Misma lógica multi-rubro: una CxP por cada detalle_rubro de la OP.
            ops_pendientes = ObligacionPresupuestal.objects.filter(
                empresa=empresa,
                vigencia_fiscal=vigencia_cierre.anio,
                estado=EstadoOP.CAUSADA
            ).select_related('rp').prefetch_related('detalles_rubro__rubro_presupuestal')

            for op in ops_pendientes:
                try:
                    saldo_pendiente_op = op.saldo_pendiente
                    if saldo_pendiente_op <= 0:
                        continue

                    detalles_op = list(op.detalles_rubro.all())
                    if not detalles_op:
                        resultado['errores'].append(
                            f"OP {op.numero_op} sin detalles de rubro — no se constituyó CxP"
                        )
                        continue

                    valor_total_op = op.valor_total or Decimal('0.00')
                    acumulado = Decimal('0.00')
                    for idx, detalle in enumerate(detalles_op):
                        rubro = detalle.rubro_presupuestal
                        if idx == len(detalles_op) - 1:
                            valor_cxp_detalle = saldo_pendiente_op - acumulado
                        elif valor_total_op > 0:
                            valor_cxp_detalle = (
                                saldo_pendiente_op * detalle.valor / valor_total_op
                            ).quantize(Decimal('0.01'))
                        else:
                            valor_cxp_detalle = (
                                saldo_pendiente_op / len(detalles_op)
                            ).quantize(Decimal('0.01'))
                        if valor_cxp_detalle <= 0:
                            continue

                        cpp = cls.objects.create(
                            tipo_reserva=TipoReserva.CUENTA_POR_PAGAR,
                            tipo_gasto=cls._determinar_tipo_gasto(rubro),
                            empresa=empresa,
                            vigencia_origen=vigencia_cierre,
                            vigencia_ejecucion=vigencia_nueva,
                            op_origen=op,
                            rubro=rubro,
                            valor_constituido=valor_cxp_detalle,
                            estado=EstadoReserva.CONSTITUIDA,
                            fecha_constitucion=fecha_constitucion,
                            fecha_limite_ejecucion=fecha_limite,
                            concepto=f"CxP de OP {op.numero_op} — rubro {rubro.codigo_completo}: {op.concepto[:150] if op.concepto else 'N/A'}",
                            justificacion_constitucion=(
                                f"Obligación causada pendiente de pago al cierre de vigencia {vigencia_cierre.anio}. "
                                f"Saldo pendiente: ${valor_cxp_detalle:,.2f}"
                            ),
                            acto_constitucion=acto_administrativo,
                            created_by=usuario
                        )

                        resultado['cuentas_pagar_creadas'] += 1
                        resultado['valor_cuentas_pagar'] += valor_cxp_detalle
                        resultado['cuentas_pagar'].append(cpp)
                        acumulado += valor_cxp_detalle

                except Exception as e:
                    resultado['errores'].append(f"Error en OP {op.numero_op}: {str(e)}")
            
            # 3. Actualizar flags de la vigencia cerrada
            vigencia_cierre.tiene_reservas = resultado['reservas_creadas'] > 0
            vigencia_cierre.tiene_cuentas_pagar = resultado['cuentas_pagar_creadas'] > 0
            vigencia_cierre.save()
        
        return resultado
    
    @classmethod
    def _determinar_tipo_gasto(cls, rubro) -> str:
        """Determina el tipo de gasto según el rubro"""
        # Lógica basada en el código del rubro
        # Los rubros de inversión típicamente comienzan con 2 (según clasificación colombiana)
        codigo = rubro.codigo or ''
        
        if codigo.startswith('2.3'):  # Servicio de la deuda
            return TipoGastoReserva.SERVICIO_DEUDA
        elif codigo.startswith('2.2') or codigo.startswith('23'):  # Inversión
            return TipoGastoReserva.INVERSION
        else:
            return TipoGastoReserva.FUNCIONAMIENTO
    
    @classmethod
    def calcular_limite_reservas(cls, empresa, vigencia_origen, tipo_gasto):
        """
        Calcula el límite de reservas según Art. 78 D.111/96

        Args:
            empresa: Empresa instance
            vigencia_origen: VigenciaFiscal de donde se constituyen las reservas
            tipo_gasto: 'FUNCIONAMIENTO' o 'INVERSION'

        Returns:
            dict con: apropiacion_anterior, porcentaje_limite, valor_limite,
                      reservas_actuales, disponible, excede_limite
        """
        from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal

        anio_anterior = vigencia_origen.anio - 1

        # Determinar porcentaje según tipo de gasto
        if tipo_gasto == TipoGastoReserva.FUNCIONAMIENTO:
            porcentaje = Decimal('2.00')
        elif tipo_gasto == TipoGastoReserva.INVERSION:
            porcentaje = Decimal('15.00')
        else:
            # Servicio de deuda no tiene límite legal específico
            return {'aplica_limite': False, 'tipo_gasto': tipo_gasto}

        # Filtrar rubros de gasto tipo C del año anterior según código.
        # _determinar_tipo_gasto clasifica por prefijo de código:
        #   2.3.* → SERVICIO_DEUDA, 2.2.* o 23.* → INVERSION, resto → FUNCIONAMIENTO
        rubros_qs = RubroPresupuestal.objects.filter(
            empresa=empresa,
            vigencia=anio_anterior,
            tipo_presupuesto='GASTO',
            tipo='C',
            activo=True,
        )

        if tipo_gasto == TipoGastoReserva.FUNCIONAMIENTO:
            rubros_qs = rubros_qs.exclude(
                Q(codigo_completo__startswith='2.2') |
                Q(codigo_completo__startswith='2.3') |
                Q(codigo_completo__startswith='23')
            )
        elif tipo_gasto == TipoGastoReserva.INVERSION:
            rubros_qs = rubros_qs.filter(
                Q(codigo_completo__startswith='2.2') |
                Q(codigo_completo__startswith='23')
            )

        apropiacion_anterior = rubros_qs.aggregate(
            total=Sum('presupuesto_actual')
        )['total'] or Decimal('0.00')

        valor_limite = (apropiacion_anterior * porcentaje / Decimal('100')).quantize(Decimal('0.01'))

        # Sumar reservas actuales (CONSTITUIDA y EN_EJECUCION) de este tipo
        reservas_actuales = cls.objects.filter(
            empresa=empresa,
            vigencia_origen=vigencia_origen,
            tipo_gasto=tipo_gasto,
            estado__in=[EstadoReserva.CONSTITUIDA, EstadoReserva.EN_EJECUCION],
        ).aggregate(
            total=Sum('valor_constituido')
        )['total'] or Decimal('0.00')

        disponible = max(valor_limite - reservas_actuales, Decimal('0.00'))

        return {
            'aplica_limite': True,
            'tipo_gasto': tipo_gasto,
            'anio_anterior': anio_anterior,
            'apropiacion_anterior': m2(apropiacion_anterior),
            'porcentaje_limite': m2(porcentaje),
            'valor_limite': m2(valor_limite),
            'reservas_actuales': m2(reservas_actuales),
            'disponible': m2(disponible),
            'excede_limite': reservas_actuales > valor_limite,
            'porcentaje_utilizado': m2(
                (reservas_actuales / valor_limite * 100).quantize(Decimal('0.01'))
            ) if valor_limite > 0 else 0,
        }

    @classmethod
    def validar_limites_constitucion(cls, empresa, vigencia_origen, reservas_a_constituir):
        """
        Valida que las reservas a constituir no excedan los límites del Art. 78.

        Args:
            reservas_a_constituir: list of dicts con {tipo_gasto, valor}

        Raises:
            ValidationError si se excederían los límites
        """
        # Agregar por tipo de gasto
        totales_por_tipo: Dict[str, Decimal] = {}
        for r in reservas_a_constituir:
            tipo = r.get('tipo_gasto', TipoGastoReserva.FUNCIONAMIENTO)
            totales_por_tipo[tipo] = totales_por_tipo.get(tipo, Decimal('0.00')) + Decimal(str(r['valor']))

        errores = []
        for tipo_gasto, valor_nuevo in totales_por_tipo.items():
            limites = cls.calcular_limite_reservas(empresa, vigencia_origen, tipo_gasto)
            if not limites.get('aplica_limite'):
                continue

            nuevo_total = Decimal(str(limites['reservas_actuales'])) + valor_nuevo
            valor_limite = Decimal(str(limites['valor_limite']))
            if nuevo_total > valor_limite:
                errores.append(
                    f"Las reservas de {tipo_gasto.lower()} (${float(nuevo_total):,.2f}) "
                    f"excederían el límite del Art. 78 D.111/96 "
                    f"(${limites['valor_limite']:,.2f} = "
                    f"{limites['porcentaje_limite']}% de ${limites['apropiacion_anterior']:,.2f})"
                )

        if errores:
            raise ValidationError(errores)

    @classmethod
    def validar_limites_reservas(
        cls,
        empresa: Empresa,
        vigencia_origen: VigenciaFiscal
    ) -> Dict[str, Any]:
        """
        Calcula y retorna el estado de los límites del Art. 78 D.111/96
        para todos los tipos de gasto.

        - Reservas de funcionamiento: máximo 2% del presupuesto anterior
        - Reservas de inversión: máximo 15% del presupuesto de inversión anterior
        """
        resultado_func = cls.calcular_limite_reservas(empresa, vigencia_origen, TipoGastoReserva.FUNCIONAMIENTO)
        resultado_inv = cls.calcular_limite_reservas(empresa, vigencia_origen, TipoGastoReserva.INVERSION)

        # Totales de servicio de deuda (sin límite)
        servicio_deuda = cls.objects.filter(
            empresa=empresa,
            vigencia_origen=vigencia_origen,
            tipo_gasto=TipoGastoReserva.SERVICIO_DEUDA,
            estado__in=[EstadoReserva.CONSTITUIDA, EstadoReserva.EN_EJECUCION],
        ).aggregate(total=Sum('valor_constituido'))['total'] or Decimal('0.00')

        cumple_func = not resultado_func.get('excede_limite', False)
        cumple_inv = not resultado_inv.get('excede_limite', False)

        return {
            'funcionamiento': resultado_func,
            'inversion': resultado_inv,
            'servicio_deuda': m2(servicio_deuda),
            'cumple_limites': cumple_func and cumple_inv,
        }
    
    @classmethod
    def fenecer_reservas_vencidas(
        cls,
        empresa: Empresa,
        usuario: Usuario
    ) -> Dict[str, Any]:
        """
        Proceso automático para fenecer reservas que han vencido su plazo.
        Libera los saldos pendientes al presupuesto.
        """
        hoy = timezone.now().date()
        
        reservas_vencidas = cls.objects.filter(
            empresa=empresa,
            estado__in=[EstadoReserva.CONSTITUIDA, EstadoReserva.EN_EJECUCION],
            fecha_limite_ejecucion__lt=hoy
        )
        
        resultado = {
            'fenecidas': 0,
            'valor_liberado': Decimal('0.00'),
            'errores': []
        }
        
        for reserva in reservas_vencidas:
            try:
                valor_pendiente = reserva.valor_pendiente
                reserva.fenecer(
                    usuario=usuario,
                    justificacion='Proceso automático de fenecimiento por vencimiento de plazo'
                )
                resultado['fenecidas'] += 1
                resultado['valor_liberado'] += valor_pendiente
            except Exception as e:
                resultado['errores'].append(f"Error en {reserva.numero_reserva}: {str(e)}")
        
        return resultado


class MovimientoReserva(models.Model):
    """
    Registra los movimientos (ejecuciones, cancelaciones, fenecimientos) de una reserva
    """
    
    TIPO_MOVIMIENTO_CHOICES = [
        ('EJECUCION', 'Ejecución'),
        ('CANCELACION', 'Cancelación'),
        ('FENECIMIENTO', 'Fenecimiento'),
    ]
    
    reserva = models.ForeignKey(
        ReservaPresupuestal,
        on_delete=models.CASCADE,
        related_name='movimientos'
    )
    
    tipo_movimiento = models.CharField(
        max_length=20,
        choices=TIPO_MOVIMIENTO_CHOICES
    )
    
    valor = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    
    observacion = models.TextField()
    
    # Documento relacionado (pago que ejecuta la reserva)
    pago_relacionado = models.ForeignKey(
        'presupuestal.PagoPresupuestal',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='movimientos_reserva'
    )
    
    fecha = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='movimientos_reserva'
    )
    
    class Meta:
        verbose_name = 'Movimiento de Reserva'
        verbose_name_plural = 'Movimientos de Reserva'
        db_table = 'presupuestal_movimiento_reserva'
        ordering = ['-fecha']
    
    def __str__(self):
        return f"{self.reserva.numero_reserva} - {self.get_tipo_movimiento_display()} - ${self.valor:,.2f}"
