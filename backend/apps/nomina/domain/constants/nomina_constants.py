"""
CONSTANTES Y PARÁMETROS COLOMBIA 2025
Sistema de Gestión de Nómina para Entidades Públicas

⚠️ IMPORTANTE: Este sistema está diseñado para el SECTOR PÚBLICO colombiano
(Personerías, Alcaldías, Concejos, Gobernaciones, etc.)

Normatividad aplicable:
- Decreto Ley 1045 de 1978 (Régimen Prestacional)
- Decreto 2351 de 2014 / Decreto 2278 de 2018 (Prima de Servicios)
- Decreto 330 de 2018 (Prima de Navidad, Bonificación Recreación)
- Decreto 473 de 2022 (Bonificación por Servicios Prestados)
- Ley 50 de 1990 (Cesantías e Intereses)

DIFERENCIAS CON SECTOR PRIVADO:
- ICBF y SENA NO están exonerados (Ley 1607/2012 no aplica)
- Aportes adicionales: ESAP (0.5%) y Ministerio de Educación (1%)
- Prestaciones especiales: Bonificación servicios, Prima vacaciones, Bonificación recreación

Replicado de: temp_nomina_repo/shared/constants.ts
"""
from dataclasses import dataclass
from decimal import Decimal

# ============================================
# PARÁMETROS BASE COLOMBIA 2025
# ============================================

@dataclass(frozen=True)
class Parametros2025:
    """
    Parámetros legales Colombia 2025

    Fuentes:
    - Decreto 2089 del 31/12/2024: SMLMV = $1,423,500
    - Decreto 2088 del 31/12/2024: Auxilio transporte = $200,000
    - Resolución DIAN 187/2024: UVT = $49,799
    - Decreto 2231/2022: Auxilio conectividad = mismo valor que transporte
    - Decreto 620/2025: Umbral bonificación servicios territoriales = $2,774,076
    """
    SMLMV: int = 1_423_500
    AUXILIO_TRANSPORTE: int = 200_000
    AUXILIO_CONECTIVIDAD_DIGITAL: int = 200_000    # Mismo valor (Decreto 2231/2022)
    UVT: int = 49_799
    SUBSIDIO_ALIMENTACION: int = 0                 # Lo define cada entidad; 0 = sin subsidio
    TOPE_MAXIMO_IBC_SMLMV: int = 25
    TOPE_MINIMO_IBC_SMLMV: int = 1
    TOPE_MAXIMO_IBC: int = 35_587_500              # 25 × $1,423,500
    TOPE_MINIMO_IBC: int = 1_423_500               # 1 × $1,423,500
    AUXILIO_TRANSPORTE_TOPE_SMLMV: int = 2         # Aplica hasta 2 SMLMV ($2,847,000)
    # Decreto 473/2022 + Decreto 620/2025 — Territorialies:
    # Si (asig_básica + gastos_rep) <= umbral → 50%; si > umbral → 35%
    UMBRAL_BONIFICACION_SERVICIOS: int = 2_774_076  # Decreto 620/2025


PARAMETROS_2025 = Parametros2025()


@dataclass(frozen=True)
class Parametros2026:
    """
    Parámetros legales Colombia 2026

    Fuentes:
    - Decretos 1469/1470 del 29/12/2025: SMLMV = $1,750,905 (+23.02%)
    - Decreto 1470 del 29/12/2025: Auxilio transporte = $249,095
    - Resolución DIAN 178/2025: UVT = $49,799 (2025; 2026 pendiente DIAN)
    - Decreto 2231/2022: Auxilio conectividad = mismo valor que transporte
    - Umbral bonificación 2026: $3,411,263 estimado (+23.02% sobre 2025)
      ⚠️ PROVISIONAL — actualizar con decreto salarios territoriales 2026
    """
    SMLMV: int = 1_750_905              # Decreto 1469/2025 (corregido: era 1_750_900)
    AUXILIO_TRANSPORTE: int = 249_095
    AUXILIO_CONECTIVIDAD_DIGITAL: int = 249_095   # Mismo valor (Decreto 2231/2022)
    UVT: int = 54_000                              # Provisional — actualizar con Resolución DIAN 2026
    SUBSIDIO_ALIMENTACION: int = 0                 # Lo define cada entidad; 0 = sin subsidio
    TOPE_MAXIMO_IBC_SMLMV: int = 25
    TOPE_MINIMO_IBC_SMLMV: int = 1
    TOPE_MAXIMO_IBC: int = 43_772_625              # 25 × $1,750,905
    TOPE_MINIMO_IBC: int = 1_750_905               # 1 × $1,750,905
    AUXILIO_TRANSPORTE_TOPE_SMLMV: int = 2         # Aplica hasta 2 SMLMV ($3,501,810)
    # Umbral 2026 = $2,774,076 × (1,750,905 / 1,423,500) ≈ $3,411,263
    # ⚠️ PROVISIONAL — confirmar con decreto salarios territoriales 2026
    UMBRAL_BONIFICACION_SERVICIOS: int = 3_411_263  # Estimado 2026


