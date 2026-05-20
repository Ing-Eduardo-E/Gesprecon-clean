"""
Servicios del dominio de nómina
Sistema de Gestión de Nómina para Entidades Públicas - Colombia 2025
"""

from .calculos_nomina_service import (
    AportesPatronalesResult,
    DeduccionesResult,
    # TypedDicts para tipado
    DevengadosResult,
    EmbargoResult,
    FSPResult,
    ProvisionesMensualesResult,
    # Aportes patronales
    calcular_aportes_patronales,
    calcular_auxilio_transporte,
    calcular_cesantias,
    # Función agregada de devengados
    calcular_devengados,
    calcular_fsp,
    # Horas extras y recargos
    calcular_horas_extras_diurnas,
    calcular_horas_extras_dominicales_diurnas,
    calcular_horas_extras_dominicales_nocturnas,
    calcular_horas_extras_nocturnas,
    # IBC y Seguridad Social
    calcular_ibc,
    # Incapacidades
    calcular_incapacidad_enfermedad_general,
    # Indemnización
    calcular_indemnizacion,
    calcular_intereses_cesantias,
    calcular_neto_pagar,
    calcular_pension_empleado,
    # Prestaciones individuales
    calcular_prima_servicios,
    # Provisiones
    calcular_provisiones_mensuales,
    calcular_recargo_dominical_festivo,
    calcular_recargo_nocturno,
    # Retención en la fuente
    calcular_retencion_fuente,
    calcular_salario_basico,
    calcular_salud_empleado,
    calcular_total_deducciones,
    # Totales
    calcular_total_devengado,
    calcular_vacaciones,
    # Funciones básicas
    calcular_valor_hora,
    redondear_a_pila,
)
from .deducciones_service import (
    DeduccionesResult as DeduccionesResultFull,
)
from .deducciones_service import (
    calcular_deducciones,
)
from .embargo_service import (
    # Reglas de auxilios en licencias
    REGLAS_AUXILIOS_EN_LICENCIAS,
    # Reglas de incapacidades
    REGLAS_INCAPACIDADES,
    TIPOS_LIBRANZAS,
    # Topes legales
    TOPES_EMBARGOS,
    TOPES_LIBRANZAS,
    # TypedDicts
    EmbargoEfectivoResult,
    ReglasAuxiliosEnLicencias,
    ReglasIncapacidadATEL,
    ReglasIncapacidadEG,
    TopesEmbargos,
    TopesLibranzas,
    ValidacionLibranzaResult,
    calcular_capacidad_libranza,
    # Cálculo de embargos
    calcular_embargo_efectivo,
    calcular_total_embargos,
    es_licencia_remunerada_completa,
    licencia_mantiene_alimentacion,
    licencia_suspende_alimentacion,
    licencia_suspende_transporte,
    ordenar_embargos_por_prioridad,
)

__all__ = [
    # Funciones básicas
    'calcular_valor_hora',
    'calcular_salario_basico',
    'calcular_auxilio_transporte',
    
    # Horas extras y recargos
    'calcular_horas_extras_diurnas',
    'calcular_horas_extras_nocturnas',
    'calcular_horas_extras_dominicales_diurnas',
    'calcular_horas_extras_dominicales_nocturnas',
    'calcular_recargo_nocturno',
    'calcular_recargo_dominical_festivo',
    
    # Incapacidades
    'calcular_incapacidad_enfermedad_general',
    
    # IBC y Seguridad Social
    'calcular_ibc',
    'redondear_a_pila',
    'calcular_salud_empleado',
    'calcular_pension_empleado',
    'calcular_fsp',
    
    # Retención en la fuente
    'calcular_retencion_fuente',
    
    # Aportes patronales
    'calcular_aportes_patronales',
    
    # Provisiones
    'calcular_provisiones_mensuales',
    
    # Prestaciones individuales
    'calcular_prima_servicios',
    'calcular_cesantias',
    'calcular_intereses_cesantias',
    'calcular_vacaciones',
    
    # Indemnización
    'calcular_indemnizacion',
    
    # Totales
    'calcular_total_devengado',
    'calcular_total_deducciones',
    'calcular_neto_pagar',
    
    # Funciones agregadas
    'calcular_devengados',
    'calcular_deducciones',
    
    # TypedDicts
    'DevengadosResult',
    'DeduccionesResult',
    'DeduccionesResultFull',
    'FSPResult',
    'AportesPatronalesResult',
    'ProvisionesMensualesResult',
    'EmbargoResult',
    'EmbargoEfectivoResult',
    'ValidacionLibranzaResult',
    
    # Embargos
    'calcular_embargo_efectivo',
    'calcular_capacidad_libranza',
    'ordenar_embargos_por_prioridad',
    'calcular_total_embargos',
    'TOPES_EMBARGOS',
    'TopesEmbargos',
    'TOPES_LIBRANZAS',
    'TopesLibranzas',
    'TIPOS_LIBRANZAS',
    
    # Reglas de incapacidades
    'REGLAS_INCAPACIDADES',
    'ReglasIncapacidadEG',
    'ReglasIncapacidadATEL',
    
    # Reglas de auxilios
    'REGLAS_AUXILIOS_EN_LICENCIAS',
    'ReglasAuxiliosEnLicencias',
    'licencia_suspende_transporte',
    'licencia_suspende_alimentacion',
    'licencia_mantiene_alimentacion',
    'es_licencia_remunerada_completa',
]
