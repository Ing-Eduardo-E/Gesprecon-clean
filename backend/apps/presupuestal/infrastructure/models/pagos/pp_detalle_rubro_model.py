"""
Modelo de Detalle de Rubro para Pagos Presupuestales (PP)

Registra la distribución del valor del pago entre los rubros presupuestales,
heredando los valores del OPDetalleRubro.

NOTA IMPORTANTE (Decreto 111 de 1996):
Este modelo es SOLO para trazabilidad y reportes.
El PP NO afecta el rubro presupuestal (eso ya lo hizo el RP).
El PP solo registra el desembolso efectivo del valor obligado en la OP.
"""

from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError

from apps.autenticacion.models import Usuario


class PPDetalleRubro(models.Model):
    """
    Distribución de valores del PP por rubro presupuestal.
    
    PROPÓSITO: Trazabilidad y reportes de ejecución detallados.
    NO afecta el presupuesto del rubro (ya lo hizo el RP).
    
    Hereda la distribución de rubros de la OP padre.
    
    Ejemplo:
    - PP de $2,160,805 (pago total de una OP)
    - PPDetalleRubro 1: Sueldo básico = $2,067,473
    - PPDetalleRubro 2: Subsidio alimentación = $93,332
    """
    
    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)
    
    # === RELACIONES ===
    pp = models.ForeignKey(
        'presupuestal.PagoPresupuestal',
        on_delete=models.CASCADE,
        related_name='detalles_rubro',
        verbose_name='Pago Presupuestal'
    )
    
    rubro_presupuestal = models.ForeignKey(
        'presupuestal.RubroPresupuestal',
        on_delete=models.PROTECT,
        related_name='pps_detalles',
        verbose_name='Rubro Presupuestal'
    )
    
    # Referencia al detalle original de la OP (para trazabilidad)
    op_detalle_rubro = models.ForeignKey(
        'presupuestal.OPDetalleRubro',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pps_detalles',
        verbose_name='Detalle Rubro OP Origen',
        help_text='Referencia al OPDetalleRubro del que hereda el valor'
    )
    
    # === VALORES (ENTEROS, SIN DECIMALES) ===
    valor = models.DecimalField(
        max_digits=18,
        decimal_places=0,  # Sin decimales
        validators=[MinValueValidator(Decimal('1'))],
        verbose_name='Valor',
        help_text='Valor asignado a este rubro (entero, sin decimales)'
    )
    
    # === AUDITORÍA ===
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )
    
    created_by = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pp_detalles_rubro_creados',
        verbose_name='Creado por'
    )
    
    class Meta:
        db_table = 'presupuestal_pp_detalle_rubro'
        verbose_name = 'Detalle de Rubro PP'
        verbose_name_plural = 'Detalles de Rubro PP'
        ordering = ['pp', 'id']
        # Un rubro solo puede aparecer una vez por PP
        unique_together = [['pp', 'rubro_presupuestal']]
    
    def __str__(self):
        return f"{self.pp.numero_pp} - {self.rubro_presupuestal.codigo_completo}: ${self.valor:,.0f}"
    
    def clean(self):
        """Validaciones de integridad"""
        super().clean()
        
        # Validar que el rubro esté en la OP padre
        if self.pp_id and self.rubro_presupuestal_id:
            op = self.pp.op
            rubros_op = op.detalles_rubro.values_list('rubro_presupuestal_id', flat=True)
            if self.rubro_presupuestal_id not in rubros_op:
                raise ValidationError({
                    'rubro_presupuestal': f'El rubro {self.rubro_presupuestal.codigo} no está en la OP {op.numero_op}'
                })
    
    @classmethod
    def crear_desde_op(cls, pp, usuario=None):
        """
        Crea los detalles de rubro del PP copiando los de la OP.
        
        Si el PP es por un valor menor al de la OP (pago parcial),
        distribuye proporcionalmente entre los rubros.
        
        Args:
            pp: PagoPresupuestal - El pago presupuestal
            usuario: Usuario - Usuario que crea los registros
            
        Returns:
            list: Lista de PPDetalleRubro creados
        """
        op = pp.op
        detalles_op = op.detalles_rubro.all()
        
        if not detalles_op.exists():
            return []
        
        # Calcular factor de proporción si es pago parcial
        valor_op = float(op.valor_total)
        valor_pp = float(pp.valor_pago)
        factor = valor_pp / valor_op if valor_op > 0 else 1
        
        detalles_creados = []
        total_asignado = Decimal('0')
        
        # Ordenar por valor descendente para ajustar en el último
        detalles_ordenados = list(detalles_op.order_by('-valor'))
        
        for i, detalle_op in enumerate(detalles_ordenados):
            if i == len(detalles_ordenados) - 1:
                # Último detalle: asignar el resto para evitar diferencias por redondeo
                valor_detalle = Decimal(str(valor_pp)) - total_asignado
            else:
                # Calcular proporcionalmente
                valor_detalle = Decimal(str(round(float(detalle_op.valor) * factor)))
            
            if valor_detalle > 0:
                detalle_pp = cls.objects.create(
                    pp=pp,
                    rubro_presupuestal=detalle_op.rubro_presupuestal,
                    op_detalle_rubro=detalle_op,
                    valor=valor_detalle,
                    created_by=usuario
                )
                detalles_creados.append(detalle_pp)
                total_asignado += valor_detalle
        
        return detalles_creados