PARAMETROS_2026 = Parametros2026()


def get_parametros_por_anio(anio: int):
    """
    DEPRECADO — No usar en lógica de producción.

    Esta función existía como fallback cuando no había parámetros en BD.
    El patrón de fallback fue eliminado: si no existe ParametroNomina para
    la empresa+vigencia, se lanza ValidationError con mensaje claro.

    Esta función se mantiene únicamente como referencia documental de los
    valores legales colombianos por año. No se llama desde ningún use case.
    """
    import warnings
    warnings.warn(
        "get_parametros_por_anio() está deprecada y no debe usarse en producción. "
        "Use ParametroNomina.objects.filter(empresa=..., vigencia=...) en su lugar.",
        DeprecationWarning,
        stacklevel=2,
    )
    if anio >= 2026:
        return PARAMETROS_2026
    return PARAMETROS_2025


# ============================================
# PORCENTAJES DE SEGURIDAD SOCIAL
# ============================================

class PorcentajesSeguridadSocial:
    """Porcentajes de seguridad social Colombia 2025"""
    
    # Aportes Empleado
    SALUD_EMPLEADO: Decimal = Decimal('0.04')      # 4%
    PENSION_EMPLEADO: Decimal = Decimal('0.04')    # 4%
    
    # Aportes Empleador
    SALUD_EMPLEADOR: Decimal = Decimal('0.085')    # 8.5%
    PENSION_EMPLEADOR: Decimal = Decimal('0.12')   # 12%
    
    # Fondo de Solidaridad Pensional
    FSP: Decimal = Decimal('0.01')                 # 1% si salario > 4 SMLMV
    FSP_TOPE_SMLMV: int = 4
    FSP_ADICIONAL_TOPE_SMLMV: int = 16
    
    # Parafiscales
    CAJA_COMPENSACION: Decimal = Decimal('0.04')   # 4%
    ICBF: Decimal = Decimal('0.03')                # 3%
    SENA: Decimal = Decimal('0.005')               # 0.5% (Tarifa especial sector público)
    ICBF_SENA_EXONERACION_TOPE_SMLMV: int = 10
    
    # Aportes especiales Sector Público
    ESAP: Decimal = Decimal('0.005')               # 0.5% - Escuela Superior de Administración Pública
    MINISTERIO_EDUCACION: Decimal = Decimal('0.01')  # 1% - Aporte a Educación Superior


PORCENTAJES_SEGURIDAD_SOCIAL = PorcentajesSeguridadSocial()


# ============================================
# PORCENTAJES DE CLASE DE RIESGO ARL
# ============================================

PORCENTAJES_ARL: dict[str, Decimal] = {
    'I': Decimal('0.00522'),     # 0.522%
    'II': Decimal('0.01044'),    # 1.044%
    'III': Decimal('0.02436'),   # 2.436%
    'IV': Decimal('0.04350'),    # 4.350%
    'V': Decimal('0.06960'),     # 6.960%
}


# ============================================
# RECARGOS DE HORAS EXTRAS Y TRABAJO NOCTURNO
# ============================================

class Recargos:
    """Recargos legales de horas extras y trabajo nocturno"""
    HORA_EXTRA_DIURNA: Decimal = Decimal('1.25')               # 25%
    HORA_EXTRA_NOCTURNA: Decimal = Decimal('1.75')             # 75%
    HORA_EXTRA_DOMINICAL_DIURNA: Decimal = Decimal('2.00')     # 100%
    HORA_EXTRA_DOMINICAL_NOCTURNA: Decimal = Decimal('2.50')   # 150%
    RECARGO_NOCTURNO: Decimal = Decimal('0.35')                # 35%
    RECARGO_DOMINICAL_FESTIVO: Decimal = Decimal('0.75')       # 75%


