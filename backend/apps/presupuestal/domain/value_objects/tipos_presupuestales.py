"""
Value Objects y Enums para tipos presupuestales
Basados en normativa colombiana - Decreto 111 de 1996
"""
from django.db import models


class TipoCuenta(models.TextChoices):
    """
    Tipo de cuenta presupuestal según estructura jerárquica
    """
    AUXILIAR = 'A', 'Auxiliar'  # Cuenta de agrupación
    CUENTA_FINAL = 'C', 'Cuenta Final'  # Cuenta que puede tener valores


class TipoPresupuesto(models.TextChoices):
    """
    Tipo de presupuesto según clasificación general
    """
    INGRESO = 'INGRESO', 'Ingresos'
    GASTO = 'GASTO', 'Gastos'


class TipoEmpresa(models.TextChoices):
    """
    Tipos de empresa según normativa colombiana
    Determina el catálogo presupuestal a usar
    """
    PUBLICA = 'PUBLICA', 'Entidad Pública Descentralizada'
    EICE = 'EICE', 'Empresa Industrial y Comercial del Estado'


# NOTA: CentroCostos eliminado - ahora se usa FK a centros_costos.CentroCostoModel
# El enum CentroCostos previo (ACU, ALC, ASE, ADM) se migró al módulo centros_costos
# como un catálogo global más flexible que soporta múltiples tipos de entidad


class EstadoAprobacion(models.TextChoices):
    """
    Estados de aprobación del presupuesto inicial
    Una vez APROBADO, los rubros existentes no pueden modificarse
    Solo se pueden crear nuevos rubros post-aprobación
    """
    BORRADOR = 'BORRADOR', 'Borrador'
    APROBADO = 'APROBADO', 'Aprobado'
