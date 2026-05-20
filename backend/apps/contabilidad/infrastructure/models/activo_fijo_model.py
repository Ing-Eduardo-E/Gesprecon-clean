"""
Modelos para Gestión de Activos Fijos
NICSP 13 - Propiedades, Planta y Equipo
"""

from django.db import models
from decimal import Decimal
from apps.comun.models import Empresa
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class CategoriaActivoFijo(models.TextChoices):
    """Categorías de activos fijos según NICSP 13"""
    MUEBLES = 'MUEBLES', 'Muebles y Enseres'
    EQUIPOS_OFICINA = 'EQUIPOS_OFICINA', 'Equipos de Oficina'
    EQUIPOS_COMPUTO = 'EQUIPOS_COMPUTO', 'Equipos de Cómputo'
    VEHICULOS = 'VEHICULOS', 'Vehículos'
    MAQUINARIA = 'MAQUINARIA', 'Maquinaria y Equipo'
    EDIFICIOS = 'EDIFICIOS', 'Edificios'
    TERRENOS = 'TERRENOS', 'Terrenos'


class EstadoActivoFijo(models.TextChoices):
    """Estados del activo fijo"""
    ACTIVO = 'ACTIVO', 'En Uso'
    INACTIVO = 'INACTIVO', 'Fuera de Servicio'
    BAJA = 'BAJA', 'Dado de Baja'
    MANTENIMIENTO = 'MANTENIMIENTO', 'En Mantenimiento'


class MetodoDepreciacion(models.TextChoices):
    """Métodos de depreciación permitidos"""
    LINEAL = 'LINEAL', 'Línea Recta'
    UNIDADES_PRODUCCION = 'UNIDADES', 'Unidades de Producción'
    SALDO_DECRECIENTE = 'DECRECIENTE', 'Saldo Decreciente'


class ActivoFijo(models.Model):
    """
    Registro de activos fijos de la entidad
    Implementa NICSP 13
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='activos_fijos'
    )
    
    # Identificación
    codigo = models.CharField(
        max_length=20,
        unique=True,
        help_text="Código único del activo (ej: AF-2024-001)"
    )
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    categoria = models.CharField(
        max_length=20,
        choices=CategoriaActivoFijo.choices
    )
    
    # Datos de Adquisición
    fecha_adquisicion = models.DateField()
    valor_adquisicion = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        help_text="Costo histórico de adquisición"
    )
    proveedor = models.CharField(max_length=200, blank=True)
    numero_factura = models.CharField(max_length=50, blank=True)
    
    # Depreciación
    vida_util_anos = models.IntegerField(
        help_text="Vida útil estimada en años"
    )
    valor_residual = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Valor estimado al final de la vida útil"
    )
    metodo_depreciacion = models.CharField(
        max_length=20,
        choices=MetodoDepreciacion.choices,
        default=MetodoDepreciacion.LINEAL
    )
    
    # Cuentas Contables
    cuenta_activo = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='activos_fijos_activo',
        help_text="Cuenta del activo (Clase 15)"
    )
    cuenta_depreciacion_acumulada = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='activos_fijos_depreciacion',
        help_text="Cuenta de depreciación acumulada (Clase 15)"
    )
    cuenta_gasto_depreciacion = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='activos_fijos_gasto',
        help_text="Cuenta de gasto por depreciación (Clase 52)"
    )
    
    # Ubicación y Responsable
    ubicacion = models.CharField(max_length=200, blank=True)
    responsable = models.CharField(max_length=200, blank=True)
    
    # Estado
    estado = models.CharField(
        max_length=20,
        choices=EstadoActivoFijo.choices,
        default=EstadoActivoFijo.ACTIVO
    )
    fecha_baja = models.DateField(null=True, blank=True)
    motivo_baja = models.TextField(blank=True)
    
    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_activo_fijo'
        ordering = ['codigo']
        verbose_name = 'Activo Fijo'
        verbose_name_plural = 'Activos Fijos'

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"
    
    def calcular_depreciacion_anual(self):
        """
        Calcula la depreciación anual según el método configurado
        """
        if self.metodo_depreciacion == MetodoDepreciacion.LINEAL:
            return (self.valor_adquisicion - self.valor_residual) / self.vida_util_anos
        # Otros métodos se pueden implementar aquí
        return Decimal('0')
    
    def calcular_depreciacion_mensual(self):
        """
        Calcula la depreciación mensual
        """
        return self.calcular_depreciacion_anual() / 12
    
    def obtener_valor_neto(self, fecha=None):
        """
        Calcula el valor neto del activo (costo - depreciación acumulada)
        """
        depreciacion_acumulada = self.depreciaciones.aggregate(
            total=models.Sum('valor_depreciacion')
        )['total'] or Decimal('0')
        
        return self.valor_adquisicion - depreciacion_acumulada


class DepreciacionMensual(models.Model):
    """
    Registro de depreciación mensual de activos fijos
    """
    activo_fijo = models.ForeignKey(
        ActivoFijo,
        on_delete=models.CASCADE,
        related_name='depreciaciones'
    )
    periodo = models.CharField(
        max_length=7,
        help_text="Período en formato YYYY-MM"
    )
    valor_depreciacion = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        help_text="Valor de depreciación del mes"
    )
    depreciacion_acumulada = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        help_text="Depreciación acumulada hasta este mes"
    )
    valor_neto = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        help_text="Valor neto del activo (costo - depreciación acumulada)"
    )
    comprobante = models.ForeignKey(
        'ComprobanteContable',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='depreciaciones'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'contabilidad_depreciacion_mensual'
        unique_together = [['activo_fijo', 'periodo']]
        ordering = ['-periodo']
        verbose_name = 'Depreciación Mensual'
        verbose_name_plural = 'Depreciaciones Mensuales'

    def __str__(self):
        return f"{self.activo_fijo.codigo} - {self.periodo} - ${self.valor_depreciacion:,.2f}"
