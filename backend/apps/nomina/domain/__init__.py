"""
Domain Layer - Nómina Colombia 2025
Sistema de Gestión de Nómina para Entidades Públicas

Este módulo contiene la lógica de negocio pura del sistema de nómina,
incluyendo cálculos, constantes y reglas de negocio colombianas.

Estructura:
- constants/: Parámetros legales, catálogos y configuraciones
- services/: Funciones de cálculo de nómina
- validators/: Validadores de datos
- enums/: Enumeraciones del dominio
"""

# Importar constantes principales para acceso directo
from .constants import (
    CATALOGO_ARL,
    CATALOGO_BANCOS,
    CATALOGO_CAJAS_COMPENSACION,
    # Catálogos
    CATALOGO_EPS,
    CATALOGO_FONDOS_CESANTIAS,
    CATALOGO_FONDOS_PENSION,
    DIAS_ANIO,
    DIAS_MES,
    FESTIVOS_2025,
    HORAS_MES,
    PARAMETROS_2025,
    PERMISOS_POR_ROL,
    PORCENTAJES_ARL,
    PORCENTAJES_EXTRAS,
    PORCENTAJES_SEGURIDAD_SOCIAL,
    PRESTACIONES,
    PRIORIDAD_EMBARGOS,
    RECARGOS,
    ROLES,
    SALARIO_INTEGRAL,
    TABLA_RETENCION_FUENTE,
    TIPOS_HORA_EXTRA,
    TIPOS_NOVEDAD,
    TIPOS_SUSPENDEN_TRANSPORTE,
    VALIDACIONES,
)

# Importar servicios principales para acceso directo
from .services import (
    calcular_aportes_patronales,
    calcular_auxilio_transporte,
    calcular_capacidad_libranza,
    calcular_cesantias,
    calcular_deducciones,
    # Funciones agregadas
    calcular_devengados,
    # Embargos
    calcular_embargo_efectivo,
    calcular_fsp,
    # Horas extras
    calcular_horas_extras_diurnas,
    calcular_horas_extras_dominicales_diurnas,
    calcular_horas_extras_dominicales_nocturnas,
    calcular_horas_extras_nocturnas,
    # Seguridad social
    calcular_ibc,
    calcular_indemnizacion,
    calcular_intereses_cesantias,
    calcular_neto_pagar,
    calcular_pension_empleado,
    calcular_prima_servicios,
    # Prestaciones
    calcular_provisiones_mensuales,
    calcular_recargo_dominical_festivo,
    calcular_recargo_nocturno,
    calcular_retencion_fuente,
    calcular_salario_basico,
    calcular_salud_empleado,
    calcular_total_deducciones,
    # Totales
    calcular_total_devengado,
    calcular_total_embargos,
    calcular_vacaciones,
    # Cálculos básicos
    calcular_valor_hora,
    redondear_a_pila,
)

__all__ = [
    # Constantes
    'PARAMETROS_2025',
    'PORCENTAJES_SEGURIDAD_SOCIAL',
    'PORCENTAJES_ARL',
    'RECARGOS',
    'HORAS_MES',
    'DIAS_MES',
    'DIAS_ANIO',
    'PRESTACIONES',
    'SALARIO_INTEGRAL',
    'TABLA_RETENCION_FUENTE',
    'FESTIVOS_2025',
    'VALIDACIONES',
    'ROLES',
    'PERMISOS_POR_ROL',
    'TIPOS_NOVEDAD',
    'TIPOS_HORA_EXTRA',
    'PORCENTAJES_EXTRAS',
    'PRIORIDAD_EMBARGOS',
    'TIPOS_SUSPENDEN_TRANSPORTE',
    
    # Catálogos
    'CATALOGO_EPS',
    'CATALOGO_FONDOS_PENSION',
    'CATALOGO_FONDOS_CESANTIAS',
    'CATALOGO_CAJAS_COMPENSACION',
    'CATALOGO_ARL',
    'CATALOGO_BANCOS',
    
    # Servicios
    'calcular_valor_hora',
    'calcular_salario_basico',
    'calcular_auxilio_transporte',
    'calcular_horas_extras_diurnas',
    'calcular_horas_extras_nocturnas',
    'calcular_horas_extras_dominicales_diurnas',
    'calcular_horas_extras_dominicales_nocturnas',
    'calcular_recargo_nocturno',
    'calcular_recargo_dominical_festivo',
    'calcular_ibc',
    'redondear_a_pila',
    'calcular_salud_empleado',
    'calcular_pension_empleado',
    'calcular_fsp',
    'calcular_retencion_fuente',
    'calcular_aportes_patronales',
    'calcular_provisiones_mensuales',
    'calcular_prima_servicios',
    'calcular_cesantias',
    'calcular_intereses_cesantias',
    'calcular_vacaciones',
    'calcular_indemnizacion',
    'calcular_total_devengado',
    'calcular_total_deducciones',
    'calcular_neto_pagar',
    'calcular_devengados',
    'calcular_deducciones',
    'calcular_embargo_efectivo',
    'calcular_capacidad_libranza',
    'calcular_total_embargos',
]
