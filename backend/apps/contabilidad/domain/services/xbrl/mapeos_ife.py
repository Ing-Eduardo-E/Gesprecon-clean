"""
Mapeos PUC → fila en plantilla XLSX oficial SSPD IFE (Informe Financiero Especial).

Portado de:
  xbrl-generator/app/src/lib/xbrl/ife/mappings/esfMappings.ts
  xbrl-generator/app/src/lib/xbrl/ife/mappings/erMappings.ts

IFE es el reporte TRIMESTRAL obligatorio de la SSPD desde 2020.
Tiene 8 hojas simplificadas vs las 40 de R414.

Hojas IFE:
  Hoja1 (110000t): Información general
  Hoja2 (120000t): Información adicional (flujo efectivo)
  Hoja3 (210000t): ESF por servicio
  Hoja4 (310000t): Estado de Resultados por servicio
  Hoja5 (900020t): CxC por vencimiento
  Hoja6 (900028t): CxP por vencimiento
  Hoja7 (900050t): Detalle ingresos y gastos
  Hoja8 (900060t): Deterioro de activos
"""

# ─── COLUMNAS ────────────────────────────────────────────────────────────────

# Hoja3 — ESF (más servicios que R414: incluye xmm)
COLUMNAS_ESF_IFE = {
    'acueducto':     'I',
    'alcantarillado': 'J',
    'aseo':          'K',
    'energia':       'L',
    'gas':           'M',
    'glp':           'N',
    'xmm':           'O',
    'otras':         'P',
    'total':         'Q',
}

# Hoja4 — ER
COLUMNAS_ER_IFE = {
    'acueducto':     'E',
    'alcantarillado': 'F',
    'aseo':          'G',
    'energia':       'H',
    'gas':           'I',
    'glp':           'J',
    'xmm':           'K',
    'otras':         'L',
    'total':         'M',
}

# ─── HOJA 3: ESTADO DE SITUACIÓN FINANCIERA IFE ──────────────────────────────