RECARGOS = Recargos()


# ============================================
# CONSTANTES DE TIEMPO
# ============================================

HORAS_MES: int = 240
DIAS_MES: int = 30
DIAS_ANIO: int = 360


# ============================================
# PRESTACIONES SOCIALES
# ============================================

class Prestaciones:
    """
    Parámetros para cálculo de prestaciones sociales — Sector Público colombiano

    Normativa: Decreto Ley 1045/1978, Decreto 330/2018, Decreto 473/2022
    """
    # Tasas de interés
    INTERESES_CESANTIAS: Decimal = Decimal('0.12')  # 12% anual — Ley 50/1990

    # Días de cada prestación (sobre mes laboral de 30 días)
    # Sector PÚBLICO: prima de servicios se paga UNA VEZ al año (≠ sector privado)
    PRIMA_SERVICIOS_DIAS: int = 15      # 15 días por AÑO (jul1-jun30)
    PRIMA_NAVIDAD_DIAS: int = 30        # 30 días = 1 mes de salario por año
    PRIMA_DIAS: int = 30                # Alias de PRIMA_NAVIDAD_DIAS (compatibilidad)
    VACACIONES_DIAS: int = 15           # 15 días hábiles por año de servicio
    PRIMA_VACACIONES_DIAS: int = 15     # 15 días (D.L. 1045/1978 Art. 25)
    BONIFICACION_RECREACION_DIAS: int = 2  # 2 días de asignación básica (D. 330/2018)

    # Constantes de tiempo (duplican módulo-nivel para acceso uniforme)
    DIAS_ANIO: int = 360                # Año laboral colombiano
    DIAS_MES: int = 30                  # Mes laboral colombiano

    # Aliases mantenidos para compatibilidad con código existente
    CESANTIAS_MESES: int = 12
    PRIMA_SERVICIOS_MESES: int = 12
    VACACIONES_DIVISOR: int = 24
    DIAS_VACACIONES_ANUALES: int = 15

    # ---------------------------------------------------------------
    # RATIOS LEGALES ESTRUCTURALES — fijados por ley, no cambian año a año
    # ---------------------------------------------------------------
    TOPE_MAXIMO_IBC_SMLMV: int = 25        # IBC máximo = 25 SMLMV (cotización SS)
    TOPE_MINIMO_IBC_SMLMV: int = 1         # IBC mínimo = 1 SMLMV
    AUXILIO_TRANSPORTE_TOPE_SMLMV: int = 2  # Auxilio aplica hasta 2 SMLMV


PRESTACIONES = Prestaciones()


# ============================================
# SALARIO INTEGRAL
# ============================================

class SalarioIntegral:
    """Parámetros para salario integral"""
    FACTOR: Decimal = Decimal('1.3')
    PORCENTAJE_SALARIO: Decimal = Decimal('0.70')       # 70%
    PORCENTAJE_PRESTACIONAL: Decimal = Decimal('0.30')  # 30%


SALARIO_INTEGRAL = SalarioIntegral()


# ============================================
# TABLA DE RETENCIÓN EN LA FUENTE 2025 (Procedimiento 1)
# ============================================

@dataclass
class RangoRetencion:
    """Rango de la tabla de retención en la fuente"""
    desde: float
    hasta: float
    tarifa: Decimal
    base: Decimal


TABLA_RETENCION_FUENTE: list[RangoRetencion] = [
    RangoRetencion(desde=0, hasta=95, tarifa=Decimal('0'), base=Decimal('0')),
    RangoRetencion(desde=95, hasta=150, tarifa=Decimal('0.19'), base=Decimal('0')),
    RangoRetencion(desde=150, hasta=360, tarifa=Decimal('0.28'), base=Decimal('10.45')),
    RangoRetencion(desde=360, hasta=640, tarifa=Decimal('0.33'), base=Decimal('69.25')),
    RangoRetencion(desde=640, hasta=945, tarifa=Decimal('0.35'), base=Decimal('161.65')),
    RangoRetencion(desde=945, hasta=2300, tarifa=Decimal('0.37'), base=Decimal('268.40')),
    RangoRetencion(desde=2300, hasta=float('inf'), tarifa=Decimal('0.39'), base=Decimal('769.75')),
]


# ============================================
# FESTIVOS COLOMBIA 2025
# ============================================

@dataclass
class Festivo:
    """Día festivo"""
    fecha: str
    descripcion: str


