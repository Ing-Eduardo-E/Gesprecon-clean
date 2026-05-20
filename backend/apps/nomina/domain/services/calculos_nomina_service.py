"""
CÁLCULOS DE NÓMINA COLOMBIANA - SECTOR PÚBLICO
Sistema de Gestión de Nómina para Entidades Públicas

⚠️ IMPORTANTE: Este módulo implementa la normatividad del SECTOR PÚBLICO colombiano
(Personerías, Alcaldías, Concejos Municipales, Gobernaciones, etc.)

Características específicas del sector público:
- ICBF y SENA NO están exonerados (Ley 1607/2012 no aplica a entidades públicas)
- Aportes adicionales: ESAP (0.5%) y Ministerio de Educación (1%)
- Redondeo PILA/ASOPAGOS: Al múltiplo de 100 superior
- Bonificación por servicios: 50% (≤2 SMLMV) o 35% (>2 SMLMV) según Decreto 473/2022

Replicado de: temp_nomina_repo/shared/calculosNomina.ts
"""
import math
from decimal import Decimal
from typing import Any, Literal, TypedDict

from ..constants.nomina_constants import (
    DIAS_ANIO,
    DIAS_MES,
    HORAS_MES,
    PORCENTAJES_ARL,
    PORCENTAJES_SEGURIDAD_SOCIAL,
    PRESTACIONES,
    RECARGOS,
    SALARIO_INTEGRAL,
    TABLA_RETENCION_FUENTE,
    TIPOS_SUSPENDEN_TRANSPORTE,
)

# ============================================
# TIPOS DE DATOS
# ============================================

class DevengadosResult(TypedDict):
    """Resultado del cálculo de devengados"""
    salario_basico: int
    auxilio_transporte: int
    horas_extras_diurnas: int
    horas_extras_nocturnas: int
    horas_extras_dominicales_diurnas: int
    horas_extras_dominicales_nocturnas: int
    recargo_nocturno: int
    recargo_dominical_festivo: int
    comisiones: int
    bonificaciones: int
    viaticos_no_constitutivos: int
    incapacidad_enfermedad_general: int
    incapacidad_accidente_trabajo: int
    incapacidad_enfermedad_laboral: int
    licencia_maternidad: int
    licencia_paternidad: int
    licencia_calamidad: int
    vacaciones_compensadas: int
    prima_tecnica: int
    bonificacion_servicios: int
    puntos_salariales: int
    auxilio_conectividad: int
    auxilio_alimentacion: int
    dias_sin_auxilio_transporte: int
    total: int


class DeduccionesResult(TypedDict):
    """Resultado del cálculo de deducciones"""
    ibc: int
    salud: int
    pension: int
    fsp: int
    fsp_adicional: int
    retencion_fuente: int
    libranzas: int
    embargos: int
    embargo_alimentos: int
    embargo_cooperativa: int
    embargo_civil: int
    prestamos_empresa: int
    otros_descuentos: int
    afc: int
    avp: int
    sindicato: int
    fondo_empleados: int
    deduccion_vivienda: int
    deduccion_salud: int
    deduccion_dependientes: int
    sancion_disciplinaria: int
    total_deducciones: int


class FSPResult(TypedDict):
    """Resultado del cálculo del FSP"""
    fsp: int
    fsp_adicional: int


class AportesPatronalesResult(TypedDict):
    """Resultado de aportes patronales"""
    salud_empleador: int
    pension_empleador: int
    arl: int
    caja_compensacion: int
    icbf: int
    sena: int
    esap: int
    ministerio_educacion: int
    total: int


class ProvisionesMensualesResult(TypedDict):
    """Resultado de provisiones mensuales"""
    cesantias: int
    intereses_cesantias: int
    prima: int
    vacaciones: int
    prima_navidad: int
    prima_vacaciones: int
    bonificacion_servicios: int
    bonificacion_recreacion: int
    total: int


class EmbargoResult(TypedDict):
    """Resultado del cálculo de embargo"""
    valor: int
    excede_limite: bool
    limite_legal: int


# ============================================
# FUNCIONES DE CÁLCULO BÁSICAS
# ============================================

def calcular_valor_hora(salario_base: int) -> int:
    """
    Calcula el valor de la hora de trabajo.
    
    Args:
        salario_base: Salario base mensual del empleado
        
    Returns:
        Valor de la hora de trabajo redondeado
    """
    return round(salario_base / HORAS_MES)


def calcular_salario_basico(salario_base: int, dias_trabajados: int) -> int:
    """
    Calcula el salario básico proporcional según días trabajados.
    
    Args:
        salario_base: Salario base mensual
        dias_trabajados: Días efectivamente trabajados en el período
        
    Returns:
        Salario proporcional redondeado
    """
    return round((salario_base * dias_trabajados) / DIAS_MES)


