"""
TIPOS PARA GESTIÓN COMPLETA DE NOVEDADES DE NÓMINA

Basado en manuales de procedimiento de nómina de:
- Universidad de Pamplona
- ADRES
- IPES
- Superintendencia de Sociedades
- UNP

Clasificación según naturaleza y operación de las novedades.
"""

from decimal import Decimal
from typing import Any

# =============================================================================
# CONSTANTES Y ENUMS
# =============================================================================

class TipoNovedad:
    """Tipos de novedad completos según clasificación de manuales de nómina colombianos"""
    
    # ====== 1. VINCULACIÓN Y RETIRO (Situación Laboral) ======
    INGRESO = 'ingreso'
    RETIRO = 'retiro'
    TRASLADO_CARGO = 'traslado_cargo'
    ENCARGO = 'encargo'
    ASCENSO = 'ascenso'
    NOMBRAMIENTO = 'nombramiento'
    
    # ====== 2. AUSENTISMOS Y LICENCIAS ======
    # Incapacidades
    INCAPACIDAD_EG = 'incapacidad_eg'
    INCAPACIDAD_AT = 'incapacidad_at'
    INCAPACIDAD_EL = 'incapacidad_el'
    
    # Licencias
    LICENCIA_MATERNIDAD = 'licencia_maternidad'
    LICENCIA_PATERNIDAD = 'licencia_paternidad'
    LICENCIA_LUTO = 'licencia_luto'
    LICENCIA_CALAMIDAD = 'licencia_calamidad'
    LICENCIA_NO_REMUNERADA = 'licencia_no_remunerada'
    LICENCIA_REMUNERADA = 'licencia_remunerada'
    
    # Otros ausentismos
    VACACIONES = 'vacaciones'
    VACACIONES_COMPENSADAS = 'vacaciones_compensadas'
    PERMISO = 'permiso'
    SUSPENSION = 'suspension'
    HUELGA = 'huelga'
    
    # ====== 3. DEVENGOS Y PAGOS ADICIONALES ======
    # Trabajo suplementario
    HORAS_EXTRAS = 'horas_extras'
    RECARGO_NOCTURNO = 'recargo_nocturno'
    RECARGO_DOMINICAL = 'recargo_dominical'
    RECARGO_FESTIVO = 'recargo_festivo'
    
    # Primas y bonificaciones
    COMISION = 'comision'
    BONIFICACION = 'bonificacion'
    PRIMA_TECNICA = 'prima_tecnica'
    BONIFICACION_SERVICIOS = 'bonificacion_servicios'
    PUNTOS_SALARIALES = 'puntos_salariales'
    VIATICOS = 'viaticos'
    AUXILIO_CONECTIVIDAD = 'auxilio_conectividad'
    AUXILIO_ALIMENTACION = 'auxilio_alimentacion'
    OTROS_DEVENGADOS = 'otros_devengados'
    
    # ====== 4. DEDUCCIONES Y DESCUENTOS ======
    # Seguridad social (cambios)
    CAMBIO_EPS = 'cambio_eps'
    CAMBIO_AFP = 'cambio_afp'
    CAMBIO_CESANTIAS = 'cambio_cesantias'
    
    # Embargos
    EMBARGO_ALIMENTOS = 'embargo_alimentos'
    EMBARGO_CIVIL = 'embargo_civil'
    EMBARGO_COOPERATIVA = 'embargo_cooperativa'
    
    # Libranzas y créditos
    LIBRANZA = 'libranza'
    LIBRANZA_VIVIENDA = 'libranza_vivienda'
    LIBRANZA_EDUCACION = 'libranza_educacion'
    LIBRANZA_COOPERATIVA = 'libranza_cooperativa'
    LIBRANZA_VEHICULO = 'libranza_vehiculo'
    LIBRANZA_LIBRE_INVERSION = 'libranza_libre_inversion'
    PRESTAMO_EMPRESA = 'prestamo_empresa'
    ANTICIPO = 'anticipo'
    DEUDA_EMPRESA = 'deuda_empresa'
    DESCUENTO_EDUCACION = 'descuento_educacion'
    REINTEGRO_VALORES = 'reintegro_valores'
    
    # Retención en la fuente
    DEDUCCION_VIVIENDA = 'deduccion_vivienda'
    DEDUCCION_SALUD = 'deduccion_salud'
    DEDUCCION_DEPENDIENTES = 'deduccion_dependientes'
    APORTE_VOLUNTARIO_PENSION = 'aporte_voluntario_pension'
    APORTE_AFC = 'aporte_afc'
    
    # Otros descuentos
    CUOTA_SINDICAL = 'cuota_sindical'
    SANCION_DISCIPLINARIA = 'sancion_disciplinaria'
    DESCUENTO_FONDO_EMPLEADOS = 'descuento_fondo_empleados'
    OTROS_DESCUENTOS = 'otros_descuentos'
    
    # ====== 5. DATOS ADMINISTRATIVOS ======
    CAMBIO_CUENTA_BANCARIA = 'cambio_cuenta_bancaria'
    CAMBIO_SALARIO = 'cambio_salario'
    CAMBIO_CENTRO_COSTOS = 'cambio_centro_costos'
    CAMBIO_CARGO = 'cambio_cargo'


