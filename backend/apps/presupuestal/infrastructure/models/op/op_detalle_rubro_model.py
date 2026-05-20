"""
Modelo de Detalle de Rubro para Obligaciones Presupuestales (OP)

Registra la distribución del valor de la OP entre los rubros presupuestales,
heredando los valores del RPDetalleRubro.

NOTA IMPORTANTE (Decreto 111 de 1996):
Este modelo es SOLO para trazabilidad y reportes.
La OP NO afecta el rubro presupuestal (eso ya lo hizo el RP).
La OP solo reconoce la deuda y afecta el saldo disponible del RP.
"""

from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError

from apps.autenticacion.models import Usuario


class OPDetalleRubro(models.Model):
    """
    Distribución de valores de la OP por rubro presupuestal.
    
    PROPÓSITO: Trazabilidad y reportes de ejecución detallados.
    NO afecta el presupuesto del rubro (ya lo hizo el RP).
    
    Ejemplo:
    - OP de $2,160,805
    - OPDetalleRubro 1: Sueldo básico = $2,067,473
    - OPDetalleRubro 2: Subsidio alimentación = $93,332
    """
    
    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)
    
    # === RELACIONES ===
    op = models.ForeignKey(
        'presupuestal.ObligacionPresupuestal',
        on_delete=models.CASCADE,
        related_name='detalles_rubro',
        verbose_name='Obligación Presupuestal'
    )
    
    rubro_presupuestal = models.ForeignKey(
        'presupuestal.RubroPresupuestal',
        on_delete=models.PROTECT,
        related_name='ops_detalles',
        verbose_name='Rubro Presupuestal'
    )
    
    # Referencia al detalle original del RP (para trazabilidad)
    rp_detalle_rubro = models.ForeignKey(
        'presupuestal.RPDetalleRubro',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ops_detalles',
        verbose_name='Detalle Rubro RP Origen',
        help_text='Referencia al RPDetalleRubro del que hereda el valor'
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
        related_name='op_detalles_rubro_creados',
        verbose_name='Creado Por'
    )
    
    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_op_detalle_rubro'
        verbose_name = 'Detalle Rubro en OP'
        verbose_name_plural = 'Detalles Rubro en OP'
        unique_together = [['op', 'rubro_presupuestal']]
        indexes = [
            models.Index(fields=['op']),
            models.Index(fields=['rubro_presupuestal']),
        ]
    
    def __str__(self):
        return f"OP {self.op.numero_op} - Rubro {self.rubro_presupuestal.codigo_completo} (${self.valor:,.0f})"
    
    @property
    def codigo_rubro(self) -> str:
        """Código completo del rubro"""
        return self.rubro_presupuestal.codigo_completo if self.rubro_presupuestal else ''
    
    @property
    def nombre_rubro(self) -> str:
        """Nombre del rubro"""
        return self.rubro_presupuestal.nombre if self.rubro_presupuestal else ''
    
    def clean(self):
        """Validaciones"""
        super().clean()
        
        if self.valor <= 0:
            raise ValidationError({
                'valor': 'El valor debe ser mayor a cero'
            })
        
        # Validar que el valor sea entero
        if self.valor != int(self.valor):
            raise ValidationError({
                'valor': 'El valor debe ser un número entero (sin decimales)'
            })
    
    def save(self, *args, **kwargs):
        # Asegurar que el valor sea entero
        self.valor = Decimal(int(self.valor))
        self.full_clean()
        super().save(*args, **kwargs)