def calcular_auxilio_transporte(
    salario_base: int,
    dias_trabajados: int,
    auxilio_transporte: int,
    smlmv: int,
    dias_sin_auxilio: int = 0
) -> int:
    """
    Calcula el auxilio de transporte proporcional.
    
    El auxilio de transporte se suspende durante:
    - Licencias de maternidad/paternidad (el empleado no se desplaza)
    - Incapacidades (el empleado no se desplaza)
    - Vacaciones (el empleado no se desplaza)
    - Licencias no remuneradas
    - Suspensiones del contrato
    
    Args:
        salario_base: Salario base del empleado
        dias_trabajados: Días trabajados en el período
        auxilio_transporte: Valor del auxilio de transporte (viene de ParametroNomina)
        smlmv: Salario mínimo legal mensual vigente (viene de ParametroNomina)
        dias_sin_auxilio: Días sin derecho a auxilio (licencias, incapacidades, vacaciones)
        
    Returns:
        Valor del auxilio de transporte proporcional
        
    See Also:
        Código Sustantivo del Trabajo Art. 130
    """
    # Solo aplica si el salario es hasta 2 SMLMV (ratio legal permanente)
    if salario_base > smlmv * PRESTACIONES.AUXILIO_TRANSPORTE_TOPE_SMLMV:
        return 0
    
    # Calcular días efectivos con derecho a auxilio
    dias_con_auxilio = max(0, dias_trabajados - dias_sin_auxilio)
    
    return round((auxilio_transporte * dias_con_auxilio) / DIAS_MES)


# ============================================
# FUNCIONES DE HORAS EXTRAS Y RECARGOS
# ============================================

def calcular_horas_extras_diurnas(salario_base: int, cantidad_horas: float) -> int:
    """Calcula el valor de horas extras diurnas (25% adicional)"""
    valor_hora = calcular_valor_hora(salario_base)
    return round(valor_hora * float(RECARGOS.HORA_EXTRA_DIURNA) * cantidad_horas)


def calcular_horas_extras_nocturnas(salario_base: int, cantidad_horas: float) -> int:
    """Calcula el valor de horas extras nocturnas (75% adicional)"""
    valor_hora = calcular_valor_hora(salario_base)
    return round(valor_hora * float(RECARGOS.HORA_EXTRA_NOCTURNA) * cantidad_horas)


def calcular_horas_extras_dominicales_diurnas(salario_base: int, cantidad_horas: float) -> int:
    """Calcula el valor de horas extras dominicales diurnas (100% adicional)"""
    valor_hora = calcular_valor_hora(salario_base)
    return round(valor_hora * float(RECARGOS.HORA_EXTRA_DOMINICAL_DIURNA) * cantidad_horas)


def calcular_horas_extras_dominicales_nocturnas(salario_base: int, cantidad_horas: float) -> int:
    """Calcula el valor de horas extras dominicales nocturnas (150% adicional)"""
    valor_hora = calcular_valor_hora(salario_base)
    return round(valor_hora * float(RECARGOS.HORA_EXTRA_DOMINICAL_NOCTURNA) * cantidad_horas)


def calcular_recargo_nocturno(salario_base: int, cantidad_horas: float) -> int:
    """Calcula el recargo nocturno (35%)"""
    valor_hora = calcular_valor_hora(salario_base)
    return round(valor_hora * float(RECARGOS.RECARGO_NOCTURNO) * cantidad_horas)


def calcular_recargo_dominical_festivo(salario_base: int, cantidad_horas: float) -> int:
    """Calcula el recargo dominical/festivo (75%)"""
    valor_hora = calcular_valor_hora(salario_base)
    return round(valor_hora * float(RECARGOS.RECARGO_DOMINICAL_FESTIVO) * cantidad_horas)


# ============================================
# FUNCIONES DE INCAPACIDAD
# ============================================

def calcular_incapacidad_enfermedad_general(salario_base: int, dias: int) -> int:
    """
    Calcula la incapacidad por enfermedad general.
    
    Los primeros 2 días los paga el empleador al 100%
    Del día 3 en adelante la EPS paga el 66.67%
    """
    if dias <= 2:
        return round((salario_base / DIAS_MES) * dias)
    return round((salario_base / DIAS_MES) * 0.6667 * dias)


# ============================================
# FUNCIONES DE IBC Y SEGURIDAD SOCIAL
# ============================================

def calcular_ibc(
    salario_base: int,
    horas_extras: int = 0,
    comisiones: int = 0,
    bonificaciones: int = 0,
    pagos_no_salariales: int = 0,
    smlmv: int = 0
) -> int:
    """
    Calcula el IBC (Ingreso Base de Cotización).
    
    Implementa correctamente la Ley 1393 de 2010:
    - El IBC incluye: salario base + horas extras + comisiones + exceso de pagos no salariales (si > 40%)
    - El IBC NO incluye: auxilio de transporte (hasta 2 SMLMV), viáticos no constitutivos
    
    Args:
        salario_base: Salario base del empleado
        horas_extras: Total de horas extras del período
        comisiones: Total de comisiones del período
        bonificaciones: Total de bonificaciones salariales
        pagos_no_salariales: Total de pagos no constitutivos de salario
        smlmv: Salario mínimo legal mensual vigente (viene de ParametroNomina)
        
    Returns:
        IBC calculado y limitado a topes legales
    """
    # Base inicial del IBC (siempre constitutivos de salario)
    ibc = salario_base + horas_extras + comisiones + bonificaciones

    # Aplicar Ley 1393 de 2010 - Artículo 30
    # Si los pagos no salariales exceden 40% de la remuneración total, el exceso entra al IBC
    if pagos_no_salariales > 0:
        total_remuneracion = ibc + pagos_no_salariales
        tope_sesenta_porciento = total_remuneracion * 0.40

        if pagos_no_salariales > tope_sesenta_porciento:
            exceso_no_salarial = pagos_no_salariales - tope_sesenta_porciento
            ibc += exceso_no_salarial

    # Aplicar topes usando los ratios legales permanentes (25 / 1 SMLMV)
    if smlmv > 0:
        tope_minimo = smlmv * PRESTACIONES.TOPE_MINIMO_IBC_SMLMV
        tope_maximo = smlmv * PRESTACIONES.TOPE_MAXIMO_IBC_SMLMV

        if ibc < tope_minimo:
            ibc = tope_minimo
        elif ibc > tope_maximo:
            ibc = tope_maximo

    return int(ibc)