class ClasificacionOperativa:
    """Clasificación operativa de novedades"""
    FIJA = 'fija'
    TEMPORAL = 'temporal'
    POR_CUOTAS = 'por_cuotas'


class FrecuenciaNovedad:
    """Frecuencia de aplicación para novedades fijas"""
    UNICA = 'unica'
    QUINCENAL = 'quincenal'
    MENSUAL = 'mensual'
    SEMESTRAL = 'semestral'
    ANUAL = 'anual'


class EstadoNovedad:
    """Estado de la novedad"""
    PENDIENTE = 'pendiente'
    ACTIVA = 'activa'
    PAUSADA = 'pausada'
    TERMINADA = 'terminada'
    CANCELADA = 'cancelada'
    RECHAZADA = 'rechazada'


class CategoriaNovedad:
    """Categoría principal de la novedad"""
    VINCULACION = 'vinculacion'
    AUSENTISMO = 'ausentismo'
    DEVENGO = 'devengo'
    DEDUCCION = 'deduccion'
    ADMINISTRATIVO = 'administrativo'


class TipoHoraExtra:
    """Tipos de hora extra"""
    HED = 'HED'    # Hora Extra Diurna (25%)
    HEN = 'HEN'    # Hora Extra Nocturna (75%)
    HEDD = 'HEDD'  # Hora Extra Dominical/Festivo Diurna (100%)
    HEDN = 'HEDN'  # Hora Extra Dominical/Festivo Nocturna (150%)
    RN = 'RN'      # Recargo Nocturno (35%)
    RDF = 'RDF'    # Recargo Dominical/Festivo (75%)


# Porcentajes legales de horas extras y recargos (Colombia 2025)
PORCENTAJES_EXTRAS = {
    'HED': Decimal('1.25'),   # 25% adicional
    'HEN': Decimal('1.75'),   # 75% adicional
    'HEDD': Decimal('2.00'),  # 100% adicional
    'HEDN': Decimal('2.50'),  # 150% adicional
    'RN': Decimal('0.35'),    # 35% adicional (no multiplica, suma)
    'RDF': Decimal('1.75'),   # 75% adicional
}


# =============================================================================
# TOPES LEGALES COLOMBIA
# =============================================================================

# Topes legales para embargos (Colombia)
TOPES_EMBARGOS = {
    'ALIMENTOS_PORCENTAJE_MAX': Decimal('0.50'),
    'CIVIL_SALARIO_MINIMO_INEMBARGABLE': True,
    'CIVIL_PORCENTAJE_EXCEDENTE': Decimal('0.20'),
    'PRIORIDAD_ALIMENTOS': 1,
    'PRIORIDAD_COOPERATIVA': 2,
    'PRIORIDAD_CIVIL': 3,
}

# Topes legales para libranzas (Colombia) - Ley 1527/2012
TOPES_LIBRANZAS = {
    'PORCENTAJE_MAX_SALARIO': Decimal('0.50'),
    'DESPUES_OBLIGATORIOS': True,
    'PORCENTAJE_DEDUCCIONES_OBLIGATORIAS': Decimal('0.08'),
}

# Tipos de libranzas que se suman para validar el tope del 50%
TIPOS_LIBRANZAS = [
    'libranza',
    'libranza_vivienda',
    'libranza_educacion',
    'libranza_cooperativa',
    'libranza_vehiculo',
    'libranza_libre_inversion',
    'LIB',
    'LIB_VIV',
    'LIB_EDU',
    'LIB_COO',
    'LIB_VEH',
    'LIB_LIB',
]

# Tipos de préstamos y deudas con la empresa (NO cuentan para el tope de libranzas)
TIPOS_PRESTAMOS_EMPRESA = [
    'prestamo_empresa',
    'anticipo',
    'deuda_empresa',
    'reintegro_valores',
    'PRE',
    'ANT',
    'DEU',
    'REI',
]

