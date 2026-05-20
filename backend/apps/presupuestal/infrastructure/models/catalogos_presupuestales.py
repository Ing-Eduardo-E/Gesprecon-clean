"""
Modelos Django para catálogos presupuestales (CCPET, EICE)
Capa de Infrastructure - Clean Architecture
"""
from django.db import models


class TipoCuenta(models.TextChoices):
    """Tipos de cuenta presupuestal"""
    AUXILIAR = 'A', 'Auxiliar (puede tener hijos)'
    CUENTA_FINAL = 'C', 'Cuenta final (recibe valores)'


class BaseCatalogoPresupuestal(models.Model):
    """
    Modelo base abstracto para catálogos presupuestales
    Contiene los 10 campos de homologación del proyecto original
    """
    id = models.AutoField(primary_key=True)

    # Identificación presupuestal
    codigo_completo = models.CharField(
        max_length=50,
        verbose_name="Código Completo",
        help_text="Código jerárquico completo (ej: 1.1.01.01.014.01)"
    )
    nivel = models.PositiveIntegerField(
        verbose_name="Nivel",
        help_text="Nivel de profundidad en el árbol (1-10)"
    )
    tipo = models.CharField(
        max_length=1,
        choices=TipoCuenta.choices,
        verbose_name="Tipo de Cuenta",
        help_text="A=Auxiliar, C=Cuenta final"
    )
    nombre_cuenta = models.CharField(
        max_length=500,
        verbose_name="Nombre de la Cuenta",
        help_text="Descripción del rubro presupuestal"
    )

    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de creación")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Fecha de actualización")

    class Meta:
        abstract = True
        ordering = ['codigo_completo']

    def __str__(self):
        return f"{self.codigo_completo} - {self.nombre_cuenta[:50]}"

    @property
    def es_cuenta_final(self):
        """Verificar si es cuenta final (C)"""
        return self.tipo == TipoCuenta.CUENTA_FINAL

    @property
    def es_auxiliar(self):
        """Verificar si es auxiliar (A)"""
        return self.tipo == TipoCuenta.AUXILIAR

    def get_codigo_padre(self):
        """Obtener código del padre en jerarquía"""
        if self.nivel <= 1:
            return None
        partes = self.codigo_completo.split('.')
        if len(partes) > 1:
            return '.'.join(partes[:-1])
        return None


class CatalogoCCPETIngresos(BaseCatalogoPresupuestal):
    """Catálogo CCPET para Ingresos de Entidades Públicas"""

    class Meta:
        app_label = 'presupuestal'
        verbose_name = "Catálogo CCPET - Ingresos"
        verbose_name_plural = "Catálogos CCPET - Ingresos"
        db_table = 'catalogos_ccpet_ingresos'
        ordering = ['codigo_completo']
        indexes = [
            models.Index(fields=['codigo_completo']),
            models.Index(fields=['nombre_cuenta']),
            models.Index(fields=['nivel', 'tipo']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['codigo_completo'],
                name='unique_codigo_ccpet_ingresos'
            ),
        ]


class CatalogoCCPETGastos(BaseCatalogoPresupuestal):
    """Catálogo CCPET para Gastos de Entidades Públicas"""

    class Meta:
        app_label = 'presupuestal'
        verbose_name = "Catálogo CCPET - Gastos"
        verbose_name_plural = "Catálogos CCPET - Gastos"
        db_table = 'catalogos_ccpet_gastos'
        ordering = ['codigo_completo']
        indexes = [
            models.Index(fields=['codigo_completo']),
            models.Index(fields=['nombre_cuenta']),
            models.Index(fields=['nivel', 'tipo']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['codigo_completo'],
                name='unique_codigo_ccpet_gastos'
            ),
        ]


class CatalogoEICEIngresos(BaseCatalogoPresupuestal):
    """Catálogo EICE para Ingresos de Empresas Industriales y Comerciales"""

    class Meta:
        app_label = 'presupuestal'
        verbose_name = "Catálogo EICE - Ingresos"
        verbose_name_plural = "Catálogos EICE - Ingresos"
        db_table = 'catalogos_eice_ingresos'
        ordering = ['codigo_completo']
        indexes = [
            models.Index(fields=['codigo_completo']),
            models.Index(fields=['nombre_cuenta']),
            models.Index(fields=['nivel', 'tipo']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['codigo_completo'],
                name='unique_codigo_eice_ingresos'
            ),
        ]


class CatalogoEICEGastos(BaseCatalogoPresupuestal):
    """Catálogo EICE para Gastos de Empresas Industriales y Comerciales"""

    class Meta:
        app_label = 'presupuestal'
        verbose_name = "Catálogo EICE - Gastos"
        verbose_name_plural = "Catálogos EICE - Gastos"
        db_table = 'catalogos_eice_gastos'
        ordering = ['codigo_completo']
        indexes = [
            models.Index(fields=['codigo_completo']),
            models.Index(fields=['nombre_cuenta']),
            models.Index(fields=['nivel', 'tipo']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['codigo_completo'],
                name='unique_codigo_eice_gastos'
            ),
        ]
