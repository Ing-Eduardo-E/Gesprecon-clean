"""
Modelo de Configuración Contable
Elimina hardcoding de cuentas del sistema
"""

from django.db import models
from apps.comun.models import Empresa
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class ConfiguracionContable(models.Model):
    """
    Configuración de cuentas contables del sistema por empresa
    Permite parametrizar las cuentas sin hardcoding
    """
    empresa = models.OneToOneField(
        Empresa,
        on_delete=models.CASCADE,
        related_name='configuracion_contable',
        primary_key=True
    )
    
    # ========== CUENTAS DE TESORERÍA ==========
    cuenta_banco_defecto = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_banco_defecto',
        help_text="Cuenta de banco por defecto (Clase 1110)",
        null=True,
        blank=True
    )
    cuenta_caja_defecto = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_caja_defecto',
        help_text="Cuenta de caja por defecto (Clase 1105)",
        null=True,
        blank=True
    )
    
    # ========== CUENTAS DE NÓMINA ==========
    cuenta_gasto_salarios = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_gasto_salarios',
        help_text="Cuenta de gasto por salarios (Clase 5111)",
        null=True,
        blank=True
    )
    cuenta_gasto_prestaciones = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_gasto_prestaciones',
        help_text="Cuenta de gasto por prestaciones sociales (Clase 5111)",
        null=True,
        blank=True
    )
    cuenta_pasivo_salarios = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_pasivo_salarios',
        help_text="Cuenta de pasivo por salarios por pagar (Clase 2370)",
        null=True,
        blank=True
    )
    cuenta_pasivo_prestaciones = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_pasivo_prestaciones',
        help_text="Cuenta de pasivo por prestaciones sociales (Clase 2510)",
        null=True,
        blank=True
    )
    cuenta_gasto_auxilio_transporte = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_gasto_auxilio',
        help_text="Cuenta de gasto por auxilio de transporte (Ej: 511115)",
        null=True,
        blank=True
    )
    cuenta_pasivo_salud = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_pasivo_salud',
        help_text="Cuenta retenciones salud empleados (Ej: 237005)",
        null=True,
        blank=True
    )
    cuenta_pasivo_pension = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_pasivo_pension',
        help_text="Cuenta retenciones pensión empleados (Ej: 237006)",
        null=True,
        blank=True
    )
    
    # ========== CUENTAS DE DEPRECIACIÓN ==========
    cuenta_gasto_depreciacion = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_gasto_depreciacion',
        help_text="Cuenta de gasto por depreciación (Clase 5260)",
        null=True,
        blank=True
    )
    
    # ========== CUENTAS DE PROVISIONES ==========
    cuenta_gasto_provision_incobrables = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_gasto_provision',
        help_text="Cuenta de gasto por provisión de cartera (Clase 5299)",
        null=True,
        blank=True
    )
    cuenta_provision_cartera = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='config_provision_cartera',
        help_text="Cuenta de provisión de cartera (Clase 1399)",
        null=True,
        blank=True
    )
    
    # ========== PARÁMETROS DE NEGOCIO ==========
    porcentaje_provision_cartera = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=1.0,
        help_text="Porcentaje de provisión sobre cartera vencida"
    )
    dias_cartera_vencida = models.IntegerField(
        default=90,
        help_text="Días para considerar cartera como vencida"
    )
    calcular_depreciacion_automatica = models.BooleanField(
        default=True,
        help_text="Calcular depreciación mensual automáticamente"
    )
    
    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_configuracion'
        verbose_name = 'Configuración Contable'
        verbose_name_plural = 'Configuraciones Contables'

    def __str__(self):
        return f"Configuración Contable - {self.empresa.nombre}"
    
    @classmethod
    def obtener_o_crear(cls, empresa):
        """
        Obtiene la configuración de la empresa o crea una nueva si no existe
        """
        config, created = cls.objects.get_or_create(empresa=empresa)
        return config
    
    def validar_configuracion_completa(self):
        """
        Valida que todas las cuentas críticas estén configuradas
        """
        errores = []
        
        if not self.cuenta_banco_defecto:
            errores.append("Falta configurar cuenta de banco por defecto")
        if not self.cuenta_gasto_salarios:
            errores.append("Falta configurar cuenta de gasto por salarios")
        if not self.cuenta_pasivo_salarios:
            errores.append("Falta configurar cuenta de pasivo por salarios")
            
        return len(errores) == 0, errores