# Tipos de descuentos educativos
TIPOS_DESCUENTOS_EDUCACION = [
    'descuento_educacion',
    'libranza_educacion',
    'EDU',
    'LIB_EDU',
]


def es_prestamo_empresa(tipo_novedad: str) -> bool:
    """Verifica si un tipo es préstamo de empresa (no cuenta para tope libranzas)"""
    return tipo_novedad in TIPOS_PRESTAMOS_EMPRESA


def es_descuento_educacion(tipo_novedad: str) -> bool:
    """Verifica si un tipo es descuento educativo"""
    return tipo_novedad in TIPOS_DESCUENTOS_EDUCACION


def es_libranza(tipo_novedad: str) -> bool:
    """Verifica si un tipo de novedad es una libranza"""
    return tipo_novedad in TIPOS_LIBRANZAS


def calcular_salario_neto_para_libranzas(
    salario_base: Decimal,
    total_devengado: Decimal,
    deducciones_obligatorias: Decimal | None = None
) -> Decimal:
    """
    Calcula el salario neto disponible para libranzas
    
    Args:
        salario_base: Salario base mensual
        total_devengado: Total devengado del período
        deducciones_obligatorias: Salud + Pensión + FSP (opcional)
    
    Returns:
        Salario neto después de deducciones obligatorias
    """
    if deducciones_obligatorias is None:
        deducciones_obligatorias = total_devengado * TOPES_LIBRANZAS['PORCENTAJE_DEDUCCIONES_OBLIGATORIAS']
    
    return total_devengado - deducciones_obligatorias


def validar_tope_libranzas(
    libranzas_actuales: Decimal,
    nueva_libranza: Decimal,
    salario_neto: Decimal
) -> dict[str, Any]:
    """
    Valida si un nuevo descuento por libranza excede el tope legal
    
    Args:
        libranzas_actuales: Valor total de libranzas ya activas
        nueva_libranza: Valor de la nueva libranza a agregar
        salario_neto: Salario neto después de deducciones obligatorias
    
    Returns:
        Resultado de la validación
    """
    tope_maximo = salario_neto * TOPES_LIBRANZAS['PORCENTAJE_MAX_SALARIO']
    total_con_nueva = libranzas_actuales + nueva_libranza
    excedente = max(Decimal('0'), total_con_nueva - tope_maximo)
    
    es_valido = total_con_nueva <= tope_maximo
    
    if es_valido:
        porcentaje = (total_con_nueva / salario_neto * 100).quantize(Decimal('0.1'))
        mensaje = f"Libranzas dentro del límite legal ({porcentaje}% del salario neto)"
    else:
        mensaje = (
            f"Las libranzas totales (${total_con_nueva:,.0f}) exceden el 50% del "
            f"salario neto (${tope_maximo:,.0f}). Excedente: ${excedente:,.0f}"
        )
    
    return {
        'es_valido': es_valido,
        'mensaje': mensaje,
        'tope_maximo': tope_maximo,
        'total_con_nueva': total_con_nueva,
        'excedente': excedente,
    }


# Días de licencias legales (Colombia)
DIAS_LICENCIAS_LEGALES = {
    'MATERNIDAD': 126,
    'PATERNIDAD': 14,
    'LUTO': 5,
    'CALAMIDAD_MINIMO': 1,
}

# Licencias REMUNERADAS que NO suspenden el salario ni los auxilios
LICENCIAS_REMUNERADAS_COMPLETAS = [
    'licencia_luto',
    'licencia_calamidad',
    'licencia_remunerada',
    'permiso',
]


def es_licencia_remunerada_completa(tipo_novedad: str) -> bool:
    """
    Verifica si una licencia es completamente remunerada
    (mantiene salario, auxilio de transporte y subsidio de alimentación)
    """
    return tipo_novedad in LICENCIAS_REMUNERADAS_COMPLETAS


