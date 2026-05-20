"""
Modelo CDPDetalle - Líneas de detalle del CDP
Permite CDPs multirrubro según normativa colombiana
"""
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError

from ..rubro import RubroPresupuestal
from apps.presupuestal.domain.value_objects.estados_cdp import (
    FuenteFinanciacionCDP,
)
# CentroCostos eliminado - ahora se usa FK a centros_costos.CentroCostoModel


class CDPDetalle(models.Model):
    """
    Detalle de un CDP - Cada línea representa un rubro afectado
    
    Un CDP puede tener múltiples líneas (multirrubro), cada una
    afectando un rubro presupuestal diferente.
    
    El porcentaje se calcula automáticamente basado en el valor
    de la línea respecto al valor total del CDP.
    """
    
    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)
    
    # === RELACIÓN CON CDP ===
    cdp = models.ForeignKey(
        'presupuestal.CertificadoDisponibilidadPresupuestal',
        on_delete=models.CASCADE,
        related_name='detalles',
        verbose_name='CDP'
    )
    
    # === RUBRO PRESUPUESTAL ===
    rubro_presupuestal = models.ForeignKey(
        RubroPresupuestal,
        on_delete=models.PROTECT,
        related_name='cdp_detalles',
        verbose_name='Rubro Presupuestal'
    )
    
    # === VALORES ===
    valor = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor'
    )
    
    porcentaje = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        verbose_name='Porcentaje',
        help_text='Porcentaje del valor respecto al total del CDP (0.00-100.00)'
    )
    
    # === DESCRIPCIÓN ===
    descripcion = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción',
        help_text='Descripción específica para esta línea del CDP'
    )
    
    # === FUENTE DE FINANCIACIÓN ===
    fuente_financiacion = models.CharField(
        max_length=5,
        choices=FuenteFinanciacionCDP.choices,
        default=FuenteFinanciacionCDP.FF1_RECURSOS_PROPIOS,
        verbose_name='Fuente de Financiación'
    )
    
    # === CENTRO DE COSTOS ===
    # Permite valores dinámicos según tipo de entidad (EICE, Personería, Alcaldía, etc.)
    centro_costos = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Centro de Costos',
        help_text='Centro de costos o fuente de recursos según tipo de entidad'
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
        db_table = 'presupuestal_cdp_detalle'
        verbose_name = 'Detalle de CDP'
        verbose_name_plural = 'Detalles de CDP'
        ordering = ['cdp', 'id']
        indexes = [
            models.Index(fields=['cdp']),
            models.Index(fields=['rubro_presupuestal']),
        ]
    
    def __str__(self):
        return f"{self.cdp.numero_cdp} - {self.rubro_presupuestal.codigo_completo}: ${self.valor:,.2f}"
    
    # === PROPIEDADES CALCULADAS ===
    
    @property
    def rubro_codigo(self) -> str:
        """Código del rubro para serialización"""
        return self.rubro_presupuestal.codigo_completo if self.rubro_presupuestal else ''
    
    @property
    def rubro_nombre(self) -> str:
        """Nombre del rubro para serialización"""
        return self.rubro_presupuestal.nombre_cuenta if self.rubro_presupuestal else ''
    
    @property
    def saldo_disponible_rubro(self) -> Decimal:
        """Saldo disponible del rubro"""
        return self.rubro_presupuestal.disponible if self.rubro_presupuestal else Decimal('0.00')
    
    # === VALIDACIONES ===
    
    def clean(self):
        """Validaciones del modelo"""
        super().clean()
        
        # Validar que el rubro sea de tipo GASTO
        if self.rubro_presupuestal and self.rubro_presupuestal.tipo_presupuesto != 'GASTO':
            raise ValidationError({
                'rubro_presupuestal': 'El CDP solo puede afectar rubros de GASTOS'
            })
        
        # Validar que el rubro sea cuenta final (tipo C)
        if self.rubro_presupuestal and not self.rubro_presupuestal.es_cuenta_final:
            raise ValidationError({
                'rubro_presupuestal': 'El CDP solo puede afectar cuentas finales (tipo C)'
            })
        
        # Validar que el valor no exceda el saldo disponible
        # Solo si el CDP está en estado ELABORADO (no validar en actualizaciones post-certificación)
        if self.cdp_id:
            try:
                from .cdp_model import CertificadoDisponibilidadPresupuestal
                cdp = CertificadoDisponibilidadPresupuestal.objects.get(pk=self.cdp_id)
                if cdp.puede_editarse:
                    if self.rubro_presupuestal and self.valor > self.rubro_presupuestal.disponible:
                        raise ValidationError({
                            'valor': f'El valor ({self.valor:,.2f}) excede el saldo disponible '
                                    f'del rubro ({self.rubro_presupuestal.disponible:,.2f})'
                        })
            except:
                pass
    
    def calcular_porcentaje(self) -> Decimal:
        """Calcula el porcentaje basado en el valor total del CDP"""
        if self.cdp and self.cdp.valor_total and self.cdp.valor_total > 0:
            porcentaje = (self.valor / self.cdp.valor_total) * Decimal('100')
            # Redondear a 2 decimales para cumplir con max_digits=6, decimal_places=2
            return porcentaje.quantize(Decimal('0.01'))
        return Decimal('100.00')
    
    def save(self, *args, **kwargs):
        # Calcular porcentaje automáticamente
        self.porcentaje = self.calcular_porcentaje()
        
        # Ejecutar validaciones
        self.full_clean()
        
        super().save(*args, **kwargs)