def redondear_a_pila(valor: float) -> int:
    """
    Redondea un valor al múltiplo de 100 más cercano HACIA ARRIBA (Regla PILA/ASOPAGOS).
    
    Ejemplo: 1,004,703.36 -> 1,004,800
    """
    return int(math.ceil(valor / 100) * 100)


def calcular_salud_empleado(ibc: int, tasa: float | None = None) -> int:
    """Calcula la deducción de salud del empleado (4% legal).
    
    Args:
        ibc: Ingreso Base de Cotización.
        tasa: Tasa a aplicar (decimal, ej: 0.04). Si es None usa la constante legal.
    """
    t = tasa if tasa is not None else float(PORCENTAJES_SEGURIDAD_SOCIAL.SALUD_EMPLEADO)
    return redondear_a_pila(ibc * t)


def calcular_pension_empleado(ibc: int, tasa: float | None = None) -> int:
    """Calcula la deducción de pensión del empleado (4% legal).
    
    Args:
        ibc: Ingreso Base de Cotización.
        tasa: Tasa a aplicar (decimal, ej: 0.04). Si es None usa la constante legal.
    """
    t = tasa if tasa is not None else float(PORCENTAJES_SEGURIDAD_SOCIAL.PENSION_EMPLEADO)
    return redondear_a_pila(ibc * t)


def calcular_fsp(
    salario_base: int,
    smlmv: int
) -> FSPResult:
    """
    Calcula el Fondo de Solidaridad Pensional (FSP).
    
    - FSP básico: 1% si salario > 4 SMLMV
    - FSP adicional escalonado si salario > 16 SMLMV
    
    Args:
        salario_base: Salario base del empleado
        smlmv: Salario mínimo legal mensual vigente
        
    Returns:
        Diccionario con fsp y fsp_adicional
    """
    salario_en_smlmv = salario_base / smlmv

    fsp = 0
    fsp_adicional = 0

    # FSP básico: 1% si salario > 4 SMLMV
    if salario_en_smlmv > PORCENTAJES_SEGURIDAD_SOCIAL.FSP_TOPE_SMLMV:
        fsp = redondear_a_pila(salario_base * float(PORCENTAJES_SEGURIDAD_SOCIAL.FSP))

    # FSP adicional escalonado si salario > 16 SMLMV
    if salario_en_smlmv > PORCENTAJES_SEGURIDAD_SOCIAL.FSP_ADICIONAL_TOPE_SMLMV:
        if 16 <= salario_en_smlmv < 17:
            fsp_adicional = redondear_a_pila(salario_base * 0.002)  # 0.2%
        elif 17 <= salario_en_smlmv < 18:
            fsp_adicional = redondear_a_pila(salario_base * 0.004)  # 0.4%
        elif 18 <= salario_en_smlmv < 19:
            fsp_adicional = redondear_a_pila(salario_base * 0.006)  # 0.6%
        elif 19 <= salario_en_smlmv < 20:
            fsp_adicional = redondear_a_pila(salario_base * 0.008)  # 0.8%
        elif salario_en_smlmv >= 20:
            fsp_adicional = redondear_a_pila(salario_base * 0.01)   # 1.0%

    return {'fsp': fsp, 'fsp_adicional': fsp_adicional}


# ============================================
# FUNCIÓN DE RETENCIÓN EN LA FUENTE
# ============================================

def calcular_retencion_fuente(
    total_devengado: int,
    deducciones_permitidas: int = 0,
    uvt: int = 0
) -> int:
    """
    Calcula la retención en la fuente según tabla.
    
    Procedimiento 1 del Estatuto Tributario Art. 383
    
    Args:
        total_devengado: Total devengado del empleado
        deducciones_permitidas: Deducciones que reducen la base gravable
        uvt: Unidad de Valor Tributario vigente (viene de ParametroNomina)
        
    Returns:
        Valor de la retención en la fuente
    """
    if uvt <= 0:
        return 0

    # 1. Ingreso Neto (INCRNGO)
    ingreso_neto = total_devengado - deducciones_permitidas

    # 2. Renta Exenta Laboral Automática (25%)
    tope_renta_exenta = 240 * uvt
    renta_exenta_25 = ingreso_neto * 0.25

    if renta_exenta_25 > tope_renta_exenta:
        renta_exenta_25 = tope_renta_exenta

    # 3. Base Gravable Definitiva
    base_gravable_depurada = ingreso_neto - renta_exenta_25

    ingreso_en_uvt = base_gravable_depurada / uvt

    # Buscar el rango correspondiente en la tabla
    retencion_en_uvt = 0

    for rango in TABLA_RETENCION_FUENTE:
        if rango.desde <= ingreso_en_uvt < rango.hasta:
            if rango.tarifa == 0:
                retencion_en_uvt = 0
            else:
                retencion_en_uvt = (ingreso_en_uvt - rango.desde) * float(rango.tarifa) + float(rango.base)
            break

    return round(retencion_en_uvt * uvt)


