from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal

from apps.autenticacion.models import Usuario
from apps.comun.models.empresa import Empresa
from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal


class EstadoPP(models.TextChoices):
    ELABORADO = 'ELABORADO', 'Elaborado'
    PAGADO = 'PAGADO', 'Pagado'
    ANULADO = 'ANULADO', 'Anulado'


class MedioPago(models.TextChoices):
    TRANSFERENCIA = 'TRANSFERENCIA', 'Transferencia Bancaria'
    CHEQUE = 'CHEQUE', 'Cheque'
    CONSIGNACION = 'CONSIGNACION', 'Consignación Bancaria'
    EFECTIVO = 'EFECTIVO', 'Efectivo'
    NOTA_CREDITO = 'NOTA_CREDITO', 'Nota Crédito'


class PagoPresupuestal(models.Model):
    """
    Representa un Pago Presupuestal (PP)
    
    Es el último paso del flujo ejecución de gastos, donde Tesorería
    efectúa el desembolso basado en una Obligación Presupuestal.
    """
    
    # === IDENTIFICACIÓN ===
    numero_pp = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Número de Pago'
    )
    vigencia_fiscal = models.PositiveIntegerField(
        verbose_name='Vigencia Fiscal'
    )
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.PROTECT,
        related_name='pagos_presupuestales',
        verbose_name='Empresa'
    )
    
    # === RELACIÓN CON OP (OBLIGATORIA) ===
    op = models.ForeignKey(
        ObligacionPresupuestal,
        on_delete=models.PROTECT,
        related_name='pagos',
        verbose_name='Obligación Presupuestal'
    )
    
    # === INFORMACIÓN BANCARIA (Opcional según medio de pago) ===
    banco = models.CharField(max_length=100, blank=True, null=True)
    tipo_cuenta = models.CharField(
        max_length=20, 
        choices=[('AHORROS', 'Ahorros'), ('CORRIENTE', 'Corriente')],
        blank=True, 
        null=True
    )
    numero_cuenta = models.CharField(max_length=50, blank=True, null=True)
    titular_cuenta = models.CharField(max_length=200, blank=True, null=True)
    numero_cheque = models.CharField(
        max_length=50, 
        blank=True, 
        null=True,
        verbose_name='Número de Cheque'
    )
    
    # === VALORES Y CONCEPTO ===
    valor_pago = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor del Pago'
    )
    concepto_pago = models.TextField(verbose_name='Concepto de Pago')
    observaciones = models.TextField(blank=True, null=True)
    
    # === TESORERÍA ===
    medio_pago = models.CharField(
        max_length=20,
        choices=MedioPago.choices,
        default=MedioPago.TRANSFERENCIA
    )
    numero_comprobante_pago = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='Comprobante de Tesorería'
    )
    
    # === ESTADO Y FECHAS ===
    estado = models.CharField(
        max_length=20,
        choices=EstadoPP.choices,
        default=EstadoPP.ELABORADO
    )
    fecha_expedicion = models.DateField(
        verbose_name='Fecha de Expedición',
        help_text='Fecha en que se efectuó el pago',
        null=True,  # Temporalmente nullable para la migración
        blank=True
    )
    fecha_elaboracion = models.DateField(auto_now_add=True)
    
    # === AUDITORÍA ===
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='pagos_creados'
    )
    aprobado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pagos_aprobados'
    )
    pagado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pagos_ejecutados'
    )

    class Meta:
        db_table = 'presupuestal_pago_presupuestal'
        verbose_name = 'Pago Presupuestal'
        verbose_name_plural = 'Pagos Presupuestales'
        ordering = ['-fecha_elaboracion', '-numero_pp']

    def __str__(self):
        return f"{self.numero_pp} - OP {self.op.numero_op} (${self.valor_pago})"

    def clean(self):
        """Validaciones de integridad"""
        if self.pk is None:
            # Validar que no se pague más de lo obligado
            total_pagado = PagoPresupuestal.objects.filter(
                op=self.op,
                estado__exclude=EstadoPP.ANULADO
            ).aggregate(total=models.Sum('valor_pago'))['total'] or Decimal('0.00')
            
            saldo_op = max(self.op.valor_total - total_pagado, Decimal('0.00'))
            
            if self.valor_pago > saldo_op:
                raise ValidationError({
                    'valor_pago': f'El valor del pago ({self.valor_pago}) excede el saldo de la OP ({saldo_op})'
                })

    def confirmar_pago(self, usuario: Usuario):
        """
        Confirma el pago (ELABORADO → PAGADO).
        
        Actualiza el estado a PAGADO y registra el usuario que confirmó el pago.
        La fecha_expedicion y numero_comprobante_pago deben ser asignados antes de llamar este método.
        
        Si la OP queda totalmente pagada y tiene una Cuenta por Pagar constituida
        al cierre de vigencia (Art. 89 D.111/96), la ejecuta automáticamente.
        """
        if self.estado == EstadoPP.ANULADO:
            raise ValidationError('No se puede confirmar un pago anulado')
        
        if self.estado == EstadoPP.PAGADO:
            raise ValidationError('Este pago ya fue confirmado')
            
        self.estado = EstadoPP.PAGADO
        self.pagado_por = usuario
        self.save()
        
        # Verificar si la OP está totalmente pagada para actualizar su estado
        total_pago = PagoPresupuestal.objects.filter(
            op=self.op, 
            estado=EstadoPP.PAGADO
        ).aggregate(total=models.Sum('valor_pago'))['total'] or Decimal('0.00')
        
        if total_pago >= self.op.valor_total:
            # Solo transicionar a PAGADA si la OP está en CAUSADA (flujo correcto
            # según Decreto 111: ELABORADA → CAUSADA → PAGADA).
            if self.op.estado != 'CAUSADA':
                raise ValidationError(
                    f'La OP {self.op.numero_op} debe estar en estado CAUSADA antes de pagarse '
                    f'(estado actual: {self.op.estado})'
                )
            self.op.estado = 'PAGADA'
            self.op.fecha_pago = self.fecha_expedicion
            self.op.save()

        # ── Ejecutar Cuenta por Pagar asociada (si existe) ──
        # Cuando un pago cruza vigencias (ej: nómina dic-2025 pagada en ene-2026),
        # al cierre de vigencia se constituyó una CuentaPorPagar vinculada a la OP.
        # Al confirmarse el pago, se ejecuta automáticamente la CuentaPorPagar.
        self._ejecutar_cuenta_por_pagar_si_existe(usuario)

    def _ejecutar_cuenta_por_pagar_si_existe(self, usuario: Usuario):
        """
        Busca y ejecuta automáticamente la CuentaPorPagar vinculada a la OP
        de este pago, si existe y está pendiente.

        Según Art. 89 D.111/96, las cuentas por pagar son obligaciones causadas
        (OP) no pagadas al 31/dic. Al confirmarse el pago en la vigencia siguiente,
        la CuentaPorPagar debe marcarse como ejecutada.
        """
        from apps.presupuestal.infrastructure.models.reservas.reserva_model import (
            ReservaPresupuestal,
            TipoReserva,
            EstadoReserva,
        )

        cpps = ReservaPresupuestal.objects.filter(
            op_origen=self.op,
            tipo_reserva=TipoReserva.CUENTA_POR_PAGAR,
            estado__in=[EstadoReserva.CONSTITUIDA, EstadoReserva.EN_EJECUCION],
        )

        for cpp in cpps:
            valor_a_ejecutar = min(self.valor_pago, cpp.valor_pendiente)
            if valor_a_ejecutar > 0:
                cpp.ejecutar(
                    valor=valor_a_ejecutar,
                    usuario=usuario,
                    observacion=(
                        f'Ejecución automática por pago PP {self.numero_pp} '
                        f'(fecha: {self.fecha_expedicion})'
                    ),
                )

    def anular(self, motivo: str):
        """
        Anula el pago presupuestal (solo desde ELABORADO).
        
        Args:
            motivo: Motivo de la anulación (requerido)
        """
        if self.estado == EstadoPP.ANULADO:
            raise ValidationError('Este pago ya está anulado')
        
        if self.estado == EstadoPP.PAGADO:
            raise ValidationError('No se puede anular un pago ya confirmado')
        
        self.estado = EstadoPP.ANULADO
        if motivo:
            self.observaciones = f"{self.observaciones or ''}\n[ANULADO] {motivo}".strip()
        self.save()
