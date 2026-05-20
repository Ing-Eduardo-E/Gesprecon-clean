"""
Modelo de infraestructura para Detalles de Modificación Presupuestal
Basado en Django ORM - Capa de persistencia
Decreto 111/1996 y Decreto 115/1996 - Modificaciones Presupuestales
"""
from decimal import Decimal
from django.db import models
from django.core.exceptions import ValidationError

from apps.comun.models.empresa import Empresa
from ...domain.value_objects.estados_modificacion import (
    TipoMovimiento,
    PresupuestoAfectado
)
from .solicitud_modificacion_model import SolicitudModificacionPresupuestal
from .rubro import RubroPresupuestal


class DetalleModificacionPresupuestal(models.Model):
    """
    Modelo de persistencia para Detalles de Modificación Presupuestal
    
    Características:
    - Registra los movimientos específicos por rubro presupuestal
    - Mantiene trazabilidad de saldos antes y después
    - Soporta todos los tipos de modificación
    """
    
    # === PRIMARY KEY ===
    id = models.AutoField(
        primary_key=True,
        verbose_name="ID"
    )
    
    # === RELACIONES MULTI-TENANT ===
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='detalles_modificaciones_presupuestales',
        verbose_name="Empresa",
        help_text="Empresa a la que pertenece este detalle",
        db_index=True
    )
    
    # === RELACIÓN CON SOLICITUD ===
    solicitud = models.ForeignKey(
        SolicitudModificacionPresupuestal,
        on_delete=models.CASCADE,
        related_name='detalles',
        verbose_name="Solicitud de Modificación",
        help_text="Solicitud a la que pertenece este detalle",
        db_index=True
    )
    
    # === RUBRO PRESUPUESTAL AFECTADO ===
    rubro = models.ForeignKey(
        RubroPresupuestal,
        on_delete=models.PROTECT,
        related_name='detalles_modificacion',
        verbose_name="Rubro Presupuestal",
        help_text="Rubro presupuestal afectado por la modificación",
        db_index=True
    )
    
    # === TIPO DE MOVIMIENTO ===
    tipo_movimiento = models.CharField(
        max_length=20,
        choices=TipoMovimiento.choices,
        verbose_name="Tipo Movimiento",
        db_index=True
    )
    
    # === PRESUPUESTO AFECTADO ===
    presupuesto_afectado = models.CharField(
        max_length=10,
        choices=PresupuestoAfectado.choices,
        verbose_name="Presupuesto Afectado",
        db_index=True
    )
    
    # === VALORES ===
    monto = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name="Monto Modificación",
        help_text="Valor de la modificación"
    )
    
    saldo_anterior = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name="Saldo Anterior",
        help_text="Saldo del rubro antes de la modificación"
    )
    
    saldo_posterior = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name="Saldo Posterior",
        help_text="Saldo del rubro después de la modificación"
    )
    
    # === JUSTIFICACIÓN ===
    justificacion = models.TextField(
        verbose_name="Justificación",
        help_text="Justificación específica de este detalle"
    )
    
    # === AUDITORÍA ===
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha Creación"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Fecha Última Modificación"
    )
    
    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_modificacion_detalle'
        verbose_name = 'Detalle de Modificación Presupuestal'
        verbose_name_plural = 'Detalles de Modificaciones Presupuestales'
        ordering = ['solicitud', 'presupuesto_afectado', 'rubro']
        indexes = [
            models.Index(fields=['empresa', 'solicitud']),
            models.Index(fields=['solicitud', 'presupuesto_afectado']),
            models.Index(fields=['rubro', 'tipo_movimiento']),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(monto__gt=0),
                name='check_detalle_modificacion_monto_positivo'
            ),
            models.CheckConstraint(
                check=models.Q(saldo_posterior__gte=0),
                name='check_detalle_modificacion_saldo_posterior_no_negativo'
            ),
        ]
    
    def __str__(self):
        return (
            f"Detalle {self.rubro.codigo_completo} - "
            f"{self.tipo_movimiento} de {self.presupuesto_afectado} - "
            f""
        )
    
    def clean(self):
        """Validaciones adicionales a nivel de modelo"""
        super().clean()
        
        # Validar coherencia de saldos
        if self.tipo_movimiento in [TipoMovimiento.AUMENTO, TipoMovimiento.CREDITO]:
            if self.saldo_posterior != self.saldo_anterior + self.monto:
                raise ValidationError({
                    'saldo_posterior': f'Saldo posterior incorrecto para {self.tipo_movimiento}. '
                                     f'Esperado: {self.saldo_anterior + self.monto}, '
                                     f'Actual: {self.saldo_posterior}'
                })
        else:  # DISMINUCIÓN o CONTRACRÉDITO
            if self.saldo_posterior != self.saldo_anterior - self.monto:
                raise ValidationError({
                    'saldo_posterior': f'Saldo posterior incorrecto para {self.tipo_movimiento}. '
                                     f'Esperado: {self.saldo_anterior - self.monto}, '
                                     f'Actual: {self.saldo_posterior}'
                })
        
        # Validar que el saldo posterior no sea negativo
        if self.saldo_posterior < 0:
            raise ValidationError({
                'saldo_posterior': f'El saldo posterior no puede ser negativo. Valor: {self.saldo_posterior}'
            })
    
    @property
    def es_aumento(self) -> bool:
        """Determina si es un aumento de presupuesto"""
        return self.tipo_movimiento in [TipoMovimiento.AUMENTO, TipoMovimiento.CREDITO]
    
    @property
    def es_disminucion(self) -> bool:
        """Determina si es una disminución de presupuesto"""
        return self.tipo_movimiento in [TipoMovimiento.DISMINUCION, TipoMovimiento.CONTRACREDITO]
    
    @property
    def afecta_ingresos(self) -> bool:
        """Determina si afecta el presupuesto de ingresos"""
        return self.presupuesto_afectado == PresupuestoAfectado.INGRESOS
    
    @property
    def afecta_gastos(self) -> bool:
        """Determina si afecta el presupuesto de gastos"""
        return self.presupuesto_afectado == PresupuestoAfectado.GASTOS