# ============================================
# FUNCIÓN DE APORTES PATRONALES
# ============================================

def calcular_aportes_patronales(
    ibc: int,
    clase_riesgo_arl: Literal['I', 'II', 'III', 'IV', 'V'],
    salario_base: int,
    smlmv: int = 0,
    tasas: dict[str, float] | None = None,
) -> AportesPatronalesResult:
    """
    Calcula los aportes patronales para sector público.

    ⚠️ IMPORTANTE: Entidades Públicas NO están exoneradas de ICBF y SENA
    (Ley 1607/2012 no aplica igual al sector público)

    Args:
        ibc: Ingreso Base de Cotización.
        clase_riesgo_arl: Clase de riesgo ARL (I a V).
        salario_base: Salario base del empleado.
        smlmv: Salario mínimo legal (no usado en sector público; aportes se calculan siempre).
        tasas: Dict opcional con tasas personalizadas provenientes de ``ParametroNomina``.
            Claves soportadas (todas opcionales, fallback a constantes legales si no se incluyen):
            ``tasa_salud_empleador``, ``tasa_pension_empleador``,
            ``tasa_caja_compensacion``, ``tasa_icbf``, ``tasa_sena``,
            ``tasa_esap``, ``tasa_ministerio_educacion``.

    Returns:
        Diccionario con todos los aportes patronales.
    """
    t = tasas or {}

    salud_empleador = redondear_a_pila(
        ibc * t.get('tasa_salud_empleador', float(PORCENTAJES_SEGURIDAD_SOCIAL.SALUD_EMPLEADOR))
    )
    pension_empleador = redondear_a_pila(
        ibc * t.get('tasa_pension_empleador', float(PORCENTAJES_SEGURIDAD_SOCIAL.PENSION_EMPLEADOR))
    )

    # ARL: tasa según clase de riesgo (se mantiene en PORCENTAJES_ARL por empresa)
    arl = redondear_a_pila(ibc * float(PORCENTAJES_ARL[clase_riesgo_arl]))

    caja_compensacion = redondear_a_pila(
        ibc * t.get('tasa_caja_compensacion', float(PORCENTAJES_SEGURIDAD_SOCIAL.CAJA_COMPENSACION))
    )

    # ICBF y SENA: Entidades Públicas NO están exoneradas (Ley 1607/2012 no aplica igual)
    icbf = redondear_a_pila(
        ibc * t.get('tasa_icbf', float(PORCENTAJES_SEGURIDAD_SOCIAL.ICBF))
    )
    sena = redondear_a_pila(
        ibc * t.get('tasa_sena', float(PORCENTAJES_SEGURIDAD_SOCIAL.SENA))
    )

    # ESAP y Ministerio de Educación: siempre se aplican en sector público
    esap = redondear_a_pila(
        ibc * t.get('tasa_esap', float(PORCENTAJES_SEGURIDAD_SOCIAL.ESAP))
    )
    ministerio_educacion = redondear_a_pila(
        ibc * t.get('tasa_ministerio_educacion', float(PORCENTAJES_SEGURIDAD_SOCIAL.MINISTERIO_EDUCACION))
    )

    total = salud_empleador + pension_empleador + arl + caja_compensacion + icbf + sena + esap + ministerio_educacion

    return {
        'salud_empleador': salud_empleador,
        'pension_empleador': pension_empleador,
        'arl': arl,
        'caja_compensacion': caja_compensacion,
        'icbf': icbf,
        'sena': sena,
        'esap': esap,
        'ministerio_educacion': ministerio_educacion,
        'total': total,
    }


# ============================================
# CÁLCULO DE DOCEAVAS (CASCADA) - Decreto Ley 1045/1978
# Re-exportado desde calculos_prestaciones.py (motor único)
# ============================================

from apps.nomina.domain.calculos_prestaciones import (
    calcular_doceavas_prestaciones as _calcular_doceavas_unificado,
)


def calcular_doceavas_prestaciones(
    salario_base: int,
    auxilio_transporte: int,
    otros_factores_salariales: int = 0,
    smlmv: int = 0,
    umbral_bonificacion_servicios: int = 0,
    tasas: dict[str, float] | None = None,
) -> dict[str, float]:
    """
    Wrapper int-based que delega al motor unificado Decimal.
    Mantiene la firma original para no romper callers existentes.
    """
    t = tasas or {}
    result = _calcular_doceavas_unificado(
        salario_base=Decimal(str(salario_base)),
        auxilio_transporte=Decimal(str(auxilio_transporte)),
        otros_factores_salariales=Decimal(str(otros_factores_salariales)),
        smlmv=Decimal(str(smlmv)),
        umbral_bonificacion_servicios=Decimal(str(umbral_bonificacion_servicios)),
        porcentaje_bonificacion_bajo=Decimal(str(t.get('porcentaje_bonificacion_bajo', 0.50))),
        porcentaje_bonificacion_alto=Decimal(str(t.get('porcentaje_bonificacion_alto', 0.35))),
    )
    # Convertir Decimal → float para compatibilidad con la firma int-based
    return {k: float(v) for k, v in result.items()}


