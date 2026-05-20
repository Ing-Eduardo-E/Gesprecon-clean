"""
CÁLCULOS DE PRESTACIONES SOCIALES - SECTOR PÚBLICO COLOMBIANO
Decreto Ley 1045/1978, Decreto 330/2018, Decreto 473/2022

MOTOR ÚNICO de cálculo de prestaciones sociales del sector público colombiano.
Todos los módulos (nómina colectiva, liquidación individual, liquidación definitiva)
deben usar exclusivamente este archivo para los cálculos de prestaciones.

Incluye:
- Doceavas con efecto cascada (Art. 17, 33, 45)
- Cesantías definitivas y anticipos
- Prima de Servicios
- Prima de Navidad
- Prima de Vacaciones
- Bonificación por Servicios Prestados
- Bonificación de Recreación
- Funciones proporcionales al período
- Liquidación definitiva

Regla especial - Cesantías (práctica habitual entidades públicas):
    Las cesantías se causan dentro de la vigencia fiscal pero se consignan
    al fondo a más tardar el 15 de febrero del año siguiente (Ley 50/1990
    Art. 99, Decreto 1072/2015 Art. 2.2.1.3.4). Por tanto, al calcular
    cesantías colectivas se generan CDP, RP y OP presupuestales, pero NO
    pago presupuestal (PP) ni comprobante de egreso. Quedan como cuentas
    por pagar de la vigencia.

Regla especial - Intereses a cesantías:
    Pueden pagarse antes de finalizar la vigencia o dejarse como cuentas
    por pagar para cancelar en enero del nuevo año. Se consignan directamente
    al empleado.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum
from typing import Any

from .constants import (
    DIAS_ANIO,
    DIAS_MES,
    PRESTACIONES,
)


def redondear_al_100(valor: Decimal) -> Decimal:
    """Redondea al múltiplo de 100 más cercano.
    Práctica estándar en nómina del sector público colombiano para
    los valores finales de prestaciones sociales.
    Ej: 154.200 → 154.200  |  154.250 → 154.300
    """
    return (valor / Decimal('100')).quantize(Decimal('1'), rounding=ROUND_HALF_UP) * Decimal('100')


class TipoPrestacion(str, Enum):
    """Tipos de prestaciones sociales"""
    CESANTIAS = 'cesantias'
    INTERESES_CESANTIAS = 'intereses_cesantias'
    PRIMA_SERVICIOS = 'prima_servicios'
    PRIMA_NAVIDAD = 'prima_navidad'
    PRIMA_VACACIONES = 'prima_vacaciones'
    BONIFICACION_SERVICIOS = 'bonificacion_servicios'
    BONIFICACION_RECREACION = 'bonificacion_recreacion'
    VACACIONES = 'vacaciones'
    LIQUIDACION_DEFINITIVA = 'liquidacion_definitiva'


class TipoLiquidacion(str, Enum):
    """Tipos de liquidación"""
    PARCIAL = 'parcial'
    DEFINITIVA = 'definitiva'
    ANTICIPO = 'anticipo'


# ============================================================
# DOCEAVAS CON EFECTO CASCADA - Decreto Ley 1045/1978
# ============================================================

def calcular_doceavas_prestaciones(
    salario_base: Decimal,
    auxilio_transporte: Decimal,
    otros_factores_salariales: Decimal = Decimal('0'),
    smlmv: Decimal = Decimal('0'),
    umbral_bonificacion_servicios: Decimal = Decimal('0'),
    porcentaje_bonificacion_bajo: Decimal = Decimal('0.50'),
    porcentaje_bonificacion_alto: Decimal = Decimal('0.35'),
) -> dict[str, Decimal]:
    """
    Calcula las doceavas de prestaciones sociales con efecto cascada.
    Decreto Ley 1045/1978 Arts. 17, 33, 45.

    Esta función es el ÚNICO punto de cálculo de doceavas para todo el sistema.
    Es invocada por:
    - Provisiones mensuales (nómina regular)
    - Cálculo colectivo de prestaciones (prima navidad, cesantías, intereses)
    - Liquidación individual (prestaciones por aniversario)
    - Liquidación definitiva (retiro)

    Orden de cascada:
    1. Bonificación Servicios → doceava_bonificacion
    2. Prima Servicios (incluye 1/12 Bonif) → doceava_prima_servicios
    3. Prima Vacaciones (incluye 1/12 Bonif + 1/12 Prima Serv) → doceava_prima_vacaciones
    4. Prima Navidad (incluye 1/12 Bonif + 1/12 Prima Serv + 1/12 Prima Vac) → doceava_prima_navidad

    Args:
        salario_base: Asignación básica mensual.
        auxilio_transporte: Auxilio de transporte mensual.
        otros_factores_salariales: Gastos representación, prima técnica, etc.
        smlmv: Salario mínimo (para determinar nivel si no hay umbral).
        umbral_bonificacion_servicios: Umbral Decreto 620/2025 (si 0, usa 2×SMLMV).
        porcentaje_bonificacion_bajo: % bonificación nivel bajo (default 50%).
        porcentaje_bonificacion_alto: % bonificación nivel alto (default 35%).

    Returns:
        Dict con doceava_bonificacion, doceava_prima_servicios,
        doceava_prima_vacaciones, doceava_prima_navidad,
        factor_bonificacion, es_nivel_alto
    """
    salario_base = Decimal(str(salario_base))
    auxilio_transporte = Decimal(str(auxilio_transporte))
    otros_factores_salariales = Decimal(str(otros_factores_salariales))
    smlmv = Decimal(str(smlmv))
    umbral_bonificacion_servicios = Decimal(str(umbral_bonificacion_servicios))
    porcentaje_bonificacion_bajo = Decimal(str(porcentaje_bonificacion_bajo))
    porcentaje_bonificacion_alto = Decimal(str(porcentaje_bonificacion_alto))

    base_bonificacion_check = salario_base + otros_factores_salariales
    es_nivel_alto = (
        umbral_bonificacion_servicios > 0
        and base_bonificacion_check > umbral_bonificacion_servicios
    ) or (
        umbral_bonificacion_servicios == 0
        and smlmv > 0
        and base_bonificacion_check > smlmv * 2
    )

    factor_bonificacion = porcentaje_bonificacion_alto if es_nivel_alto else porcentaje_bonificacion_bajo

    # 1. BONIFICACIÓN SERVICIOS (Decreto 473/2022)
    base_bonificacion = salario_base + otros_factores_salariales
    bonificacion_anual = base_bonificacion * factor_bonificacion
    doceava_bonificacion = bonificacion_anual / 12

    # 2. PRIMA DE SERVICIOS (15 días/año)
    base_prima_servicios = salario_base + auxilio_transporte + otros_factores_salariales + doceava_bonificacion
    prima_servicios_anual = (base_prima_servicios * 15) / 30
    doceava_prima_servicios = prima_servicios_anual / 12

    # 3. PRIMA DE VACACIONES (15 días/año) - Art. 17
    base_prima_vacaciones = salario_base + auxilio_transporte + doceava_bonificacion + doceava_prima_servicios
    prima_vacaciones_anual = (base_prima_vacaciones * 15) / 30
    doceava_prima_vacaciones = prima_vacaciones_anual / 12

    # 4. PRIMA DE NAVIDAD (30 días/año) - Art. 33
    base_prima_navidad = (
        salario_base + auxilio_transporte + otros_factores_salariales +
        doceava_bonificacion + doceava_prima_servicios + doceava_prima_vacaciones
    )
    doceava_prima_navidad = base_prima_navidad / 12

    return {
        'doceava_bonificacion': doceava_bonificacion,
        'doceava_prima_servicios': doceava_prima_servicios,
        'doceava_prima_vacaciones': doceava_prima_vacaciones,
        'doceava_prima_navidad': doceava_prima_navidad,
        'factor_bonificacion': factor_bonificacion,
        'es_nivel_alto': es_nivel_alto,
    }


# ============================================================
# FUNCIONES PROPORCIONALES AL PERÍODO
# Usadas por liquidación individual y definitiva
# ============================================================

def calcular_bonificacion_servicios_proporcional(
    salario_base: Decimal,
    otros_factores_salariales: Decimal,
    es_nivel_alto: bool,
    dias_periodo: int,
) -> Decimal:
    """
    Bonificación por servicios prestados proporcional al período.
    Decreto 473/2022.
    """
    factor = Decimal('0.35') if es_nivel_alto else Decimal('0.50')
    base = Decimal(str(salario_base)) + Decimal(str(otros_factores_salariales))
    valor = (base * factor * dias_periodo) / DIAS_ANIO
    return valor.quantize(Decimal('1'), rounding=ROUND_HALF_UP)


def calcular_bonificacion_recreacion_proporcional(
    base_prima_vacaciones: Decimal,
    dias_periodo: int,
) -> Decimal:
    """
    Bonificación especial de recreación proporcional al período.
    Decreto 330/2018 art. 16 — 2 días por año.
    """
    valor = (Decimal(str(base_prima_vacaciones)) * 2 * dias_periodo) / (30 * DIAS_ANIO)
    return valor.quantize(Decimal('1'), rounding=ROUND_HALF_UP)


def calcular_prima_vacaciones_proporcional(
    salario_base: Decimal,
    auxilio_transporte: Decimal,
    doceava_bonificacion: Decimal,
    doceava_prima_servicios: Decimal,
    dias_periodo: int,
) -> Decimal:
    """
    Prima de vacaciones proporcional al período.
    Decreto Ley 1045/1978 art. 25-34 — 15 días por año.
    """
    base = (
        Decimal(str(salario_base)) + Decimal(str(auxilio_transporte)) +
        Decimal(str(doceava_bonificacion)) + Decimal(str(doceava_prima_servicios))
    )
    valor = (base * 15 * dias_periodo) / (30 * DIAS_ANIO)
    return valor.quantize(Decimal('1'), rounding=ROUND_HALF_UP)


def calcular_prima_navidad_proporcional(
    salario_base: Decimal,
    otros_factores_salariales: Decimal,
    doceava_bonificacion: Decimal,
    doceava_prima_servicios: Decimal,
    doceava_prima_vacaciones: Decimal,
    dias_periodo: int,
) -> Decimal:
    """
    Prima de navidad proporcional al período.
    Decreto 330/2018.
    """
    base = (
        Decimal(str(salario_base)) + Decimal(str(otros_factores_salariales)) +
        Decimal(str(doceava_bonificacion)) + Decimal(str(doceava_prima_servicios)) +
        Decimal(str(doceava_prima_vacaciones))
    )
    valor = (base * dias_periodo) / DIAS_ANIO
    return valor.quantize(Decimal('1'), rounding=ROUND_HALF_UP)


def calcular_prima_servicios_proporcional(
    salario_base: Decimal,
    auxilio_transporte: Decimal,
    otros_factores_salariales: Decimal,
    doceava_bonificacion: Decimal,
    dias_periodo: int,
) -> Decimal:
    """
    Prima de servicios proporcional al período - sector público.
    Decreto Ley 1042/1978 Art. 59 — 15 días por año.
    """
    base = (
        Decimal(str(salario_base)) + Decimal(str(auxilio_transporte)) +
        Decimal(str(otros_factores_salariales)) + Decimal(str(doceava_bonificacion))
    )
    valor = (base * 15 * dias_periodo) / (30 * DIAS_ANIO)
    return valor.quantize(Decimal('1'), rounding=ROUND_HALF_UP)


def calcular_cesantias_proporcional(
    salario_base: Decimal,
    auxilio_transporte: Decimal,
    otros_factores_salariales: Decimal,
    doceava_bonificacion: Decimal,
    doceava_prima_servicios: Decimal,
    doceava_prima_vacaciones: Decimal,
    doceava_prima_navidad: Decimal,
    dias_periodo: int,
) -> Decimal:
    """
    Cesantías proporcionales al período.
    Decreto Ley 1045 art. 45 — incluye TODAS las doceavas.
    """
    base = (
        Decimal(str(salario_base)) + Decimal(str(auxilio_transporte)) +
        Decimal(str(otros_factores_salariales)) +
        Decimal(str(doceava_bonificacion)) + Decimal(str(doceava_prima_servicios)) +
        Decimal(str(doceava_prima_vacaciones)) + Decimal(str(doceava_prima_navidad))
    )
    valor = (base * dias_periodo) / DIAS_ANIO
    return valor.quantize(Decimal('1'), rounding=ROUND_HALF_UP)


def calcular_intereses_cesantias_proporcional(
    cesantias: Decimal,
    dias_periodo: int,
) -> Decimal:
    """
    Intereses sobre cesantías proporcional al período.
    Ley 50/1990 art. 99 — tasa 12% anual.
    """
    valor = (Decimal(str(cesantias)) * dias_periodo * Decimal('0.12')) / DIAS_ANIO
    return valor.quantize(Decimal('1'), rounding=ROUND_HALF_UP)


# ============================================================
# FUNCIONES DE CÁLCULO INDIVIDUAL (PAGO COMPLETO)
# ============================================================

def calcular_dias_periodo(fecha_inicio: date, fecha_fin: date) -> int:
    """
    Calcula los días de un período para efectos laborales colombianos
    Usa meses de 30 días y años de 360 días
    """
    if fecha_fin < fecha_inicio:
        raise ValueError("La fecha fin no puede ser menor que la fecha inicio")
    
    anios = fecha_fin.year - fecha_inicio.year
    meses = fecha_fin.month - fecha_inicio.month
    dias = fecha_fin.day - fecha_inicio.day
    
    # Ajustar días al mes de 30 días
    if fecha_inicio.day > 30:
        dias += 30 - fecha_inicio.day
    if fecha_fin.day > 30:
        dias -= fecha_fin.day - 30
    
    total_dias = anios * 360 + meses * 30 + dias + 1  # +1 incluye ambos días
    return max(0, total_dias)


def calcular_salario_promedio(
    historial_salarios: list[dict[str, Any]],
    fecha_inicio: date,
    fecha_fin: date
) -> Decimal:
    """
    Calcula el salario promedio de un período
    
    Args:
        historial_salarios: Lista de {fecha_inicio, fecha_fin, salario_base}
        fecha_inicio: Fecha inicio del período
        fecha_fin: Fecha fin del período
    
    Returns:
        Salario promedio ponderado
    """
    total_dias = 0
    total_salario = Decimal('0')
    
    for registro in historial_salarios:
        salario_inicio = max(registro['fecha_inicio'], fecha_inicio)
        salario_fin = min(registro['fecha_fin'], fecha_fin)
        
        if salario_fin >= salario_inicio:
            dias = calcular_dias_periodo(salario_inicio, salario_fin)
            total_dias += dias
            total_salario += Decimal(str(registro['salario_base'])) * dias
    
    if total_dias == 0:
        return Decimal('0')
    
    return (total_salario / total_dias).quantize(Decimal('1'), rounding=ROUND_HALF_UP)


def calcular_cesantias_definitivas(
    salario_promedio: Decimal,
    auxilio_transporte: Decimal,
    dias_trabajados: int,
    otros_factores_salariales: Decimal = Decimal('0'),
    doceavas_incluidas: bool = True
) -> dict[str, Any]:
    """
    Calcula las cesantías definitivas según Decreto Ley 1045/1978
    
    SECTOR PÚBLICO: Las cesantías incluyen factores adicionales:
    - Doceava de bonificación por servicios
    - Doceava de prima de servicios  
    - Doceava de prima de vacaciones
    - Doceava de prima de navidad
    
    Args:
        salario_promedio: Salario promedio del período
        auxilio_transporte: Auxilio de transporte
        dias_trabajados: Días trabajados totales
        otros_factores_salariales: Gastos representación, prima técnica, etc.
        doceavas_incluidas: Si la base ya incluye las doceavas
    
    Returns:
        Diccionario con cesantías calculadas y detalle
    """
    # Base de cesantías
    # Base de cesíantías: los otros_factores_salariales DEBEN incluir las doceavas
    # pre-calculadas (doceava bonificación + doceava prima servicios + doceava prima
    # vacaciones + doceava prima navidad) según Decreto Ley 1045/1978 Art. 45.
    # El parámetro doceavas_incluidas ya no se usa (doceavas siempre en otros_factores).
    base_cesantias = salario_promedio + auxilio_transporte + otros_factores_salariales
    
    # Fórmula: (Base * Días) / 360
    cesantias = redondear_al_100(
        (base_cesantias * dias_trabajados) / DIAS_ANIO
    )

    return {
        'tipo': TipoPrestacion.CESANTIAS,
        'base_calculo': base_cesantias,
        'dias_trabajados': dias_trabajados,
        'valor': cesantias,
        'formula': f"({base_cesantias} × {dias_trabajados}) / 360",
    }


def calcular_intereses_cesantias(
    cesantias_acumuladas: Decimal,
    dias_periodo: int,
    es_liquidacion_definitiva: bool = False
) -> dict[str, Any]:
    """
    Calcula los intereses de cesantías (12% anual)
    Ley 50/1990 artículo 99
    
    Args:
        cesantias_acumuladas: Valor de cesantías acumuladas
        dias_periodo: Días del período de causación
        es_liquidacion_definitiva: Si es liquidación definitiva
    
    Returns:
        Diccionario con intereses calculados
    """
    tasa = PRESTACIONES.INTERESES_CESANTIAS
    
    # Fórmula: (Cesantías × Días × 12%) / 360
    intereses = redondear_al_100(
        (cesantias_acumuladas * dias_periodo * tasa) / DIAS_ANIO
    )

    return {
        'tipo': TipoPrestacion.INTERESES_CESANTIAS,
        'cesantias_base': cesantias_acumuladas,
        'dias_periodo': dias_periodo,
        'tasa': tasa,
        'valor': intereses,
        'es_definitiva': es_liquidacion_definitiva,
        'formula': f"({cesantias_acumuladas} × {dias_periodo} × 0.12) / 360",
    }


def calcular_periodo_prima_servicios_publico(
    fecha_referencia: date,
    fecha_ingreso: date,
    fecha_retiro: date | None = None,
) -> tuple[date, date, int]:
    """
    Determina el período de acumulación CORRECTO de prima de servicios para sector público.

    Regla (Decreto Ley 1042/1978 Art. 59 + Decreto 2278/2018):
        Período = 1 julio (año anterior) → 30 junio (año en curso)
        Se paga en los primeros 15 días de julio.

    IMPORTANTE: Ésto difiere del sector privado que usa semestres calendario
    (enero-junio / julio-diciembre).  Para entidades territoriales (alcaldías,
    personírías, concejos) aplica única y exclusivamente esta regla.

    Args:
        fecha_referencia: Fecha de pago o corte (determina qué período corresponde).
        fecha_ingreso:    Fecha de ingreso del empleado.
        fecha_retiro:     Fecha de retiro (si aplica, para liquidación proporcional).

    Returns:
        (fecha_inicio_efectiva, fecha_fin_efectiva, dias_trabajados_en_periodo)
    """
    # El período siempre es 1-jul(año anterior) → 30-jun(año referencia)
    inicio_periodo = date(fecha_referencia.year - 1, 7, 1)
    fin_periodo = date(fecha_referencia.year, 6, 30)

    # Inicio efectivo: mayor entre inicio_periodo y fecha de ingreso
    inicio_efectivo = max(inicio_periodo, fecha_ingreso)

    # Fin efectivo: menor entre fin_periodo y fecha de retiro
    fin_efectivo = fin_periodo
    if fecha_retiro is not None and fecha_retiro < fin_periodo:
        fin_efectivo = fecha_retiro

    if fin_efectivo < inicio_efectivo:
        return inicio_efectivo, fin_efectivo, 0

    dias = calcular_dias_periodo(inicio_efectivo, fin_efectivo)
    return inicio_efectivo, fin_efectivo, dias


def calcular_prima_servicios(
    salario_base: Decimal,
    auxilio_transporte: Decimal,
    dias_periodo: int,
    doceava_bonificacion: Decimal = Decimal('0'),
    subsidio_alimentacion: Decimal = Decimal('0'),
    gastos_representacion: Decimal = Decimal('0'),
    prima_tecnica: Decimal = Decimal('0'),
    sector: str = 'publico',
) -> dict[str, Any]:
    """
    Calcula la prima de servicios — sector público colombiano.

    SECTOR PÚBLICO (alcaldías, personírías, concejos — Dec. 1042/1978 Art. 59):
        - Se paga UNA VEZ al año, en los primeros 15 días de julio.
        - Período de cómputo: 1 julio (año anterior) → 30 junio (año en curso).
        - Equivale a 15 días de salario por el período completo (360 días).
        - Decreto 1011/2019: proporcional desde el primer día (sin requisito 6 meses).
        - Fórmula: (base × dias_periodo × 15) / (360 × 30) = (base × dias) / 720

    SECTOR PRIVADO (referencia — no aplica en este sistema):
        - Se paga dos veces al año (15 días por semestre).
        - Fórmula: (base × dias_semestre) / 360

    Base de cálculo (Dec. 1042/1978 Art. 59):
        asignación básica + incrementos antigüedad + gastos representación +
        auxilio transporte + subsidio alimentación + prima técnica +
        doceava bonificación por servicios

    Args:
        salario_base:          Asignación básica mensual.
        auxilio_transporte:    Auxilio de transporte (incluido en sector público).
        dias_periodo:          Días trabajados en el período julio1→junio30.
        doceava_bonificacion:  Doceava de bonificación por servicios.
        subsidio_alimentacion: Subsidio de alimentación.
        gastos_representacion: Gastos de representación.
        prima_tecnica:         Prima técnica (si aplica).
        sector:                'publico' (default) | 'privado'.

    Returns:
        Diccionario con prima calculada y detalle.
    """
    base_calculo = (
        salario_base + auxilio_transporte + doceava_bonificacion +
        subsidio_alimentacion + gastos_representacion + prima_tecnica
    )

    if sector == 'publico':
        # Fórmula sector público: 15 días / 360 días-año
        # = (base × dias_periodo × 15) / (360 × 30)
        prima = redondear_al_100(
            (base_calculo * dias_periodo * 15) / (DIAS_ANIO * DIAS_MES)
        )
        formula = f"({base_calculo} × {dias_periodo} × 15) / 10800  [sector público]"
    else:
        # Fórmula sector privado: (base × dias_semestre) / 360
        prima = redondear_al_100(
            (base_calculo * dias_periodo) / DIAS_ANIO
        )
        formula = f"({base_calculo} × {dias_periodo}) / 360  [sector privado]"

    return {
        'tipo': TipoPrestacion.PRIMA_SERVICIOS,
        'sector': sector,
        'base_calculo': base_calculo,
        'dias_periodo': dias_periodo,
        'valor': prima,
        'formula': formula,
    }


def calcular_prima_navidad(
    salario_base: Decimal,
    otros_factores_salariales: Decimal,
    dias_anio: int,
    doceavas: dict[str, Decimal] = None
) -> dict[str, Any]:
    """
    Calcula la prima de navidad según Decreto 330/2018
    
    Se paga: Un mes de salario por año trabajado
    Base: Salario + factores salariales + doceavas
    
    Args:
        salario_base: Salario base mensual
        otros_factores_salariales: Gastos representación, prima técnica, etc.
        dias_anio: Días trabajados en el año
        doceavas: Diccionario con doceavas (bonificacion, prima_servicios, prima_vacaciones)
    
    Returns:
        Diccionario con prima de navidad calculada
    """
    if doceavas is None:
        doceavas = {}
    
    doceava_bonificacion = doceavas.get('bonificacion', Decimal('0'))
    doceava_prima_servicios = doceavas.get('prima_servicios', Decimal('0'))
    doceava_prima_vacaciones = doceavas.get('prima_vacaciones', Decimal('0'))
    
    base_calculo = (
        salario_base + otros_factores_salariales +
        doceava_bonificacion + doceava_prima_servicios + doceava_prima_vacaciones
    )
    
    # Fórmula: (Base × Días) / 360
    prima = redondear_al_100(
        (base_calculo * dias_anio) / DIAS_ANIO
    )

    return {
        'tipo': TipoPrestacion.PRIMA_NAVIDAD,
        'base_calculo': base_calculo,
        'dias_anio': dias_anio,
        'valor': prima,
        'formula': f"({base_calculo} × {dias_anio}) / 360",
    }


def calcular_prima_vacaciones(
    salario_base: Decimal,
    auxilio_transporte: Decimal,
    dias_anio: int,
    doceavas: dict[str, Decimal] = None
) -> dict[str, Any]:
    """
    Calcula la prima de vacaciones según Decreto Ley 1045/1978 arts. 25-34
    
    Se paga: 15 días por año trabajado
    Base: Salario + auxilio transporte + doceavas (bonificación + prima servicios)
    
    Args:
        salario_base: Salario base mensual
        auxilio_transporte: Auxilio de transporte
        dias_anio: Días trabajados en el año
        doceavas: Diccionario con doceavas
    
    Returns:
        Diccionario con prima de vacaciones calculada
    """
    if doceavas is None:
        doceavas = {}
    
    doceava_bonificacion = doceavas.get('bonificacion', Decimal('0'))
    doceava_prima_servicios = doceavas.get('prima_servicios', Decimal('0'))
    
    base_calculo = salario_base + auxilio_transporte + doceava_bonificacion + doceava_prima_servicios
    
    # 15 días por año = Base × Días / 720 (porque son 15 días de los 360 del año)
    prima = redondear_al_100(
        (base_calculo * dias_anio * 15) / (DIAS_ANIO * DIAS_MES)
    )

    return {
        'tipo': TipoPrestacion.PRIMA_VACACIONES,
        'base_calculo': base_calculo,
        'dias_anio': dias_anio,
        'valor': prima,
        'formula': f"({base_calculo} × {dias_anio} × 15) / 10800",
    }


def calcular_bonificacion_servicios(
    salario_base: Decimal,
    otros_factores_salariales: Decimal,
    dias_anio: int,
    umbral_50pct: Decimal | None = None,
) -> dict[str, Any]:
    """
    Calcula la bonificación por servicios prestados — Decreto 473/2022.

    Porcentaje según Decreto 620/2025 para entidades territoriales:
        - Si (asignación_básica + gastos_representación) <= umbral → 50%
        - Si (asignación_básica + gastos_representación) > umbral  → 35%

    Umbral 2025 (Decreto 620/2025): $2,774,076 COP
    Umbral 2026 (estimado +23%):    $3,411,263 COP  ⚠️ provisional

    NOTA sobre la base:
        - El UMBRAL se verifica sobre: asig_básica + gastos_representación.
        - El MONTO de la bonificación se calcula sobre esa misma base.
        En la práctica `otros_factores_salariales` debe contener solo
        gastos_representación + incrementos_antigüedad (no auxilio de transporte
        ni prima técnica para este cálculo específico).

    Args:
        salario_base:             Asignación básica mensual.
        otros_factores_salariales: Gastos representación + incrementos antigüedad.
        dias_anio:                Días trabajados en el año (proporcional).
        umbral_50pct:             Umbral para el 50%. Default = $2,774,076 (2025).

    Returns:
        Diccionario con bonificación calculada y detalle.
    """
    if umbral_50pct is None:
        raise ValueError(
            "umbral_50pct es requerido. "
            "Este valor debe venir de ParametroNomina.umbral_bonificacion_servicios. "
            "Para 2025 el valor es $2,774,076 (Decreto 620/2025)."
        )

    base_calculo = salario_base + otros_factores_salariales

    # El umbral se verifica sobre la base de cálculo completa
    if base_calculo <= umbral_50pct:
        porcentaje = Decimal('0.50')
        nivel = 'bajo'
    else:
        porcentaje = Decimal('0.35')
        nivel = 'alto'

    # Bonificación anual proporcional a días trabajados
    bonificacion_anual = base_calculo * porcentaje
    bonificacion = redondear_al_100(
        (bonificacion_anual * dias_anio) / DIAS_ANIO
    )

    return {
        'tipo': TipoPrestacion.BONIFICACION_SERVICIOS,
        'base_calculo': base_calculo,
        'porcentaje': porcentaje,
        'nivel_salarial': nivel,
        'umbral_50pct': umbral_50pct,
        'dias_anio': dias_anio,
        'valor': bonificacion,
        'formula': f"({base_calculo} × {porcentaje} × {dias_anio}) / 360",
    }


def calcular_bonificacion_recreacion(
    salario_base: Decimal,
    auxilio_transporte: Decimal,
    dias_anio: int,
    doceavas: dict[str, Decimal] = None
) -> dict[str, Any]:
    """
    Calcula la bonificación de recreación según Decreto 330/2018 art. 16
    
    Se paga: 2 días de salario por año trabajado
    Base: Igual a prima de vacaciones
    
    Args:
        salario_base: Salario base mensual
        auxilio_transporte: Auxilio de transporte
        dias_anio: Días trabajados en el año
        doceavas: Diccionario con doceavas
    
    Returns:
        Diccionario con bonificación calculada
    """
    if doceavas is None:
        doceavas = {}
    
    doceava_bonificacion = doceavas.get('bonificacion', Decimal('0'))
    doceava_prima_servicios = doceavas.get('prima_servicios', Decimal('0'))
    
    base_calculo = salario_base + auxilio_transporte + doceava_bonificacion + doceava_prima_servicios
    
    # 2 días por año
    bonificacion = redondear_al_100(
        (base_calculo * dias_anio * 2) / (DIAS_ANIO * DIAS_MES)
    )

    return {
        'tipo': TipoPrestacion.BONIFICACION_RECREACION,
        'base_calculo': base_calculo,
        'dias_anio': dias_anio,
        'valor': bonificacion,
        'formula': f"({base_calculo} × {dias_anio} × 2) / 10800",
    }


def calcular_vacaciones(
    salario_base: Decimal,
    dias_pendientes: int,
    tipo: str = 'disfrute'
) -> dict[str, Any]:
    """
    Calcula las vacaciones (disfrute o compensación)
    Decreto Ley 1045/1978 arts. 8-31
    
    Args:
        salario_base: Salario base mensual
        dias_pendientes: Días de vacaciones pendientes
        tipo: 'disfrute' o 'compensacion'
    
    Returns:
        Diccionario con vacaciones calculadas
    """
    # Fórmula: Salario × Días / 30
    valor = redondear_al_100(
        (salario_base * dias_pendientes) / DIAS_MES
    )

    return {
        'tipo': TipoPrestacion.VACACIONES,
        'tipo_liquidacion': tipo,
        'salario_base': salario_base,
        'dias_pendientes': dias_pendientes,
        'valor': valor,
        'formula': f"({salario_base} × {dias_pendientes}) / 30",
    }


def calcular_indemnizacion_vacaciones_publica(
    salario_base: Decimal,
    fecha_inicio_vacaciones: date,
    fecha_aniversario: date,
) -> dict[str, Any]:
    """
    Calcula la indemnización de vacaciones para entidades del sector público
    (Personerías, Concejos, Alcaldías, EICE) donde el empleado no puede
    disfrutar el descanso.

    Decreto Ley 1045/1978 arts. 8-31.

    La regla especial del sector público reconoce DÍAS CALENDARIO (incluyendo
    sábados, domingos y festivos) desde la fecha de inicio de vacaciones hasta
    la fecha de aniversario del empleado. Esto puede resultar en más de 15 días
    a pagar (15 hábiles base vs. N calendario efectivos).

    Ejemplo:
        - Ingreso: 16-03-2025  →  Aniversario: 16-03-2026
        - Inicio vacaciones: 23-02-2026
        - Días calendario: (16-03-2026 − 23-02-2026) = 21 días
        - Se pagan 21 días en lugar de 15

    Args:
        salario_base: Salario base mensual del empleado.
        fecha_inicio_vacaciones: Fecha de inicio del período de vacaciones.
        fecha_aniversario: Fecha de aniversario (fecha_ingreso + N años).

    Returns:
        Diccionario con:
            - dias_habiles_base: Base legal (siempre 15)
            - dias_calendario: Días calendario reconocidos (>=15)
            - dias_extra: Días adicionales sobre la base de 15
            - valor_dia: Salario_base / 30
            - valor_total: Valor de la indemnización
            - formula: Descripción de la fórmula aplicada
    """
    if fecha_aniversario < fecha_inicio_vacaciones:
        raise ValueError(
            "La fecha de aniversario no puede ser anterior a la fecha de inicio de vacaciones"
        )

    dias_calendario = (fecha_aniversario - fecha_inicio_vacaciones).days
    # El mínimo garantizado es la base legal (15 días hábiles)
    dias_a_pagar = max(15, dias_calendario)

    valor_dia = (salario_base / DIAS_MES).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    valor_total = redondear_al_100(valor_dia * dias_a_pagar)

    return {
        'tipo': TipoPrestacion.VACACIONES,
        'tipo_liquidacion': 'indemnizacion',
        'salario_base': salario_base,
        'dias_habiles_base': 15,
        'dias_calendario': dias_calendario,
        'dias_a_pagar': dias_a_pagar,
        'dias_extra': max(0, dias_calendario - 15),
        'valor_dia': valor_dia,
        'valor_total': valor_total,
        'fecha_inicio_vacaciones': fecha_inicio_vacaciones.isoformat(),
        'fecha_aniversario': fecha_aniversario.isoformat(),
        'formula': (
            f"({salario_base} / 30) × {dias_a_pagar} días calendario "
            f"({fecha_inicio_vacaciones} → {fecha_aniversario})"
        ),
    }


def calcular_dias_vacaciones_pendientes(
    fecha_ingreso: date,
    fecha_corte: date,
    dias_disfrutados: int = 0
) -> dict[str, Any]:
    """
    Calcula los días de vacaciones pendientes
    
    Derecho: 15 días hábiles por año trabajado
    
    Args:
        fecha_ingreso: Fecha de ingreso del empleado
        fecha_corte: Fecha de corte para el cálculo
        dias_disfrutados: Días de vacaciones ya disfrutados
    
    Returns:
        Diccionario con días pendientes y detalle
    """
    dias_trabajados = calcular_dias_periodo(fecha_ingreso, fecha_corte)
    
    # 15 días por año = 15 × días / 360
    dias_causados = ((15 * dias_trabajados) / DIAS_ANIO)
    dias_pendientes = max(0, int(dias_causados) - dias_disfrutados)
    
    return {
        'dias_trabajados': dias_trabajados,
        'dias_causados': int(dias_causados),
        'dias_disfrutados': dias_disfrutados,
        'dias_pendientes': dias_pendientes,
    }


def calcular_liquidacion_definitiva(
    empleado: dict[str, Any],
    fecha_retiro: date,
    motivo_retiro: str,
    historial_salarios: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    """
    Calcula la liquidación definitiva completa de un empleado
    
    Args:
        empleado: Diccionario con datos del empleado
        fecha_retiro: Fecha de retiro
        motivo_retiro: Motivo del retiro (renuncia, despido, pension, muerte, etc.)
        historial_salarios: Historial de salarios (opcional, usa actual si no se provee)
    
    Returns:
        Diccionario completo de liquidación
    """
    fecha_ingreso = empleado['fecha_ingreso']
    salario_base = Decimal(str(empleado['salario_base']))
    auxilio_transporte = Decimal(str(empleado.get('auxilio_transporte', 0)))
    otros_factores = Decimal(str(empleado.get('otros_factores_salariales', 0)))
    tipo_salario = empleado.get('tipo_salario', 'ordinario')
    if 'smlmv' not in empleado:
        raise ValueError(
            "El diccionario 'empleado' debe incluir 'smlmv' (salario mínimo mensual vigente). "
            "Este valor debe provenir de ParametroNomina para la empresa y vigencia correspondiente."
        )
    smlmv = Decimal(str(empleado['smlmv']))
    umbral_bonificacion = Decimal(str(empleado.get('umbral_bonificacion_servicios', 0)))
    dias_vacaciones_disfrutadas = empleado.get('dias_vacaciones_disfrutadas', 0)
    
    # Calcular días trabajados
    dias_trabajados_total = calcular_dias_periodo(fecha_ingreso, fecha_retiro)
    
    # Año actual
    inicio_anio = date(fecha_retiro.year, 1, 1)
    if fecha_ingreso > inicio_anio:
        inicio_anio = fecha_ingreso
    dias_anio_actual = calcular_dias_periodo(inicio_anio, fecha_retiro)
    
    # Período prima de servicios sector público: 1 julio (año ant.) → 30 junio (año actual)
    # Decreto Ley 1042/1978 Art. 59 — ≠ sector privado que usa semestres calendario
    _, _, dias_semestre = calcular_periodo_prima_servicios_publico(
        fecha_retiro, fecha_ingreso, fecha_retiro
    )
    
    # Calcular salario promedio si hay historial
    if historial_salarios:
        salario_promedio = calcular_salario_promedio(historial_salarios, fecha_ingreso, fecha_retiro)
    else:
        salario_promedio = salario_base
    
    resultados: dict[str, Any] = {
        'fecha_ingreso': fecha_ingreso.isoformat(),
        'fecha_retiro': fecha_retiro.isoformat(),
        'motivo_retiro': motivo_retiro,
        'dias_trabajados_total': dias_trabajados_total,
        'dias_anio_actual': dias_anio_actual,
        'dias_semestre': dias_semestre,
        'salario_base': str(salario_base),
        'salario_promedio': str(salario_promedio),
        'tipo_salario': tipo_salario,
        'prestaciones': {},
        'total_liquidacion': Decimal('0'),
    }
    
    # Si es salario integral, solo vacaciones
    if tipo_salario == 'integral':
        vacaciones_info = calcular_dias_vacaciones_pendientes(
            fecha_ingreso, fecha_retiro, dias_vacaciones_disfrutadas
        )
        vacaciones = calcular_vacaciones(salario_base, vacaciones_info['dias_pendientes'], 'compensacion')
        
        resultados['prestaciones']['vacaciones'] = {
            **vacaciones,
            **vacaciones_info,
        }
        resultados['total_liquidacion'] = vacaciones['valor']
        
        return resultados
    
    # ═══════════════════════════════════════════════════════════════════
    # CÁLCULOS CON EFECTO CASCADA PARA LIQUIDACIÓN DEFINITIVA
    # ═══════════════════════════════════════════════════════════════════
    
    # 1. BONIFICACIÓN POR SERVICIOS
    bonificacion_servicios = calcular_bonificacion_servicios(
        salario_base, otros_factores, dias_anio_actual,
        umbral_50pct=umbral_bonificacion if umbral_bonificacion > 0 else smlmv * 2,
    )
    resultados['prestaciones']['bonificacion_servicios'] = bonificacion_servicios
    
    # Doceava de bonificación para los siguientes cálculos
    bonificacion_anual = (salario_base + otros_factores) * bonificacion_servicios['porcentaje']
    doceava_bonificacion = bonificacion_anual / 12
    
    # 2. PRIMA DE SERVICIOS — sector público jul1→jun30
    prima_servicios = calcular_prima_servicios(
        salario_base, auxilio_transporte, dias_semestre, doceava_bonificacion,
        sector='publico',
    )
    resultados['prestaciones']['prima_servicios'] = prima_servicios
    doceava_prima_servicios = ((salario_base + auxilio_transporte + otros_factores + doceava_bonificacion) * 15 / 30) / 12
    
    # 3. PRIMA DE VACACIONES
    prima_vacaciones = calcular_prima_vacaciones(
        salario_base, auxilio_transporte, dias_anio_actual,
        {'bonificacion': doceava_bonificacion, 'prima_servicios': doceava_prima_servicios}
    )
    resultados['prestaciones']['prima_vacaciones'] = prima_vacaciones
    doceava_prima_vacaciones = ((salario_base + auxilio_transporte + doceava_bonificacion + doceava_prima_servicios) * 15 / 30) / 12
    
    # 4. PRIMA DE NAVIDAD (Art. 33 - incluye auxilio_transporte)
    prima_navidad = calcular_prima_navidad(
        salario_base, auxilio_transporte + otros_factores, dias_anio_actual,
        {
            'bonificacion': doceava_bonificacion,
            'prima_servicios': doceava_prima_servicios,
            'prima_vacaciones': doceava_prima_vacaciones
        }
    )
    resultados['prestaciones']['prima_navidad'] = prima_navidad
    doceava_prima_navidad = (salario_base + auxilio_transporte + otros_factores + doceava_bonificacion + doceava_prima_servicios + doceava_prima_vacaciones) / 12
    
    # 5. VACACIONES
    vacaciones_info = calcular_dias_vacaciones_pendientes(
        fecha_ingreso, fecha_retiro, dias_vacaciones_disfrutadas
    )
    vacaciones = calcular_vacaciones(salario_base, vacaciones_info['dias_pendientes'], 'compensacion')
    resultados['prestaciones']['vacaciones'] = {
        **vacaciones,
        **vacaciones_info,
    }
    
    # 6. CESANTÍAS
    base_cesantias_completa = (
        salario_promedio + auxilio_transporte + otros_factores +
        doceava_bonificacion + doceava_prima_servicios +
        doceava_prima_vacaciones + doceava_prima_navidad
    )
    cesantias = calcular_cesantias_definitivas(
        salario_promedio, auxilio_transporte, dias_trabajados_total,
        otros_factores + doceava_bonificacion + doceava_prima_servicios + doceava_prima_vacaciones + doceava_prima_navidad,
        True
    )
    resultados['prestaciones']['cesantias'] = cesantias
    
    # 7. INTERESES CESANTÍAS
    intereses = calcular_intereses_cesantias(cesantias['valor'], dias_anio_actual, True)
    resultados['prestaciones']['intereses_cesantias'] = intereses
    
    # 8. BONIFICACIÓN DE RECREACIÓN
    bonificacion_recreacion = calcular_bonificacion_recreacion(
        salario_base, auxilio_transporte, dias_anio_actual,
        {'bonificacion': doceava_bonificacion, 'prima_servicios': doceava_prima_servicios}
    )
    resultados['prestaciones']['bonificacion_recreacion'] = bonificacion_recreacion
    
    # TOTAL
    total = (
        bonificacion_servicios['valor'] +
        prima_servicios['valor'] +
        prima_vacaciones['valor'] +
        prima_navidad['valor'] +
        vacaciones['valor'] +
        cesantias['valor'] +
        intereses['valor'] +
        bonificacion_recreacion['valor']
    )
    resultados['total_liquidacion'] = total
    
    return resultados


def calcular_anticipo_cesantias(
    cesantias_acumuladas: Decimal,
    porcentaje_solicitado: Decimal,
    motivo: str
) -> dict[str, Any]:
    """
    Calcula un anticipo de cesantías
    
    Motivos válidos:
    - vivienda: Compra, construcción o mejora de vivienda
    - educacion: Educación del trabajador, cónyuge o hijos
    
    Args:
        cesantias_acumuladas: Total de cesantías acumuladas
        porcentaje_solicitado: Porcentaje solicitado (0-100)
        motivo: Motivo del anticipo
    
    Returns:
        Diccionario con anticipo calculado
    """
    motivos_validos = ['vivienda', 'educacion']
    
    if motivo not in motivos_validos:
        raise ValueError(f"Motivo inválido. Debe ser uno de: {motivos_validos}")
    
    if porcentaje_solicitado <= 0 or porcentaje_solicitado > 100:
        raise ValueError("El porcentaje debe estar entre 0 y 100")
    
    anticipo = redondear_al_100(
        cesantias_acumuladas * (porcentaje_solicitado / 100)
    )
    
    return {
        'tipo': TipoLiquidacion.ANTICIPO,
        'cesantias_acumuladas': cesantias_acumuladas,
        'porcentaje_solicitado': porcentaje_solicitado,
        'motivo': motivo,
        'valor_anticipo': anticipo,
        'cesantias_restantes': cesantias_acumuladas - anticipo,
    }


def calcular_retroactivo_salarial(
    salario_anterior: Decimal,
    salario_nuevo: Decimal,
    fecha_vigencia: date,
    fecha_pago: date,
    auxilio_transporte_anterior: Decimal = Decimal('0'),
    auxilio_transporte_nuevo: Decimal = Decimal('0')
) -> dict[str, Any]:
    """
    Calcula el retroactivo salarial y de prestaciones
    
    Args:
        salario_anterior: Salario antes del incremento
        salario_nuevo: Nuevo salario
        fecha_vigencia: Fecha desde cuando aplica el nuevo salario
        fecha_pago: Fecha del pago del retroactivo
        auxilio_transporte_anterior: Auxilio de transporte anterior
        auxilio_transporte_nuevo: Nuevo auxilio de transporte
    
    Returns:
        Diccionario con retroactivo calculado
    """
    dias_retroactivo = calcular_dias_periodo(fecha_vigencia, fecha_pago)
    
    diferencia_salario = salario_nuevo - salario_anterior
    diferencia_auxilio = auxilio_transporte_nuevo - auxilio_transporte_anterior
    
    # Retroactivo de salario
    retroactivo_salario = ((diferencia_salario * dias_retroactivo) / DIAS_MES).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    
    # Retroactivo de auxilio transporte
    retroactivo_auxilio = ((diferencia_auxilio * dias_retroactivo) / DIAS_MES).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    
    # Retroactivo de cesantías
    diferencia_cesantias_base = diferencia_salario + diferencia_auxilio
    retroactivo_cesantias = ((diferencia_cesantias_base * dias_retroactivo) / DIAS_ANIO).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    
    # Retroactivo de intereses cesantías (aproximado)
    retroactivo_intereses = ((retroactivo_cesantias * dias_retroactivo * Decimal('0.12')) / DIAS_ANIO).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    
    # Retroactivo de prima servicios
    retroactivo_prima = ((diferencia_cesantias_base * dias_retroactivo) / DIAS_ANIO).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    
    total_retroactivo = (
        retroactivo_salario + retroactivo_auxilio + retroactivo_cesantias +
        retroactivo_intereses + retroactivo_prima
    )
    
    return {
        'fecha_vigencia': fecha_vigencia.isoformat(),
        'fecha_pago': fecha_pago.isoformat(),
        'dias_retroactivo': dias_retroactivo,
        'diferencia_salario': diferencia_salario,
        'diferencia_auxilio': diferencia_auxilio,
        'retroactivo_salario': retroactivo_salario,
        'retroactivo_auxilio': retroactivo_auxilio,
        'retroactivo_cesantias': retroactivo_cesantias,
        'retroactivo_intereses': retroactivo_intereses,
        'retroactivo_prima': retroactivo_prima,
        'total_retroactivo': total_retroactivo,
    }


def calcular_retroactivo_prestaciones(
    salario_anterior: Decimal,
    salario_nuevo: Decimal,
    auxilio_transporte_anterior: Decimal,
    auxilio_transporte_nuevo: Decimal,
    otros_factores_anterior: Decimal,
    otros_factores_nuevo: Decimal,
    smlmv: Decimal,
    prestaciones_pagadas: dict[str, Any],
) -> dict[str, Any]:
    """
    Calcula la diferencia de prestaciones individuales ya pagadas cuando se
    aplica un retroactivo salarial.

    Cubre los conceptos que ``calcular_retroactivo_salarial`` no incluye:
    bonificación por servicios prestados, bonificación especial de recreación,
    prima de vacaciones, vacaciones y prima de navidad.

    Para cada prestación que haya sido pagada con el salario anterior, recalcula
    con el salario nuevo usando la misma cantidad de días del pago original y
    devuelve la diferencia (valor_nuevo − valor_anterior).

    Args:
        salario_anterior: Salario base antes del incremento.
        salario_nuevo: Nuevo salario base tras el decreto.
        auxilio_transporte_anterior: Auxilio de transporte antes del incremento.
        auxilio_transporte_nuevo: Nuevo auxilio de transporte.
        otros_factores_anterior: Gastos de representación y demás factores antes.
        otros_factores_nuevo: Gastos de representación y demás factores después.
        smlmv: Salario mínimo mensual legal vigente (para determinar nivel).
        prestaciones_pagadas: Dict con las prestaciones ya pagadas.
            Cada llave es el tipo de prestación y el valor es un dict con:
                - ``valor_pagado`` (Decimal): Lo que se pagó con salario anterior.
                - ``dias_periodo`` (int): Días del período que cubrió el pago.
            Tipos soportados:
                ``bonificacion_servicios``, ``bonificacion_recreacion``,
                ``prima_vacaciones``, ``vacaciones``, ``prima_navidad``,
                ``prima_servicios``, ``cesantias``, ``intereses_cesantias``.

    Returns:
        Dict con la diferencia por cada concepto y el total:
        ``{retroactivo_bonificacion_servicios, retroactivo_bonificacion_recreacion,
        retroactivo_prima_vacaciones, retroactivo_vacaciones, retroactivo_prima_navidad,
        retroactivo_prima_servicios, retroactivo_cesantias, retroactivo_intereses_cesantias,
        total_retroactivo_prestaciones, desglose}``
    """
    # Determinar nivel (Dto. 473/2022)
    es_nivel_alto_ant = salario_anterior > (smlmv * 2)
    es_nivel_alto_new = salario_nuevo > (smlmv * 2)

    # Doceavas anteriores y nuevas para efecto cascada
    doceavas_ant = calcular_doceavas_prestaciones(
        salario_anterior, auxilio_transporte_anterior, otros_factores_anterior, smlmv,
    )
    doceavas_new = calcular_doceavas_prestaciones(
        salario_nuevo, auxilio_transporte_nuevo, otros_factores_nuevo, smlmv,
    )

    desglose: dict[str, dict[str, Any]] = {}
    totales: dict[str, Decimal] = {}

    # ── Bonificación por servicios prestados ──
    if 'bonificacion_servicios' in prestaciones_pagadas:
        p = prestaciones_pagadas['bonificacion_servicios']
        dias = p['dias_periodo']
        val_ant = calcular_bonificacion_servicios_proporcional(
            salario_anterior, otros_factores_anterior, es_nivel_alto_ant, dias,
        )
        val_new = calcular_bonificacion_servicios_proporcional(
            salario_nuevo, otros_factores_nuevo, es_nivel_alto_new, dias,
        )
        diff = val_new - val_ant
        desglose['bonificacion_servicios'] = {
            'valor_anterior': val_ant, 'valor_nuevo': val_new,
            'diferencia': diff, 'dias_periodo': dias,
        }
        totales['retroactivo_bonificacion_servicios'] = diff

    # ── Bonificación especial de recreación ──
    if 'bonificacion_recreacion' in prestaciones_pagadas:
        p = prestaciones_pagadas['bonificacion_recreacion']
        dias = p['dias_periodo']
        base_pv_ant = (salario_anterior + auxilio_transporte_anterior
                       + doceavas_ant['doceava_bonificacion']
                       + doceavas_ant['doceava_prima_servicios'])
        base_pv_new = (salario_nuevo + auxilio_transporte_nuevo
                       + doceavas_new['doceava_bonificacion']
                       + doceavas_new['doceava_prima_servicios'])
        val_ant = calcular_bonificacion_recreacion_proporcional(base_pv_ant, dias)
        val_new = calcular_bonificacion_recreacion_proporcional(base_pv_new, dias)
        diff = val_new - val_ant
        desglose['bonificacion_recreacion'] = {
            'valor_anterior': val_ant, 'valor_nuevo': val_new,
            'diferencia': diff, 'dias_periodo': dias,
        }
        totales['retroactivo_bonificacion_recreacion'] = diff

    # ── Prima de vacaciones ──
    if 'prima_vacaciones' in prestaciones_pagadas:
        p = prestaciones_pagadas['prima_vacaciones']
        dias = p['dias_periodo']
        val_ant = calcular_prima_vacaciones_proporcional(
            salario_anterior, auxilio_transporte_anterior,
            doceavas_ant['doceava_bonificacion'], doceavas_ant['doceava_prima_servicios'], dias,
        )
        val_new = calcular_prima_vacaciones_proporcional(
            salario_nuevo, auxilio_transporte_nuevo,
            doceavas_new['doceava_bonificacion'], doceavas_new['doceava_prima_servicios'], dias,
        )
        diff = val_new - val_ant
        desglose['prima_vacaciones'] = {
            'valor_anterior': val_ant, 'valor_nuevo': val_new,
            'diferencia': diff, 'dias_periodo': dias,
        }
        totales['retroactivo_prima_vacaciones'] = diff

    # ── Vacaciones (15 d. hábiles/año = salario/24 × días proporcionales) ──
    if 'vacaciones' in prestaciones_pagadas:
        p = prestaciones_pagadas['vacaciones']
        dias = p['dias_periodo']
        dias_vac = Decimal(str(dias)) * Decimal('15') / Decimal('360')
        val_ant = (salario_anterior / 24 * dias_vac).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        val_new = (salario_nuevo / 24 * dias_vac).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        diff = val_new - val_ant
        desglose['vacaciones'] = {
            'valor_anterior': val_ant, 'valor_nuevo': val_new,
            'diferencia': diff, 'dias_periodo': dias,
        }
        totales['retroactivo_vacaciones'] = diff

    # ── Prima de navidad ──
    if 'prima_navidad' in prestaciones_pagadas:
        p = prestaciones_pagadas['prima_navidad']
        dias = p['dias_periodo']
        val_ant = calcular_prima_navidad_proporcional(
            salario_anterior,
            auxilio_transporte_anterior + otros_factores_anterior,
            doceavas_ant['doceava_bonificacion'],
            doceavas_ant['doceava_prima_servicios'],
            doceavas_ant['doceava_prima_vacaciones'],
            dias,
        )
        val_new = calcular_prima_navidad_proporcional(
            salario_nuevo,
            auxilio_transporte_nuevo + otros_factores_nuevo,
            doceavas_new['doceava_bonificacion'],
            doceavas_new['doceava_prima_servicios'],
            doceavas_new['doceava_prima_vacaciones'],
            dias,
        )
        diff = val_new - val_ant
        desglose['prima_navidad'] = {
            'valor_anterior': val_ant, 'valor_nuevo': val_new,
            'diferencia': diff, 'dias_periodo': dias,
        }
        totales['retroactivo_prima_navidad'] = diff

    # ── Prima de servicios ──
    if 'prima_servicios' in prestaciones_pagadas:
        p = prestaciones_pagadas['prima_servicios']
        dias = p['dias_periodo']
        val_ant = calcular_prima_servicios_proporcional(
            salario_anterior, auxilio_transporte_anterior,
            otros_factores_anterior, doceavas_ant['doceava_bonificacion'], dias,
        )
        val_new = calcular_prima_servicios_proporcional(
            salario_nuevo, auxilio_transporte_nuevo,
            otros_factores_nuevo, doceavas_new['doceava_bonificacion'], dias,
        )
        diff = val_new - val_ant
        desglose['prima_servicios'] = {
            'valor_anterior': val_ant, 'valor_nuevo': val_new,
            'diferencia': diff, 'dias_periodo': dias,
        }
        totales['retroactivo_prima_servicios'] = diff

    # ── Cesantías ──
    if 'cesantias' in prestaciones_pagadas:
        p = prestaciones_pagadas['cesantias']
        dias = p['dias_periodo']
        val_ant = calcular_cesantias_proporcional(
            salario_anterior, auxilio_transporte_anterior, otros_factores_anterior,
            doceavas_ant['doceava_bonificacion'], doceavas_ant['doceava_prima_servicios'],
            doceavas_ant['doceava_prima_vacaciones'], doceavas_ant['doceava_prima_navidad'],
            dias,
        )
        val_new = calcular_cesantias_proporcional(
            salario_nuevo, auxilio_transporte_nuevo, otros_factores_nuevo,
            doceavas_new['doceava_bonificacion'], doceavas_new['doceava_prima_servicios'],
            doceavas_new['doceava_prima_vacaciones'], doceavas_new['doceava_prima_navidad'],
            dias,
        )
        diff = val_new - val_ant
        desglose['cesantias'] = {
            'valor_anterior': val_ant, 'valor_nuevo': val_new,
            'diferencia': diff, 'dias_periodo': dias,
        }
        totales['retroactivo_cesantias'] = diff

    # ── Intereses sobre cesantías ──
    if 'intereses_cesantias' in prestaciones_pagadas:
        p = prestaciones_pagadas['intereses_cesantias']
        dias = p['dias_periodo']
        # Recalcular cesantías con ambos salarios para obtener intereses
        ces_ant = calcular_cesantias_proporcional(
            salario_anterior, auxilio_transporte_anterior, otros_factores_anterior,
            doceavas_ant['doceava_bonificacion'], doceavas_ant['doceava_prima_servicios'],
            doceavas_ant['doceava_prima_vacaciones'], doceavas_ant['doceava_prima_navidad'],
            dias,
        )
        ces_new = calcular_cesantias_proporcional(
            salario_nuevo, auxilio_transporte_nuevo, otros_factores_nuevo,
            doceavas_new['doceava_bonificacion'], doceavas_new['doceava_prima_servicios'],
            doceavas_new['doceava_prima_vacaciones'], doceavas_new['doceava_prima_navidad'],
            dias,
        )
        val_ant = calcular_intereses_cesantias_proporcional(ces_ant, dias)
        val_new = calcular_intereses_cesantias_proporcional(ces_new, dias)
        diff = val_new - val_ant
        desglose['intereses_cesantias'] = {
            'valor_anterior': val_ant, 'valor_nuevo': val_new,
            'diferencia': diff, 'dias_periodo': dias,
        }
        totales['retroactivo_intereses_cesantias'] = diff

    total = sum(totales.values())

    result: dict[str, Any] = {
        **{k: v for k, v in totales.items()},
        'total_retroactivo_prestaciones': total,
        'desglose': desglose,
    }
    return result