FESTIVOS_2025: list[Festivo] = [
    Festivo(fecha='2025-01-01', descripcion='Año Nuevo'),
    Festivo(fecha='2025-01-06', descripcion='Día de los Reyes Magos'),
    Festivo(fecha='2025-03-24', descripcion='Día de San José'),
    Festivo(fecha='2025-04-17', descripcion='Jueves Santo'),
    Festivo(fecha='2025-04-18', descripcion='Viernes Santo'),
    Festivo(fecha='2025-05-01', descripcion='Día del Trabajo'),
    Festivo(fecha='2025-06-02', descripcion='Ascensión del Señor'),
    Festivo(fecha='2025-06-23', descripcion='Corpus Christi'),
    Festivo(fecha='2025-06-30', descripcion='Sagrado Corazón de Jesús'),
    Festivo(fecha='2025-07-20', descripcion='Día de la Independencia'),
    Festivo(fecha='2025-08-07', descripcion='Batalla de Boyacá'),
    Festivo(fecha='2025-08-18', descripcion='Asunción de la Virgen'),
    Festivo(fecha='2025-10-13', descripcion='Día de la Raza'),
    Festivo(fecha='2025-11-03', descripcion='Todos los Santos'),
    Festivo(fecha='2025-11-17', descripcion='Independencia de Cartagena'),
    Festivo(fecha='2025-12-08', descripcion='Inmaculada Concepción'),
    Festivo(fecha='2025-12-25', descripcion='Navidad'),
]


# ============================================
# VALIDACIONES
# ============================================

class Validaciones:
    """Límites y validaciones legales"""
    MAX_DIAS_INCAPACIDAD: int = 180
    MAX_HORAS_EXTRAS_DIARIAS: int = 2
    MAX_HORAS_EXTRAS_SEMANALES: int = 12
    MAX_EMBARGO_PORCENTAJE: Decimal = Decimal('0.50')  # 50% del excedente de 1 SMLMV
    MIN_DIAS_VACACIONES_CONTINUOS: int = 6
    MAX_ANIOS_RETROACTIVO: int = 3


VALIDACIONES = Validaciones()


# ============================================
# ROLES Y PERMISOS
# ============================================

class Roles:
    """Roles de usuario del sistema de nómina"""
    ADMIN: str = 'admin'
    JEFE_NOMINA: str = 'jefe_nomina'
    AUXILIAR: str = 'auxiliar'
    CONSULTA: str = 'consulta'


ROLES = Roles()

PERMISOS_POR_ROL: dict[str, list[str]] = {
    ROLES.ADMIN: ['*'],  # Acceso total
    ROLES.JEFE_NOMINA: [
        'nomina.liquidar',
        'nomina.aprobar',
        'reportes.generar',
        'empleados.ver',
        'empleados.editar',
        'novedades.registrar',
        'novedades.ver',
        'prestaciones.ver',
        'retroactivos.crear',
        'retroactivos.aprobar',
        'liquidacion_contrato.crear',
        'liquidacion_contrato.aprobar',
    ],
    ROLES.AUXILIAR: [
        'novedades.registrar',
        'novedades.ver',
        'empleados.ver',
        'reportes.ver',
        'prestaciones.ver',
    ],
    ROLES.CONSULTA: [
        'reportes.ver',
        'empleados.ver',
        'prestaciones.ver',
    ],
}


# ============================================
# TIPOS DE NOVEDADES
# ============================================