# ============================================
# FUNCIÓN DE PROVISIONES MENSUALES
# ============================================

def calcular_provisiones_mensuales(
    salario_base: int,
    auxilio_transporte: int,
    tipo_salario: Literal['ordinario', 'integral'],
    smlmv: int = 0,
    umbral_bonificacion_servicios: int = 0,
    otros_factores_salariales: int = 0,
    tasas: dict[str, float] | None = None,
) -> ProvisionesMensualesResult:
    """
    Calcula las provisiones mensuales de prestaciones sociales.
    
    SECTOR PÚBLICO - Decreto Ley 1045/1978, Decreto 330/2018, Decreto 473/2022
    
    ⚠️ IMPLEMENTACIÓN CON EFECTO CASCADA DE DOCEAVAS
    Para garantizar consistencia entre provisiones mensuales y liquidación anual,
    se calculan las doceavas en orden de menor a mayor complejidad:
    
    1. Bonificación Servicios (base simple)
    2. Prima Servicios (incluye 1/12 Bonif)
    3. Prima Vacaciones (incluye 1/12 Bonif + 1/12 Prima Serv)
    4. Prima Navidad (incluye 1/12 Bonif + 1/12 Prima Serv + 1/12 Prima Vac)
    5. Cesantías (incluye TODAS las doceavas)
    6. Intereses Cesantías (12% sobre cesantías)
    
    Args:
        salario_base: Salario base del empleado
        auxilio_transporte: Auxilio de transporte (0 si gana > 2 SMLMV)
        tipo_salario: 'ordinario' o 'integral'
        otros_factores_salariales: Otros pagos que constituyen factor salarial
        
    Returns:
        Diccionario con todas las provisiones mensuales
    """
    t = tasas or {}
    _tasa_intereses_cesantias = t.get('tasa_intereses_cesantias', float(PRESTACIONES.INTERESES_CESANTIAS))
    _pct_bonificacion_bajo = t.get('porcentaje_bonificacion_bajo', 0.50)
    _pct_bonificacion_alto = t.get('porcentaje_bonificacion_alto', 0.35)

    # El salario integral NO genera cesantías, intereses ni prima
    if tipo_salario == 'integral':
        salario_para_vacaciones = salario_base * float(SALARIO_INTEGRAL.PORCENTAJE_SALARIO)
        vacaciones = round(salario_para_vacaciones / PRESTACIONES.VACACIONES_DIVISOR)

        return {
            'cesantias': 0,
            'intereses_cesantias': 0,
            'prima': 0,
            'vacaciones': vacaciones,
            'prima_navidad': 0,
            'prima_vacaciones': 0,
            'bonificacion_servicios': 0,
            'bonificacion_recreacion': 0,
            'total': vacaciones,
        }

    # Salario ordinario - Sector Público
    # Usar helper centralizado para las doceavas
    doceavas = calcular_doceavas_prestaciones(
        salario_base, auxilio_transporte, otros_factores_salariales,
        smlmv=smlmv, umbral_bonificacion_servicios=umbral_bonificacion_servicios,
        tasas=tasas,
    )
    doceava_bonificacion = doceavas['doceava_bonificacion']
    doceava_prima_servicios = doceavas['doceava_prima_servicios']
    doceava_prima_vacaciones = doceavas['doceava_prima_vacaciones']
    doceava_prima_navidad = doceavas['doceava_prima_navidad']
    factor_bonificacion = doceavas['factor_bonificacion']

    # ═══════════════════════════════════════════════════════════════════════════
    # PROVISIONES MENSUALES (doceava de cada prestación anual)
    # ═══════════════════════════════════════════════════════════════════════════

    # 1. BONIFICACIÓN SERVICIOS (Decreto 473/2022)
    base_bonificacion = salario_base + otros_factores_salariales
    bonificacion_servicios = round(base_bonificacion * factor_bonificacion / 12)

    # 2. PRIMA DE SERVICIOS (15 días/año)
    base_prima_servicios = salario_base + auxilio_transporte + otros_factores_salariales + doceava_bonificacion
    prima = round((base_prima_servicios * 15) / 30 / 12)

    # 3. PRIMA DE VACACIONES (15 días/año) - Art. 17
    base_prima_vacaciones = salario_base + auxilio_transporte + doceava_bonificacion + doceava_prima_servicios
    prima_vacaciones = round((base_prima_vacaciones * 15) / 30 / 12)

    # 4. PRIMA DE NAVIDAD (30 días/año) - Art. 33
    base_prima_navidad = (
        salario_base + auxilio_transporte + otros_factores_salariales +
        doceava_bonificacion + doceava_prima_servicios + doceava_prima_vacaciones
    )
    prima_navidad = round(base_prima_navidad / 12)

    # 5. VACACIONES (Decreto Ley 1045/1978 art. 8-31)
    vacaciones = round(salario_base / 24)

    # 6. CESANTÍAS (Decreto Ley 1045 art. 45 / Ley 50/1990)
    base_cesantias = (
        salario_base + auxilio_transporte + otros_factores_salariales +
        doceava_bonificacion + doceava_prima_servicios +
        doceava_prima_vacaciones + doceava_prima_navidad
    )
    cesantias_anual = base_cesantias
    cesantias = round(cesantias_anual / 12)

    # 7. INTERESES CESANTÍAS (Ley 50/1990 art. 99)
    intereses_cesantias = round(cesantias * _tasa_intereses_cesantias)

    # 8. BONIFICACIÓN DE RECREACIÓN (Decreto 330/2018 art. 16)
    bonificacion_recreacion_anual = (base_prima_vacaciones * 2) / 30
    bonificacion_recreacion = round(bonificacion_recreacion_anual / 12)

    total = (
        cesantias + intereses_cesantias + prima + vacaciones +
        prima_navidad + prima_vacaciones + bonificacion_servicios + bonificacion_recreacion
    )

    return {
        'cesantias': cesantias,
        'intereses_cesantias': intereses_cesantias,
        'prima': prima,
        'vacaciones': vacaciones,
        'prima_navidad': prima_navidad,
        'prima_vacaciones': prima_vacaciones,
        'bonificacion_servicios': bonificacion_servicios,
        'bonificacion_recreacion': bonificacion_recreacion,
        'total': total,
    }