MAPEOS_ESF_IFE = [
    # ── ACTIVOS CORRIENTES ────────────────────────────────────────────────────

    # Fila 15: Efectivo y equivalentes
    {'fila': 15, 'label': 'Efectivo y equivalentes al efectivo',
     'puc_prefijos': ['11'], 'puc_excluir': ['1132'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 16: Efectivo restringido corrientes
    {'fila': 16, 'label': 'Efectivo de uso restringido corrientes',
     'puc_prefijos': ['1132'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 19: CxC servicios públicos corrientes
    {'fila': 19, 'label': 'CxC servicios públicos corrientes (sin subsidios)',
     'puc_prefijos': ['131801', '131802', '131803', '131804', '131805', '131806'],
     'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 20: CxC subsidios corrientes
    {'fila': 20, 'label': 'CxC subsidios corrientes',
     'puc_prefijos': ['131807', '131808', '131809', '131810', '131811', '131812'],
     'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 22: CxC aprovechamiento
    {'fila': 22, 'label': 'CxC por aprovechamiento corrientes',
     'puc_prefijos': ['138424'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 24: CxC venta de bienes
    {'fila': 24, 'label': 'CxC por venta de bienes corrientes',
     'puc_prefijos': ['1316'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 25: Otras CxC corrientes
    {'fila': 25, 'label': 'Otras cuentas por cobrar corrientes',
     'puc_prefijos': ['1311', '1317', '1319', '1322', '1324', '1333', '1384', '1385', '1387'],
     'puc_excluir': ['138401', '138414', '138424'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 27: Inventarios
    {'fila': 27, 'label': 'Inventarios corrientes',
     'puc_prefijos': ['15'], 'puc_excluir': ['1580'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 28: Inversiones corrientes
    {'fila': 28, 'label': 'Inversiones corrientes',
     'puc_prefijos': ['12'], 'puc_excluir': ['1280'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 30: Otros activos financieros corrientes
    {'fila': 30, 'label': 'Otros activos financieros corrientes',
     'puc_prefijos': ['19'],
     'puc_excluir': ['1970', '1971', '1972', '1973', '1974', '1975'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 31: Otros activos no financieros corrientes
    {'fila': 31, 'label': 'Otros activos no financieros corrientes',
     'puc_prefijos': ['17', '18'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # ── ACTIVOS NO CORRIENTES ─────────────────────────────────────────────────

    # Fila 34: PPE
    {'fila': 34, 'label': 'Propiedades, planta y equipo',
     'puc_prefijos': ['16'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 36: Intangibles
    {'fila': 36, 'label': 'Activos intangibles',
     'puc_prefijos': ['1970', '1971', '1972', '1973', '1974', '1975'],
     'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 37: Inversiones no corrientes (método participación)
    {'fila': 37, 'label': 'Inversiones no corrientes',
     'puc_prefijos': ['1227', '1230', '1233'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 49: Préstamos por cobrar LP
    {'fila': 49, 'label': 'Otros activos financieros no corrientes',
     'puc_prefijos': ['14'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # ── PASIVOS CORRIENTES ────────────────────────────────────────────────────

    # Fila 56: Provisiones
    {'fila': 56, 'label': 'Provisiones corrientes',
     'puc_prefijos': ['25'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 57: CxP corrientes
    {'fila': 57, 'label': 'Cuentas por pagar corrientes',
     'puc_prefijos': ['23'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 60: Obligaciones financieras
    {'fila': 60, 'label': 'Obligaciones financieras corrientes',
     'puc_prefijos': ['21', '22'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 61: Obligaciones laborales
    {'fila': 61, 'label': 'Obligaciones laborales corrientes',
     'puc_prefijos': ['24'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 62: Pasivos por impuestos
    {'fila': 62, 'label': 'Pasivo por impuestos corrientes',
     'puc_prefijos': ['27'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 63: Otros pasivos
    {'fila': 63, 'label': 'Otros pasivos corrientes',
     'puc_prefijos': ['26', '28', '29'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # ── PATRIMONIO ────────────────────────────────────────────────────────────

    # Fila 77: Capital
    {'fila': 77, 'label': 'Capital',
     'puc_prefijos': ['3105', '3205', '3208', '3210', '3215', '31'],
     'puc_excluir': ['3109', '3110', '3115', '3120', '3125', '3130', '3145'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 78: Inversión suplementaria
    {'fila': 78, 'label': 'Inversión suplementaria al capital asignado',
     'puc_prefijos': ['3109'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 79: Otras participaciones
    {'fila': 79, 'label': 'Otras participaciones en el patrimonio',
     'puc_prefijos': ['3125', '3110', '3270'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 80: Superávit por revaluación
    {'fila': 80, 'label': 'Superávit por revaluación',
     'puc_prefijos': ['3115', '3120', '3240', '3245', '3255'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 81: Otras reservas
    {'fila': 81, 'label': 'Otras reservas',
     'puc_prefijos': ['3130', '3260'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 82: Ganancias acumuladas
    {'fila': 82, 'label': 'Ganancias acumuladas',
     'puc_prefijos': ['3225', '3230', '32'],
     'puc_excluir': ['3205', '3208', '3210', '3215', '3240', '3245', '3250', '3255', '3260', '3270'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 83: Efectos por adopción NIF
    {'fila': 83, 'label': 'Efectos por adopción NIF',
     'puc_prefijos': ['3145'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},
]

# ─── HOJA 4: ESTADO DE RESULTADOS IFE ────────────────────────────────────────

MAPEOS_ER_IFE = [
    # Fila 14: Ingresos ordinarios (41 + 42 + 43)
    {'fila': 14, 'label': 'Ingresos de actividades ordinarias',
     'puc_prefijos': ['41', '42', '43'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True, 'usar_abs': True},

    # Fila 15: Costo de ventas (62 + 63)
    {'fila': 15, 'label': 'Costo de ventas',
     'puc_prefijos': ['62', '63'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True, 'usar_abs': True},

    # Fila 17: Gastos admin + ventas + complementarios
    {'fila': 17, 'label': 'Gastos de administración y ventas',
     'puc_prefijos': ['51', '52', '56'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True, 'usar_abs': True},

    # Fila 18: Otros ingresos (44 + 48 sin financieros)
    {'fila': 18, 'label': 'Otros ingresos',
     'puc_prefijos': ['44', '48'], 'puc_excluir': ['4802', '4803', '4808'],
     'periodo_tipo': 'duration', 'es_ife': True, 'usar_abs': True},

    # Fila 19: Otros gastos (53 + 58 sin financieros)
    {'fila': 19, 'label': 'Otros gastos',
     'puc_prefijos': ['53', '58'], 'puc_excluir': ['5802', '5803', '5808'],
     'periodo_tipo': 'duration', 'es_ife': True, 'usar_abs': True},

    # Fila 21: Ingresos financieros
    {'fila': 21, 'label': 'Ingresos financieros',
     'puc_prefijos': ['4802', '4803'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True, 'usar_abs': True},

    # Fila 22: Costos financieros
    {'fila': 22, 'label': 'Costos financieros',
     'puc_prefijos': ['5802', '5803'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True, 'usar_abs': True},

    # Fila 23: Otras ganancias/pérdidas
    {'fila': 23, 'label': 'Otras ganancias (pérdidas)',
     'puc_prefijos': ['4808', '5808'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True, 'usar_abs': True},

    # Fila 25: Gasto por impuesto
    {'fila': 25, 'label': 'Gasto (ingreso) por impuesto',
     'puc_prefijos': ['54'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True, 'usar_abs': True},

    # Fila 27: Operaciones discontinuadas
    {'fila': 27, 'label': 'Ganancia (pérdida) operaciones discontinuadas',
     'puc_prefijos': ['59'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True, 'usar_abs': True},
]

# Filas autosuma (NO escribir — Excel calcula automáticamente)
AUTOSUMA_ESF_IFE = [12, 13, 14, 17, 18, 23, 26, 32, 33, 38, 39, 44, 47, 51, 52, 53, 54, 55, 64, 65, 74, 75, 76, 84, 85]
AUTOSUMA_ER_IFE = [16, 20, 24, 26, 28]

# ─── DICCIONARIO UNIFICADO POR HOJA ──────────────────────────────────────────

MAPEOS_IFE = {
    'Hoja3': MAPEOS_ESF_IFE,
    'Hoja4': MAPEOS_ER_IFE,
}

# Nombres de trimestre para nombre de archivo
NOMBRE_TRIMESTRE = {
    1: 'PrimerTrimestre',
    2: 'SegundoTrimestre',
    3: 'TercerTrimestre',
    4: 'CuartoTrimestre',
}

# Fechas de corte por trimestre
MES_CORTE_TRIMESTRE = {
    1: (3, 31),
    2: (6, 30),
    3: (9, 30),
    4: (12, 31),
}
