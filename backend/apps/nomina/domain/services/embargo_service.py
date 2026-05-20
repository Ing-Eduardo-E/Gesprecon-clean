"""
SERVICIO DE CÁLCULO DE EMBARGOS - SECTOR PÚBLICO COLOMBIA
Sistema de Gestión de Nómina para Entidades Públicas

Implementa la normativa colombiana para embargos:
- Código Sustantivo del Trabajo (CST)
- Código de Procedimiento Civil
- Ley 1527 de 2012 (Libranzas)

Replicado de: temp_nomina_repo/shared/novedadesTypes.ts
"""
from decimal import Decimal
from typing import Literal, TypedDict

from ..constants.nomina_constants import PRIORIDAD_EMBARGOS

# ============================================
# TIPOS DE DATOS
# ============================================

class EmbargoEfectivoResult(TypedDict):
    """Resultado del cálculo de embargo efectivo"""
    valor: int
    motivo: str


class ValidacionLibranzaResult(TypedDict):
    """Resultado de validación de libranza"""
    es_valido: bool
    valor_maximo: int
    motivo: str


# ============================================
# TOPES LEGALES COLOMBIA
# ============================================

class TopesEmbargos:
    """
    Topes legales para embargos (Colombia)
    
    Orden de prioridad según CST y Código de Procedimiento Civil:
    1. Embargo por alimentos: Hasta 50% del salario (incluye SMLMV)
    2. Embargo cooperativa: 1/5 del excedente sobre SMLMV
    3. Embargo civil: 1/5 del excedente sobre SMLMV
    
    El salario mínimo es INEMBARGABLE para civiles y cooperativas,
    pero SÍ es embargable por alimentos.
    """
    ALIMENTOS_PORCENTAJE_MAX: Decimal = Decimal('0.50')
    CIVIL_SALARIO_MINIMO_INEMBARGABLE: bool = True
    CIVIL_PORCENTAJE_EXCEDENTE: Decimal = Decimal('0.20')  # 1/5 parte
    
    # Prioridades
    PRIORIDAD_ALIMENTOS: int = 1
    PRIORIDAD_COOPERATIVA: int = 2
    PRIORIDAD_CIVIL: int = 3


TOPES_EMBARGOS = TopesEmbargos()


class TopesLibranzas:
    """
    Topes legales para libranzas (Colombia) - Ley 1527/2012
    
    La Ley de Libranzas establece:
    - El descuento no puede exceder el 50% del salario neto
    - Salario neto = devengado - deducciones obligatorias (salud, pensión, FSP)
    - Se puede descontar de: salario, prestaciones sociales, pensiones
    - Requiere autorización expresa y escrita del trabajador
    - El empleador está obligado a descontar si hay libranza válida
    """
    PORCENTAJE_MAX_SALARIO: Decimal = Decimal('0.50')
    DESPUES_OBLIGATORIOS: bool = True
    PORCENTAJE_DEDUCCIONES_OBLIGATORIAS: Decimal = Decimal('0.08')  # Aprox 8% (salud + pensión)


TOPES_LIBRANZAS = TopesLibranzas()


# ============================================
# TIPOS DE LIBRANZAS
# ============================================