# Reglas de suspensión de auxilios durante licencias
REGLAS_AUXILIOS_EN_LICENCIAS = {
    'LICENCIAS_SUSPENDEN_TRANSPORTE': [
        'licencia_maternidad',
        'licencia_paternidad',
        'licencia_no_remunerada',
        'suspension',
        'vacaciones',
        'incapacidad_eg',
        'incapacidad_at',
        'incapacidad_el',
        'huelga',
    ],
    'LICENCIAS_MANTIENEN_TRANSPORTE': [
        'licencia_luto',
        'licencia_calamidad',
        'licencia_remunerada',
        'permiso',
    ],
    'LICENCIAS_MANTIENEN_ALIMENTACION': [
        'licencia_maternidad',
        'licencia_paternidad',
        'licencia_luto',
        'licencia_calamidad',
        'licencia_remunerada',
        'vacaciones',
        'permiso',
    ],
    'LICENCIAS_SUSPENDEN_ALIMENTACION': [
        'licencia_no_remunerada',
        'suspension',
        'incapacidad_eg',
        'incapacidad_at',
        'incapacidad_el',
        'huelga',
    ],
}


# Prioridad de embargos
PRIORIDAD_EMBARGOS = {
    'ALIMENTOS': 1,
    'COOPERATIVA': 2,
    'CIVIL': 3,
}


def calcular_embargo_efectivo(
    salario_neto: Decimal,
    smlmv: Decimal,
    tipo_embargo: str,
    valor_solicitado: Decimal,
    embargos_anteriores: Decimal = Decimal('0')
) -> dict[str, Any]:
    """
    Calcula el embargo aplicable según tipo y prioridad
    
    Args:
        salario_neto: Salario neto después de deducciones obligatorias
        smlmv: Salario mínimo legal mensual vigente
        tipo_embargo: Tipo de embargo (alimentos, cooperativa, civil)
        valor_solicitado: Valor del embargo solicitado
        embargos_anteriores: Total de embargos de mayor prioridad ya aplicados
    
    Returns:
        Valor efectivo a descontar y motivo
    """
    salario_disponible = salario_neto - embargos_anteriores
    
    if tipo_embargo == 'alimentos':
        tope_alimentos = salario_neto * Decimal('0.50')
        valor_efectivo = min(valor_solicitado, tope_alimentos - embargos_anteriores)
        
        if valor_efectivo <= 0:
            return {'valor': Decimal('0'), 'motivo': 'Embargos anteriores ya alcanzan el tope de 50%'}
        
        motivo = 'Aplicado completo'
        if valor_efectivo < valor_solicitado:
            motivo = f"Limitado al 50% del salario neto (${tope_alimentos:,.0f})"
        
        return {'valor': max(Decimal('0'), valor_efectivo), 'motivo': motivo}
    
    # Para embargo civil o cooperativa
    excedente_sobre_smlmv = max(Decimal('0'), salario_disponible - smlmv)
    
    if excedente_sobre_smlmv <= 0:
        return {'valor': Decimal('0'), 'motivo': 'Salario disponible no excede el SMLMV (inembargable)'}
    
    tope_excedente = excedente_sobre_smlmv * Decimal('0.20')
    valor_efectivo = min(valor_solicitado, tope_excedente)
    
    motivo = 'Aplicado completo'
    if valor_efectivo < valor_solicitado:
        motivo = f"Limitado al 20% del excedente sobre SMLMV (${tope_excedente:,.0f})"
    
    return {'valor': max(Decimal('0'), valor_efectivo), 'motivo': motivo}


def licencia_suspende_transporte(tipo_novedad: str) -> bool:
    """Verifica si una licencia suspende el auxilio de transporte"""
    return tipo_novedad in REGLAS_AUXILIOS_EN_LICENCIAS['LICENCIAS_SUSPENDEN_TRANSPORTE']


def licencia_suspende_alimentacion(tipo_novedad: str) -> bool:
    """Verifica si una licencia suspende el subsidio de alimentación"""
    return tipo_novedad in REGLAS_AUXILIOS_EN_LICENCIAS['LICENCIAS_SUSPENDEN_ALIMENTACION']


def licencia_mantiene_alimentacion(tipo_novedad: str) -> bool:
    """Verifica si una licencia mantiene el subsidio de alimentación"""
    return tipo_novedad in REGLAS_AUXILIOS_EN_LICENCIAS['LICENCIAS_MANTIENEN_ALIMENTACION']


# Reglas de incapacidades (Colombia)
REGLAS_INCAPACIDADES = {
    'EG': {
        'dias_empleador': 2,
        'porcentaje_pago': Decimal('0.6667'),
        'dias_max_eps': 180,
        'dias_max_fondo_pension': 360,
    },
    'AT_EL': {
        'dias_empleador': 0,
        'porcentaje_pago': Decimal('1.0'),
        'dias_max_arl': 180,
        'prorroga_maxima': 360,
    },
}


# =============================================================================
# CONFIGURACIÓN POR TIPO DE NOVEDAD
# =============================================================================

