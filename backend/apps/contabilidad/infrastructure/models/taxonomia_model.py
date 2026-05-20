from django.db import models
from apps.comun.models.empresa import Empresa
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class ReglaMapeoPUC(models.Model):
    """
    Regla de mapeo: prefijos PUC → fila en plantilla XLSX oficial SSPD.

    Equivalente a esfMappings.ts / erMappings.ts / fc01Mappings.ts
    del proyecto xbrl-generator. Cada regla define qué cuentas del
    catálogo PUC se suman para llenar una fila específica del Excel.

    Es un catálogo global (sin FK empresa) — las mismas reglas aplican
    a todas las EICE. Los ajustes por empresa van en MapeoPersonalizadoEmpresa.
    """

    TAXONOMIA_CHOICES = [
        ('R414', 'Resolución 414 CGN'),
        ('IFE', 'IFE Trimestral'),
        ('GRUPO1', 'Grupo 1 — NIIF Plenas'),
        ('GRUPO2', 'Grupo 2 — NIIF PYMES'),
        ('GRUPO3', 'Grupo 3 — Microempresas'),
    ]

    PERIODO_CHOICES = [
        ('instant', 'Instante (ESF — fecha de corte)'),
        ('duration', 'Duración (ER — rango del período)'),
    ]

    taxonomia = models.CharField(max_length=20, choices=TAXONOMIA_CHOICES, default='R414')
    hoja = models.CharField(max_length=20, help_text="Nombre de la hoja en el Excel SSPD (ej: Hoja2, Hoja3)")
    fila = models.PositiveIntegerField(help_text="Número de fila en esa hoja del Excel oficial")

    label = models.CharField(max_length=300, help_text="Descripción del concepto contable")
    xbrl_concepto = models.CharField(
        max_length=200, blank=True,
        help_text="Nombre del concepto XBRL en la taxonomía SSPD (ej: EfectivoYEquivalentes)"
    )
    periodo_tipo = models.CharField(max_length=20, choices=PERIODO_CHOICES, default='instant')

    puc_prefijos = models.JSONField(
        default=list,
        help_text="Prefijos PUC a sumar (ej: ['11', '12'])"
    )
    puc_excluir = models.JSONField(
        default=list,
        help_text="Prefijos PUC a excluir de la suma (ej: ['1132'])"
    )
    usar_abs = models.BooleanField(
        default=False,
        help_text="Usar valor absoluto — para deterioros que tienen saldo acreedor"
    )

    es_ife = models.BooleanField(
        default=False,
        help_text="Aparece en el reporte IFE trimestral (subconjunto simplificado)"
    )
    es_activo = models.BooleanField(default=True)
    orden = models.PositiveIntegerField(default=0, help_text="Orden dentro de la hoja")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Regla de Mapeo PUC"
        verbose_name_plural = "Reglas de Mapeo PUC"
        unique_together = ('taxonomia', 'hoja', 'fila')
        ordering = ['taxonomia', 'hoja', 'fila']
        db_table = 'contabilidad_regla_mapeo_puc'

    def __str__(self) -> str:
        return f"[{self.taxonomia}] {self.hoja}:{self.fila} — {self.label}"


class MapeoPersonalizadoEmpresa(models.Model):
    """
    Override por empresa: ajusta qué prefijos PUC contribuyen a una regla.

    Permite que empresas con planes de cuentas auxiliares propios
    agreguen o excluyan prefijos adicionales sin modificar la regla global.
    """

    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='mapeos_personalizados_xbrl'
    )
    regla = models.ForeignKey(
        ReglaMapeoPUC,
        on_delete=models.CASCADE,
        related_name='personalizaciones'
    )
    puc_adicionales = models.JSONField(
        default=list,
        help_text="Prefijos PUC adicionales para esta empresa"
    )
    puc_excluir_extra = models.JSONField(
        default=list,
        help_text="Prefijos PUC a excluir además de la regla base"
    )
    activo = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Mapeo Personalizado por Empresa"
        verbose_name_plural = "Mapeos Personalizados por Empresa"
        unique_together = ('empresa', 'regla')
        db_table = 'contabilidad_mapeo_personalizado_empresa'

    def __str__(self) -> str:
        return f"{self.empresa.nombre} | {self.regla}"


class TaxonomiaSUI(models.Model):
    """
    Representa un concepto en la taxonomía SUI (Ej: R414)
    """
    codigo = models.CharField(max_length=50, help_text="Código del concepto en la taxonomía SUI")
    nombre = models.CharField(max_length=500)
    descripcion = models.TextField(null=True, blank=True)
    version = models.CharField(max_length=20, default="R414")
    activo = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Taxonomía SUI"
        verbose_name_plural = "Taxonomías SUI"
        unique_together = ('codigo', 'version')
        db_table = 'contabilidad_taxonomia_sui'

    def __str__(self):
        return f"[{self.codigo}] {self.nombre}"

class MapeoTaxonomiaSUI(models.Model):
    """
    Vincula una cuenta del catálogo contable local con un concepto de la taxonomía SUI
    """
    cuenta_contable = models.ForeignKey(
        CatalogoContable, 
        on_delete=models.CASCADE,
        related_name='mapeos_sui'
    )
    concepto_sui = models.ForeignKey(
        TaxonomiaSUI,
        on_delete=models.CASCADE,
        related_name='cuentas_mapeadas'
    )
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='mapeos_taxonomia'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Mapeo Taxonomía SUI"
        verbose_name_plural = "Mapeos Taxonomía SUI"
        unique_together = ('cuenta_contable', 'concepto_sui', 'empresa')
        db_table = 'contabilidad_mapeo_taxonomia'

    def __str__(self):
        return f"{self.cuenta_contable.codigo} -> {self.concepto_sui.codigo}"