class TiposNovedad:
    """Tipos de novedad completos según clasificación de manuales de nómina colombianos"""
    
    # 1. VINCULACIÓN Y RETIRO (Situación Laboral)
    INGRESO = 'ingreso'
    RETIRO = 'retiro'
    TRASLADO_CARGO = 'traslado_cargo'
    ENCARGO = 'encargo'
    ASCENSO = 'ascenso'
    NOMBRAMIENTO = 'nombramiento'
    
    # 2. AUSENTISMOS Y LICENCIAS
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
    
    # 3. DEVENGOS Y PAGOS ADICIONALES
    HORAS_EXTRAS = 'horas_extras'
    RECARGO_NOCTURNO = 'recargo_nocturno'
    RECARGO_DOMINICAL = 'recargo_dominical'
    RECARGO_FESTIVO = 'recargo_festivo'
    COMISION = 'comision'
    BONIFICACION = 'bonificacion'
    PRIMA_TECNICA = 'prima_tecnica'
    BONIFICACION_SERVICIOS = 'bonificacion_servicios'
    PUNTOS_SALARIALES = 'puntos_salariales'
    VIATICOS = 'viaticos'
    AUXILIO_CONECTIVIDAD = 'auxilio_conectividad'
    AUXILIO_ALIMENTACION = 'auxilio_alimentacion'
    OTROS_DEVENGADOS = 'otros_devengados'
    
    # 4. DEDUCCIONES Y DESCUENTOS
    CAMBIO_EPS = 'cambio_eps'
    CAMBIO_AFP = 'cambio_afp'
    CAMBIO_CESANTIAS = 'cambio_cesantias'
    EMBARGO_ALIMENTOS = 'embargo_alimentos'
    EMBARGO_CIVIL = 'embargo_civil'
    EMBARGO_COOPERATIVA = 'embargo_cooperativa'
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
    DEDUCCION_VIVIENDA = 'deduccion_vivienda'
    DEDUCCION_SALUD = 'deduccion_salud'
    DEDUCCION_DEPENDIENTES = 'deduccion_dependientes'
    APORTE_VOLUNTARIO_PENSION = 'aporte_voluntario_pension'
    APORTE_AFC = 'aporte_afc'
    CUOTA_SINDICAL = 'cuota_sindical'
    SANCION_DISCIPLINARIA = 'sancion_disciplinaria'
    DESCUENTO_FONDO_EMPLEADOS = 'descuento_fondo_empleados'
    OTROS_DESCUENTOS = 'otros_descuentos'
    
    # 5. DATOS ADMINISTRATIVOS
    CAMBIO_CUENTA_BANCARIA = 'cambio_cuenta_bancaria'
    CAMBIO_SALARIO = 'cambio_salario'
    CAMBIO_CENTRO_COSTOS = 'cambio_centro_costos'
    CAMBIO_CARGO = 'cambio_cargo'


TIPOS_NOVEDAD = TiposNovedad()


# ============================================
# CLASIFICACIONES Y ESTADOS DE NOVEDADES
# ============================================

class ClasificacionOperativa:
    """Clasificación operativa de novedades"""
    FIJA = 'fija'              # Se repite cada período
    TEMPORAL = 'temporal'      # Ocurre una vez
    POR_CUOTAS = 'por_cuotas'  # Valor total diferido en pagos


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


# ============================================
# TIPOS DE HORA EXTRA
# ============================================

class TiposHoraExtra:
    """Tipos de hora extra y recargos"""
    HED = 'HED'    # Hora Extra Diurna (25%)
    HEN = 'HEN'    # Hora Extra Nocturna (75%)
    HEDD = 'HEDD'  # Hora Extra Dominical/Festivo Diurna (100%)
    HEDN = 'HEDN'  # Hora Extra Dominical/Festivo Nocturna (150%)
    RN = 'RN'      # Recargo Nocturno (35%)
    RDF = 'RDF'    # Recargo Dominical/Festivo (75%)


TIPOS_HORA_EXTRA = TiposHoraExtra()

PORCENTAJES_EXTRAS: dict[str, Decimal] = {
    'HED': Decimal('1.25'),
    'HEN': Decimal('1.75'),
    'HEDD': Decimal('2.00'),
    'HEDN': Decimal('2.50'),
    'RN': Decimal('0.35'),
    'RDF': Decimal('1.75'),
}


# ============================================
# PRIORIDAD DE EMBARGOS
# ============================================

class PrioridadEmbargos:
    """Prioridad legal para aplicación de embargos"""
    ALIMENTOS = 1     # Máxima prioridad, hasta 50%
    COOPERATIVA = 2   # Segunda prioridad
    CIVIL = 3         # Tercera prioridad


PRIORIDAD_EMBARGOS = PrioridadEmbargos()


# ============================================
# TIPOS QUE SUSPENDEN AUXILIO DE TRANSPORTE
# ============================================

TIPOS_SUSPENDEN_TRANSPORTE: list[str] = [
    'licencia_maternidad', 'LMA',
    'licencia_paternidad', 'LPA',
    'licencia_no_remunerada', 'LNR',
    'incapacidad_enfermedad_general', 'IEG', 'IEG_EMP', 'IEG_EPS',
    'incapacidad_eg',
    'incapacidad_at', 'IAT',
    'incapacidad_el', 'IEL',
    'vacaciones', 'VAC',
    'suspension', 'SUS',
    'huelga', 'HUE',
]