# ============================================
# FUNCIONES DE PRESTACIONES INDIVIDUALES
# ============================================

def calcular_prima_servicios(
    salario_base: int,
    auxilio_transporte: int,
    dias_semestre: int
) -> int:
    """Calcula la prima de servicios semestral"""
    base_calculo = salario_base + auxilio_transporte
    return round((base_calculo * dias_semestre) / DIAS_ANIO)


def calcular_cesantias(
    salario_base: int,
    auxilio_transporte: int,
    dias_anio: int
) -> int:
    """Calcula las cesantías anuales"""
    base_calculo = salario_base + auxilio_transporte
    return round((base_calculo * dias_anio) / DIAS_ANIO)


def calcular_intereses_cesantias(
    cesantias_acumuladas: int,
    dias_anio: int
) -> int:
    """Calcula los intereses de cesantías"""
    return round((cesantias_acumuladas * dias_anio * float(PRESTACIONES.INTERESES_CESANTIAS)) / DIAS_ANIO)


def calcular_vacaciones(salario_base: int, dias_vacaciones: int) -> int:
    """Calcula el valor de las vacaciones"""
    return round((salario_base * dias_vacaciones) / DIAS_MES)


# ============================================
# FUNCIÓN DE INDEMNIZACIÓN
# ============================================

def calcular_indemnizacion(
    tipo_contrato: Literal['indefinido', 'fijo', 'obra_labor'],
    salario_base: int,
    fecha_ingreso,  # datetime
    fecha_retiro,   # datetime
    smlmv: int = 0
) -> int:
    """
    Calcula la indemnización por despido sin justa causa.
    
    Args:
        tipo_contrato: Tipo de contrato laboral
        salario_base: Salario base del empleado
        fecha_ingreso: Fecha de ingreso a la empresa
        fecha_retiro: Fecha de retiro
        smlmv: Salario mínimo legal mensual vigente
        
    Returns:
        Valor de la indemnización
    """
    dias_trabajados = (fecha_retiro - fecha_ingreso).days
    anios_trabajados = dias_trabajados // 360

    if tipo_contrato == 'fijo':
        # Contrato fijo: salarios hasta el vencimiento
        return 0

    if tipo_contrato == 'indefinido':
        salario_en_smlmv = salario_base / smlmv

        if salario_en_smlmv < 10:
            # Salario < 10 SMLMV: 30 días primer año + 20 días cada año adicional
            dias_primer_anio = 30
            dias_anios_adicionales = max(0, anios_trabajados - 1) * 20
            total_dias = dias_primer_anio + dias_anios_adicionales
            return round((salario_base / DIAS_MES) * total_dias)
        else:
            # Salario >= 10 SMLMV: 20 días primer año + 15 días cada año adicional
            dias_primer_anio = 20
            dias_anios_adicionales = max(0, anios_trabajados - 1) * 15
            total_dias = dias_primer_anio + dias_anios_adicionales
            return round((salario_base / DIAS_MES) * total_dias)

    return 0


# ============================================
# FUNCIONES DE TOTALES
# ============================================

def calcular_total_devengado(devengados: dict[str, int]) -> int:
    """Calcula el total de devengados"""
    return sum(val or 0 for val in devengados.values())


def calcular_total_deducciones(deducciones: dict[str, int]) -> int:
    """Calcula el total de deducciones"""
    return sum(val for val in deducciones.values())


def calcular_neto_pagar(total_devengado: int, total_deducciones: int) -> int:
    """Calcula el neto a pagar"""
    return total_devengado - total_deducciones


# ============================================
# FUNCIÓN AGREGADA DE DEVENGADOS
# ============================================