CONFIGURACION_TIPOS_NOVEDAD: dict[str, dict[str, Any]] = {
    # === VINCULACIÓN ===
    TipoNovedad.INGRESO: {
        'categoria': CategoriaNovedad.VINCULACION,
        'nombre': 'Ingreso',
        'requiere_fechas': True,
        'requiere_documento': True,
        'afecta_ibc_por_defecto': False,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.RETIRO: {
        'categoria': CategoriaNovedad.VINCULACION,
        'nombre': 'Retiro',
        'requiere_fechas': True,
        'requiere_documento': True,
        'requiere_aprobacion': True,
        'afecta_ibc_por_defecto': False,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    
    # === INCAPACIDADES ===
    TipoNovedad.INCAPACIDAD_EG: {
        'categoria': CategoriaNovedad.AUSENTISMO,
        'nombre': 'Incapacidad Enfermedad General',
        'requiere_fechas': True,
        'requiere_cantidad': True,
        'requiere_documento': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.INCAPACIDAD_AT: {
        'categoria': CategoriaNovedad.AUSENTISMO,
        'nombre': 'Incapacidad Accidente de Trabajo',
        'requiere_fechas': True,
        'requiere_cantidad': True,
        'requiere_documento': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.INCAPACIDAD_EL: {
        'categoria': CategoriaNovedad.AUSENTISMO,
        'nombre': 'Incapacidad Enfermedad Laboral',
        'requiere_fechas': True,
        'requiere_cantidad': True,
        'requiere_documento': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    
    # === LICENCIAS ===
    TipoNovedad.LICENCIA_MATERNIDAD: {
        'categoria': CategoriaNovedad.AUSENTISMO,
        'nombre': 'Licencia de Maternidad',
        'requiere_fechas': True,
        'requiere_cantidad': True,
        'requiere_documento': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.LICENCIA_PATERNIDAD: {
        'categoria': CategoriaNovedad.AUSENTISMO,
        'nombre': 'Licencia de Paternidad',
        'requiere_fechas': True,
        'requiere_cantidad': True,
        'requiere_documento': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.LICENCIA_LUTO: {
        'categoria': CategoriaNovedad.AUSENTISMO,
        'nombre': 'Licencia por Luto',
        'requiere_fechas': True,
        'requiere_cantidad': True,
        'requiere_documento': True,
        'afecta_ibc_por_defecto': False,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.LICENCIA_CALAMIDAD: {
        'categoria': CategoriaNovedad.AUSENTISMO,
        'nombre': 'Licencia por Calamidad Doméstica',
        'requiere_fechas': True,
        'requiere_documento': True,
        'afecta_ibc_por_defecto': False,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.LICENCIA_NO_REMUNERADA: {
        'categoria': CategoriaNovedad.AUSENTISMO,
        'nombre': 'Licencia No Remunerada',
        'requiere_fechas': True,
        'requiere_aprobacion': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.LICENCIA_REMUNERADA: {
        'categoria': CategoriaNovedad.AUSENTISMO,
        'nombre': 'Licencia Remunerada',
        'requiere_fechas': True,
        'requiere_aprobacion': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    
    # === VACACIONES ===
    TipoNovedad.VACACIONES: {
        'categoria': CategoriaNovedad.AUSENTISMO,
        'nombre': 'Vacaciones',
        'requiere_fechas': True,
        'requiere_cantidad': True,
        'requiere_aprobacion': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.VACACIONES_COMPENSADAS: {
        'categoria': CategoriaNovedad.AUSENTISMO,
        'nombre': 'Vacaciones Compensadas en Dinero',
        'requiere_valor': True,
        'requiere_cantidad': True,
        'requiere_aprobacion': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    
    # === HORAS EXTRAS ===
    TipoNovedad.HORAS_EXTRAS: {
        'categoria': CategoriaNovedad.DEVENGO,
        'nombre': 'Horas Extras',
        'requiere_cantidad': True,
        'requiere_valor': False,
        'es_salarial_por_defecto': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.RECARGO_NOCTURNO: {
        'categoria': CategoriaNovedad.DEVENGO,
        'nombre': 'Recargo Nocturno',
        'requiere_cantidad': True,
        'es_salarial_por_defecto': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    
    # === DEVENGOS ===
    TipoNovedad.COMISION: {
        'categoria': CategoriaNovedad.DEVENGO,
        'nombre': 'Comisión',
        'requiere_valor': True,
        'es_salarial_por_defecto': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.BONIFICACION: {
        'categoria': CategoriaNovedad.DEVENGO,
        'nombre': 'Bonificación',
        'requiere_valor': True,
        'es_salarial_por_defecto': False,
        'afecta_ibc_por_defecto': False,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.PRIMA_TECNICA: {
        'categoria': CategoriaNovedad.DEVENGO,
        'nombre': 'Prima Técnica',
        'requiere_valor': True,
        'es_salarial_por_defecto': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.FIJA,
    },
    TipoNovedad.BONIFICACION_SERVICIOS: {
        'categoria': CategoriaNovedad.DEVENGO,
        'nombre': 'Bonificación por Servicios Prestados',
        'requiere_valor': True,
        'es_salarial_por_defecto': True,
        'afecta_ibc_por_defecto': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.FIJA,
    },
    TipoNovedad.VIATICOS: {
        'categoria': CategoriaNovedad.DEVENGO,
        'nombre': 'Viáticos',
        'requiere_valor': True,
        'requiere_fechas': True,
        'es_salarial_por_defecto': False,
        'afecta_ibc_por_defecto': False,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    
    # === EMBARGOS ===
    TipoNovedad.EMBARGO_ALIMENTOS: {
        'categoria': CategoriaNovedad.DEDUCCION,
        'nombre': 'Embargo por Alimentos',
        'requiere_valor': True,
        'requiere_documento': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.FIJA,
    },
    TipoNovedad.EMBARGO_CIVIL: {
        'categoria': CategoriaNovedad.DEDUCCION,
        'nombre': 'Embargo Civil',
        'requiere_valor': True,
        'requiere_documento': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.FIJA,
    },
    TipoNovedad.EMBARGO_COOPERATIVA: {
        'categoria': CategoriaNovedad.DEDUCCION,
        'nombre': 'Embargo Cooperativa',
        'requiere_valor': True,
        'requiere_documento': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.FIJA,
    },
    
    # === LIBRANZAS ===
    TipoNovedad.LIBRANZA: {
        'categoria': CategoriaNovedad.DEDUCCION,
        'nombre': 'Libranza',
        'requiere_valor': True,
        'requiere_documento': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.POR_CUOTAS,
    },
    TipoNovedad.PRESTAMO_EMPRESA: {
        'categoria': CategoriaNovedad.DEDUCCION,
        'nombre': 'Préstamo de Empresa',
        'requiere_valor': True,
        'requiere_aprobacion': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.POR_CUOTAS,
    },
    TipoNovedad.ANTICIPO: {
        'categoria': CategoriaNovedad.DEDUCCION,
        'nombre': 'Anticipo de Salario',
        'requiere_valor': True,
        'requiere_aprobacion': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    
    # === OTROS ===
    TipoNovedad.CUOTA_SINDICAL: {
        'categoria': CategoriaNovedad.DEDUCCION,
        'nombre': 'Cuota Sindical',
        'requiere_valor': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.FIJA,
    },
    TipoNovedad.SANCION_DISCIPLINARIA: {
        'categoria': CategoriaNovedad.DEDUCCION,
        'nombre': 'Sanción Disciplinaria',
        'requiere_valor': True,
        'requiere_documento': True,
        'requiere_aprobacion': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.DESCUENTO_FONDO_EMPLEADOS: {
        'categoria': CategoriaNovedad.DEDUCCION,
        'nombre': 'Descuento Fondo de Empleados',
        'requiere_valor': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.FIJA,
    },
    TipoNovedad.OTROS_DESCUENTOS: {
        'categoria': CategoriaNovedad.DEDUCCION,
        'nombre': 'Otros Descuentos',
        'requiere_valor': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    
    # === ADMINISTRATIVO ===
    TipoNovedad.CAMBIO_EPS: {
        'categoria': CategoriaNovedad.ADMINISTRATIVO,
        'nombre': 'Cambio de EPS',
        'requiere_fechas': True,
        'requiere_documento': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.CAMBIO_AFP: {
        'categoria': CategoriaNovedad.ADMINISTRATIVO,
        'nombre': 'Cambio de Fondo de Pensiones',
        'requiere_fechas': True,
        'requiere_documento': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
    TipoNovedad.CAMBIO_SALARIO: {
        'categoria': CategoriaNovedad.ADMINISTRATIVO,
        'nombre': 'Cambio de Salario',
        'requiere_fechas': True,
        'requiere_valor': True,
        'requiere_documento': True,
        'clasificacion_operativa_por_defecto': ClasificacionOperativa.TEMPORAL,
    },
}
