"""
Constantes del dominio de nómina - Colombia 2025
Sistema de Gestión de Nómina para Entidades Públicas
"""

from .catalogos import (
    CATALOGO_ARL,
    CATALOGO_BANCOS,
    CATALOGO_CAJAS_COMPENSACION,
    CATALOGO_EPS,
    CATALOGO_FONDOS_CESANTIAS,
    CATALOGO_FONDOS_PENSION,
    CatalogoItem,
)
from .nomina_constants import (
    DIAS_ANIO,
    DIAS_MES,
    # Festivos
    FESTIVOS_2025,
    # Tiempo
    HORAS_MES,
    # Parámetros base
    PARAMETROS_2025,
    PARAMETROS_2026,
    PERMISOS_POR_ROL,
    PORCENTAJES_ARL,
    PORCENTAJES_EXTRAS,
    # Seguridad social
    PORCENTAJES_SEGURIDAD_SOCIAL,
    # Prestaciones
    PRESTACIONES,
    # Embargos
    PRIORIDAD_EMBARGOS,
    # Recargos
    RECARGOS,
    # Roles y permisos
    ROLES,
    # Salario integral
    SALARIO_INTEGRAL,
    # Retención en la fuente
    TABLA_RETENCION_FUENTE,
    # Horas extras
    TIPOS_HORA_EXTRA,
    # Tipos de novedad
    TIPOS_NOVEDAD,
    # Auxilios
    TIPOS_SUSPENDEN_TRANSPORTE,
    # Validaciones
    VALIDACIONES,
    CategoriaNovedad,
    ClasificacionOperativa,
    EstadoNovedad,
    Festivo,
    FrecuenciaNovedad,
    Parametros2025,
    Parametros2026,
    PorcentajesSeguridadSocial,
    Prestaciones,
    PrioridadEmbargos,
    RangoRetencion,
    Recargos,
    Roles,
    SalarioIntegral,
    TiposHoraExtra,
    TiposNovedad,
    Validaciones,
)

__all__ = [
    # Parámetros base
    'PARAMETROS_2025',
    'Parametros2025',
    
    # Seguridad social
    'PORCENTAJES_SEGURIDAD_SOCIAL',
    'PorcentajesSeguridadSocial',
    'PORCENTAJES_ARL',
    
    # Recargos
    'RECARGOS',
    'Recargos',
    
    # Tiempo
    'HORAS_MES',
    'DIAS_MES',
    'DIAS_ANIO',
    
    # Prestaciones
    'PRESTACIONES',
    'Prestaciones',
    
    # Salario integral
    'SALARIO_INTEGRAL',
    'SalarioIntegral',
    
    # Retención en la fuente
    'TABLA_RETENCION_FUENTE',
    'RangoRetencion',
    
    # Festivos
    'FESTIVOS_2025',
    'Festivo',
    
    # Validaciones
    'VALIDACIONES',
    'Validaciones',
    
    # Roles y permisos
    'ROLES',
    'Roles',
    'PERMISOS_POR_ROL',
    
    # Tipos de novedad
    'TIPOS_NOVEDAD',
    'TiposNovedad',
    'ClasificacionOperativa',
    'FrecuenciaNovedad',
    'EstadoNovedad',
    'CategoriaNovedad',
    
    # Horas extras
    'TIPOS_HORA_EXTRA',
    'TiposHoraExtra',
    'PORCENTAJES_EXTRAS',
    
    # Embargos
    'PRIORIDAD_EMBARGOS',
    'PrioridadEmbargos',
    
    # Auxilios
    'TIPOS_SUSPENDEN_TRANSPORTE',
    
    # Catálogos
    'CatalogoItem',
    'CATALOGO_EPS',
    'CATALOGO_FONDOS_PENSION',
    'CATALOGO_FONDOS_CESANTIAS',
    'CATALOGO_CAJAS_COMPENSACION',
    'CATALOGO_ARL',
    'CATALOGO_BANCOS',
]