TIPOS_LIBRANZAS: list[str] = [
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


# ============================================
# FUNCIONES DE CÁLCULO DE EMBARGOS
# ============================================

def calcular_embargo_efectivo(
    salario_neto: int,
    smlmv: int,
    tipo_embargo: Literal['alimentos', 'cooperativa', 'civil'],
    valor_solicitado: int,
    embargos_anteriores: int = 0
) -> EmbargoEfectivoResult:
    """
    Calcula el embargo aplicable según tipo y prioridad.
    
    Implementa las reglas del Código Sustantivo del Trabajo y Código de Procedimiento Civil:
    
    - Embargo por alimentos: hasta 50% del salario (incluye SMLMV)
    - Embargo civil/cooperativa: 1/5 (20%) del excedente sobre SMLMV
    
    Args:
        salario_neto: Salario neto después de deducciones obligatorias
        smlmv: Salario mínimo legal mensual vigente
        tipo_embargo: Tipo de embargo (alimentos, cooperativa, civil)
        valor_solicitado: Valor del embargo solicitado
        embargos_anteriores: Total de embargos de mayor prioridad ya aplicados
        
    Returns:
        Diccionario con valor efectivo a descontar y motivo
    """
    # Salario disponible después de embargos de mayor prioridad
    salario_disponible = salario_neto - embargos_anteriores
    
    if tipo_embargo == 'alimentos':
        # Embargo por alimentos: hasta 50% del salario neto
        tope_alimentos = int(salario_neto * float(TOPES_EMBARGOS.ALIMENTOS_PORCENTAJE_MAX))
        valor_efectivo = min(valor_solicitado, tope_alimentos - embargos_anteriores)
        
        if valor_efectivo <= 0:
            return {
                'valor': 0,
                'motivo': 'Embargos anteriores ya alcanzan el tope de 50%'
            }
        
        return {
            'valor': max(0, valor_efectivo),
            'motivo': (
                f'Limitado al 50% del salario neto (${tope_alimentos:,.0f})'
                if valor_efectivo < valor_solicitado
                else 'Aplicado completo'
            )
        }
    
    # Para embargo civil o cooperativa
    # Solo se puede embargar 1/5 (20%) del excedente sobre el salario mínimo
    excedente_sobre_smlmv = max(0, salario_disponible - smlmv)
    
    if excedente_sobre_smlmv <= 0:
        return {
            'valor': 0,
            'motivo': 'Salario disponible no excede el SMLMV (inembargable)'
        }
    
    tope_excedente = int(excedente_sobre_smlmv * float(TOPES_EMBARGOS.CIVIL_PORCENTAJE_EXCEDENTE))
    valor_efectivo = min(valor_solicitado, tope_excedente)
    
    return {
        'valor': max(0, valor_efectivo),
        'motivo': (
            f'Limitado al 20% del excedente sobre SMLMV (${tope_excedente:,.0f})'
            if valor_efectivo < valor_solicitado
            else 'Aplicado completo'
        )
    }


def calcular_capacidad_libranza(
    salario_neto: int,
    deducciones_obligatorias: int,
    libranzas_actuales: int = 0
) -> ValidacionLibranzaResult:
    """
    Calcula la capacidad de endeudamiento por libranza según Ley 1527/2012.
    
    La libranza puede ser hasta el 50% del salario neto después de deducciones obligatorias.
    
    Args:
        salario_neto: Salario neto del empleado
        deducciones_obligatorias: Total de deducciones obligatorias (salud, pensión, FSP)
        libranzas_actuales: Total de libranzas ya descontadas
        
    Returns:
        Diccionario con validación y capacidad máxima
    """
    # Base para cálculo de libranza
    base_libranza = salario_neto - deducciones_obligatorias
    
    # Máximo permitido: 50% de la base
    maximo_libranza = int(base_libranza * float(TOPES_LIBRANZAS.PORCENTAJE_MAX_SALARIO))
    
    # Capacidad disponible
    capacidad_disponible = maximo_libranza - libranzas_actuales
    
    if capacidad_disponible <= 0:
        return {
            'es_valido': False,
            'valor_maximo': 0,
            'motivo': 'Ya alcanzó el tope del 50% para libranzas'
        }
    
    return {
        'es_valido': True,
        'valor_maximo': capacidad_disponible,
        'motivo': f'Capacidad disponible: ${capacidad_disponible:,.0f}'
    }


def ordenar_embargos_por_prioridad(
    embargos: list[dict]
) -> list[dict]:
    """
    Ordena los embargos por prioridad legal.
    
    Orden:
    1. Alimentos (prioridad 1)
    2. Cooperativa (prioridad 2)
    3. Civil (prioridad 3)
    
    Args:
        embargos: Lista de embargos con tipo y valor
        
    Returns:
        Lista ordenada por prioridad
    """
    prioridad_map = {
        'alimentos': PRIORIDAD_EMBARGOS.ALIMENTOS,
        'cooperativa': PRIORIDAD_EMBARGOS.COOPERATIVA,
        'civil': PRIORIDAD_EMBARGOS.CIVIL,
    }
    
    return sorted(
        embargos,
        key=lambda e: prioridad_map.get(e.get('tipo', 'civil'), 99)
    )


def calcular_total_embargos(
    salario_neto: int,
    smlmv: int,
    embargos: list[dict]
) -> dict[str, int]:
    """
    Calcula el total de embargos aplicables respetando prioridades y topes.
    
    Args:
        salario_neto: Salario neto del empleado
        smlmv: Salario mínimo legal mensual vigente
        embargos: Lista de embargos con tipo, valor y otros datos
        
    Returns:
        Diccionario con total por tipo de embargo y total general
    """
    # Ordenar por prioridad
    embargos_ordenados = ordenar_embargos_por_prioridad(embargos)
    
    resultado = {
        'embargo_alimentos': 0,
        'embargo_cooperativa': 0,
        'embargo_civil': 0,
        'total': 0,
    }
    
    total_aplicado = 0
    
    for embargo in embargos_ordenados:
        tipo = embargo.get('tipo', 'civil')
        valor = embargo.get('valor', 0)
        
        efectivo = calcular_embargo_efectivo(
            salario_neto=salario_neto,
            smlmv=smlmv,
            tipo_embargo=tipo,
            valor_solicitado=valor,
            embargos_anteriores=total_aplicado
        )
        
        if tipo == 'alimentos':
            resultado['embargo_alimentos'] += efectivo['valor']
        elif tipo == 'cooperativa':
            resultado['embargo_cooperativa'] += efectivo['valor']
        else:
            resultado['embargo_civil'] += efectivo['valor']
        
        total_aplicado += efectivo['valor']
    
    resultado['total'] = total_aplicado
    
    return resultado


# ============================================
# REGLAS DE INCAPACIDADES
# ============================================

class ReglasIncapacidadEG:
    """Reglas para Incapacidad por Enfermedad General"""
    DIAS_EMPLEADOR: int = 2              # Primeros 2 días paga empleador
    PORCENTAJE_PAGO: Decimal = Decimal('0.6667')  # 66.67%
    DIAS_MAX_EPS: int = 180
    DIAS_MAX_FONDO_PENSION: int = 360


class ReglasIncapacidadATEL:
    """Reglas para Incapacidad por Accidente de Trabajo / Enfermedad Laboral"""
    DIAS_EMPLEADOR: int = 0              # ARL paga desde día 1
    PORCENTAJE_PAGO: Decimal = Decimal('1.0')  # 100%
    DIAS_MAX_ARL: int = 180
    PRORROGA_MAXIMA: int = 360


REGLAS_INCAPACIDADES = {
    'EG': ReglasIncapacidadEG(),
    'AT': ReglasIncapacidadATEL(),
    'EL': ReglasIncapacidadATEL(),
}


# ============================================
# REGLAS DE AUXILIOS EN LICENCIAS
# ============================================

class ReglasAuxiliosEnLicencias:
    """
    Reglas para suspensión/mantenimiento de auxilios durante licencias
    """
    # Licencias que SUSPENDEN el auxilio de transporte (empleado no se desplaza)
    LICENCIAS_SUSPENDEN_TRANSPORTE: list[str] = [
        'licencia_maternidad',
        'licencia_paternidad',
        'licencia_no_remunerada',
        'incapacidad_eg',
        'incapacidad_at',
        'incapacidad_el',
        'vacaciones',
        'suspension',
        'huelga',
    ]
    
    # Licencias que SUSPENDEN el subsidio de alimentación
    LICENCIAS_SUSPENDEN_ALIMENTACION: list[str] = [
        'licencia_no_remunerada',
        'suspension',
        'huelga',
    ]
    
    # Licencias que MANTIENEN el subsidio de alimentación
    LICENCIAS_MANTIENEN_ALIMENTACION: list[str] = [
        'licencia_maternidad',
        'licencia_paternidad',
        'licencia_luto',
        'licencia_calamidad',
        'incapacidad_eg',
        'incapacidad_at',
        'incapacidad_el',
    ]


REGLAS_AUXILIOS_EN_LICENCIAS = ReglasAuxiliosEnLicencias()


def licencia_suspende_transporte(tipo_novedad: str) -> bool:
    """Verifica si una licencia suspende el auxilio de transporte"""
    return tipo_novedad in REGLAS_AUXILIOS_EN_LICENCIAS.LICENCIAS_SUSPENDEN_TRANSPORTE


def licencia_suspende_alimentacion(tipo_novedad: str) -> bool:
    """Verifica si una licencia suspende el subsidio de alimentación"""
    return tipo_novedad in REGLAS_AUXILIOS_EN_LICENCIAS.LICENCIAS_SUSPENDEN_ALIMENTACION


def licencia_mantiene_alimentacion(tipo_novedad: str) -> bool:
    """Verifica si una licencia mantiene el subsidio de alimentación"""
    return tipo_novedad in REGLAS_AUXILIOS_EN_LICENCIAS.LICENCIAS_MANTIENEN_ALIMENTACION


def es_licencia_remunerada_completa(tipo_novedad: str) -> bool:
    """Verifica si es una licencia con remuneración completa (100%)"""
    licencias_remuneradas = [
        'licencia_maternidad',
        'licencia_paternidad',
        'licencia_luto',
        'licencia_calamidad',
        'licencia_remunerada',
    ]
    return tipo_novedad in licencias_remuneradas