def calcular_devengados(
    salario_base: int,
    dias_trabajados: int,
    dias_periodo: int,
    tipo_salario: Literal['ordinario', 'integral'],
    novedades: list[dict[str, Any]],
    smlmv: int = 0,
    auxilio_transporte_param: int = 0,
    umbral_bonificacion_servicios: int = 0
) -> DevengadosResult:
    """
    Función agregada para calcular todos los devengados de un empleado.
    
    Esta función calcula automáticamente la suspensión del auxilio de transporte
    cuando el empleado tiene novedades que lo ameritan (licencias, incapacidades, vacaciones)
    
    Args:
        salario_base: Salario base del empleado
        dias_trabajados: Días trabajados en el período
        dias_periodo: Total de días del período
        tipo_salario: 'ordinario' o 'integral'
        novedades: Lista de novedades del período
        smlmv: Salario mínimo legal mensual vigente
        auxilio_transporte_param: Valor del auxilio de transporte
        
    Returns:
        Diccionario con todos los devengados calculados
    """
    # Calcular salario básico proporcional
    salario_basico = round((salario_base * dias_trabajados) / dias_periodo)

    # Calcular días sin auxilio de transporte por licencias/incapacidades/vacaciones
    dias_sin_auxilio_transporte = 0
    for novedad in novedades:
        tipo_novedad = novedad.get('tipo', '')
        dias = novedad.get('dias', 0) or 0
        
        if tipo_novedad in TIPOS_SUSPENDEN_TRANSPORTE:
            dias_sin_auxilio_transporte += dias

    # Calcular auxilio de transporte
    auxilio_transporte = calcular_auxilio_transporte(
        salario_base,
        dias_trabajados,
        auxilio_transporte_param,
        smlmv,
        dias_sin_auxilio_transporte
    )

    # Inicializar valores
    horas_extras_diurnas = 0
    horas_extras_nocturnas = 0
    horas_extras_dominicales_diurnas = 0
    horas_extras_dominicales_nocturnas = 0
    recargo_nocturno = 0
    recargo_dominical_festivo = 0
    comisiones = 0
    bonificaciones = 0
    viaticos_no_constitutivos = 0
    incapacidad_enfermedad_general = 0
    incapacidad_accidente_trabajo = 0
    incapacidad_enfermedad_laboral = 0
    licencia_maternidad = 0
    licencia_paternidad = 0
    licencia_calamidad = 0
    vacaciones_compensadas = 0
    prima_tecnica = 0
    bonificacion_servicios = 0
    puntos_salariales = 0
    auxilio_conectividad = 0
    auxilio_alimentacion = 0

    for novedad in novedades:
        tipo_novedad = novedad.get('tipo', '')
        cantidad = float(novedad.get('cantidad', 0) or 0)
        valor = float(novedad.get('valor', 0) or 0)
        dias = novedad.get('dias', 0) or 0

        # Horas extras
        if tipo_novedad in ('horas_extras_diurnas', 'HED'):
            horas_extras_diurnas += calcular_horas_extras_diurnas(salario_base, cantidad)
        elif tipo_novedad in ('horas_extras_nocturnas', 'HEN'):
            horas_extras_nocturnas += calcular_horas_extras_nocturnas(salario_base, cantidad)
        elif tipo_novedad in ('horas_extras_dominicales_diurnas', 'HEDD'):
            horas_extras_dominicales_diurnas += calcular_horas_extras_dominicales_diurnas(salario_base, cantidad)
        elif tipo_novedad in ('horas_extras_dominicales_nocturnas', 'HEDN'):
            horas_extras_dominicales_nocturnas += calcular_horas_extras_dominicales_nocturnas(salario_base, cantidad)

        # Recargos
        elif tipo_novedad in ('recargo_nocturno', 'RN'):
            recargo_nocturno += calcular_recargo_nocturno(salario_base, cantidad)
        elif tipo_novedad in ('recargo_dominical_festivo', 'RDF'):
            recargo_dominical_festivo += calcular_recargo_dominical_festivo(salario_base, cantidad)

        # Comisiones y bonificaciones
        elif tipo_novedad in ('comision', 'COM', 'COM_VEN'):
            comisiones += int(valor)
        elif tipo_novedad in ('bonificacion', 'BON', 'BON_NS', 'BON_RES', 'BON_ANT'):
            bonificaciones += int(valor)

        # Viáticos
        elif tipo_novedad in ('viaticos_no_constitutivos', 'VIA', 'VIA_OCA'):
            viaticos_no_constitutivos += int(valor)

        # Incapacidades
        elif tipo_novedad in ('incapacidad_enfermedad_general', 'incapacidad_eg', 'IEG'):
            incapacidad_enfermedad_general += calcular_incapacidad_enfermedad_general(salario_base, dias)
        elif tipo_novedad == 'IEG_EMP':
            incapacidad_enfermedad_general += round((salario_base / DIAS_MES) * dias)
        elif tipo_novedad in ('incapacidad_at', 'IAT'):
            incapacidad_accidente_trabajo += round((salario_base / DIAS_MES) * dias)
        elif tipo_novedad in ('incapacidad_el', 'IEL'):
            incapacidad_enfermedad_laboral += round((salario_base / DIAS_MES) * dias)

        # Licencias
        elif tipo_novedad in ('licencia_maternidad', 'LMA'):
            licencia_maternidad += round((salario_base / dias_periodo) * dias)
        elif tipo_novedad in ('licencia_paternidad', 'LPA'):
            licencia_paternidad += round((salario_base / dias_periodo) * dias)
        elif tipo_novedad in ('licencia_calamidad', 'LCA'):
            licencia_calamidad += round((salario_base / dias_periodo) * dias)

        # Vacaciones compensadas
        elif tipo_novedad in ('vacaciones_compensadas', 'VAC_COM'):
            vacaciones_compensadas += round((salario_base / DIAS_MES) * dias)

        # Devengos especiales sector público
        elif tipo_novedad in ('prima_tecnica', 'PRI_TEC'):
            if valor > 0:
                prima_tecnica += int(valor)
            else:
                prima_tecnica += round(salario_base * (cantidad / 100))
        elif tipo_novedad in ('bonificacion_servicios', 'BON_SER'):
            if valor > 0:
                bonificacion_servicios += int(valor)
            else:
                # Umbral bonificación: si base > umbral_bonificacion_servicios → 35%; si no → 50%
                if umbral_bonificacion_servicios > 0:
                    porcentaje = 0.35 if salario_base > umbral_bonificacion_servicios else 0.50
                elif smlmv > 0:
                    porcentaje = 0.35 if salario_base > (smlmv * PRESTACIONES.AUXILIO_TRANSPORTE_TOPE_SMLMV) else 0.50
                else:
                    porcentaje = 0.50
                bonificacion_servicios += round(salario_base * porcentaje)
        elif tipo_novedad in ('puntos_salariales', 'PUN_SAL'):
            puntos_salariales += int(valor)
        elif tipo_novedad in ('auxilio_conectividad', 'AUX_CON'):
            auxilio_conectividad += int(valor)
        elif tipo_novedad in ('auxilio_alimentacion', 'AUX_ALI', 'ALI'):
            auxilio_alimentacion += int(valor) if valor > 0 else round(valor * dias_trabajados / dias_periodo)

        # Otros devengados
        elif tipo_novedad in ('ROD', 'AUX_EDU', 'AUX_VIV', 'otros_devengados', 'OTR_DEV'):
            viaticos_no_constitutivos += int(valor)

    total = calcular_total_devengado({
        'salario_basico': salario_basico,
        'auxilio_transporte': auxilio_transporte,
        'horas_extras_diurnas': horas_extras_diurnas,
        'horas_extras_nocturnas': horas_extras_nocturnas,
        'horas_extras_dominicales_diurnas': horas_extras_dominicales_diurnas,
        'horas_extras_dominicales_nocturnas': horas_extras_dominicales_nocturnas,
        'recargo_nocturno': recargo_nocturno,
        'recargo_dominical_festivo': recargo_dominical_festivo,
        'comisiones': comisiones,
        'bonificaciones': bonificaciones,
        'viaticos_no_constitutivos': viaticos_no_constitutivos,
        'incapacidad_enfermedad_general': incapacidad_enfermedad_general,
        'incapacidad_accidente_trabajo': incapacidad_accidente_trabajo,
        'incapacidad_enfermedad_laboral': incapacidad_enfermedad_laboral,
        'licencia_maternidad': licencia_maternidad,
        'licencia_paternidad': licencia_paternidad,
        'licencia_calamidad': licencia_calamidad,
        'vacaciones_compensadas': vacaciones_compensadas,
        'prima_tecnica': prima_tecnica,
        'bonificacion_servicios': bonificacion_servicios,
        'puntos_salariales': puntos_salariales,
        'auxilio_conectividad': auxilio_conectividad,
        'auxilio_alimentacion': auxilio_alimentacion,
    })

    return {
        'salario_basico': salario_basico,
        'auxilio_transporte': auxilio_transporte,
        'horas_extras_diurnas': horas_extras_diurnas,
        'horas_extras_nocturnas': horas_extras_nocturnas,
        'horas_extras_dominicales_diurnas': horas_extras_dominicales_diurnas,
        'horas_extras_dominicales_nocturnas': horas_extras_dominicales_nocturnas,
        'recargo_nocturno': recargo_nocturno,
        'recargo_dominical_festivo': recargo_dominical_festivo,
        'comisiones': comisiones,
        'bonificaciones': bonificaciones,
        'viaticos_no_constitutivos': viaticos_no_constitutivos,
        'incapacidad_enfermedad_general': incapacidad_enfermedad_general,
        'incapacidad_accidente_trabajo': incapacidad_accidente_trabajo,
        'incapacidad_enfermedad_laboral': incapacidad_enfermedad_laboral,
        'licencia_maternidad': licencia_maternidad,
        'licencia_paternidad': licencia_paternidad,
        'licencia_calamidad': licencia_calamidad,
        'vacaciones_compensadas': vacaciones_compensadas,
        'prima_tecnica': prima_tecnica,
        'bonificacion_servicios': bonificacion_servicios,
        'puntos_salariales': puntos_salariales,
        'auxilio_conectividad': auxilio_conectividad,
        'auxilio_alimentacion': auxilio_alimentacion,
        'dias_sin_auxilio_transporte': dias_sin_auxilio_transporte,
        'total': total,
    }
