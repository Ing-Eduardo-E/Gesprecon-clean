"""
Mapeos PUC → fila en plantilla XLSX oficial SSPD para taxonomía R414.

Portado fielmente de:
  xbrl-generator/app/src/lib/xbrl/r414/mappings/esfMappings.ts
  xbrl-generator/app/src/lib/xbrl/r414/mappings/erMappings.ts
  xbrl-generator/app/src/lib/xbrl/r414/mappings/ppeMappings.ts
  xbrl-generator/app/src/lib/xbrl/r414/mappings/fc01Mappings.ts

Cada entrada tiene:
  fila         — fila en la hoja Excel oficial
  label        — descripción del concepto
  puc_prefijos — lista de prefijos PUC a sumar
  puc_excluir  — lista de prefijos PUC a excluir
  periodo_tipo — 'instant' (ESF) | 'duration' (ER)
  es_ife       — True si aparece en el reporte IFE trimestral
  usar_abs     — True si se debe usar valor absoluto (deterioros)
"""

# ─── COLUMNAS POR HOJA ────────────────────────────────────────────────────────

# Hoja2 — Estado de Situación Financiera (ESF)
COLUMNAS_ESF = {
    'acueducto':    'I',
    'alcantarillado': 'J',
    'aseo':         'K',
    'energia':      'L',
    'gas':          'M',
    'glp':          'N',
    'otras':        'O',
    'total':        'P',
}

# Hoja3 — Estado de Resultados (ER)
COLUMNAS_ER = {
    'acueducto':    'E',
    'alcantarillado': 'F',
    'aseo':         'G',
    'total':        'L',
}

# Hojas FC01 (16=Acueducto, 17=Alcantarillado, 18=Aseo, 22=Total)
COLUMNAS_FC01 = {
    'gastos_admin': 'E',   # Clase 5 gastos administrativos
    'costos_ventas': 'F',  # Clase 6 costos de ventas
    # Columna G = E+F (fórmula del Excel, no se escribe)
}

# ─── HOJA 2: ACTIVOS ─────────────────────────────────────────────────────────

MAPEOS_ESF_ACTIVOS = [
    # ── ACTIVOS CORRIENTES (filas 14-32) ──────────────────────────────────────

    # Fila 15: Efectivo y equivalentes
    # PUC 11: Caja (1105), Depósitos (1110), Fondos en tránsito (1120), Equivalentes (1133)
    # EXCLUIR 1132 Efectivo restringido (→ fila 16)
    {'fila': 15, 'label': 'Efectivo y equivalentes al efectivo',
     'puc_prefijos': ['11'], 'puc_excluir': ['1132'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 16: Efectivo de uso restringido corriente
    {'fila': 16, 'label': 'Efectivo de uso restringido corriente',
     'puc_prefijos': ['1132'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 19: CXC servicios públicos sin subsidios
    # PUC 131801-131806 (Energía, Acueducto, Alcantarillado, Aseo, Gas, Telecom)
    {'fila': 19, 'label': 'CXC servicios públicos (sin subsidios)',
     'puc_prefijos': ['131801', '131802', '131803', '131804', '131805', '131806'],
     'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 20: CXC subsidios corrientes
    # PUC 131807-131812 Subsidios por servicio
    {'fila': 20, 'label': 'CXC subsidios corrientes',
     'puc_prefijos': ['131807', '131808', '131809', '131810', '131811', '131812'],
     'puc_excluir': [], 'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 22: CXC aprovechamiento (reciclaje)
    {'fila': 22, 'label': 'CXC aprovechamiento corrientes',
     'puc_prefijos': ['138424'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 24: CXC venta de bienes corrientes
    {'fila': 24, 'label': 'CXC venta de bienes corrientes',
     'puc_prefijos': ['1316'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 25: CXC partes relacionadas corrientes
    {'fila': 25, 'label': 'CXC partes relacionadas corrientes',
     'puc_prefijos': ['138401', '138414'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 26: Otras CXC corrientes (resto del grupo 13)
    {'fila': 26, 'label': 'Otras CXC corrientes',
     'puc_prefijos': ['1311', '1317', '1319', '1322', '1324', '1333', '1384', '1385', '1387'],
     'puc_excluir': ['138401', '138414', '138424'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 27: Deterioro acumulado CXC (resta — valor absoluto)
    {'fila': 27, 'label': 'Deterioro CXC corrientes',
     'puc_prefijos': ['1386', '1388'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False, 'usar_abs': True},

    # Fila 28: Inventarios corrientes
    {'fila': 28, 'label': 'Inventarios corrientes',
     'puc_prefijos': ['15'], 'puc_excluir': ['1580'],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 30: Otros activos financieros corrientes (12 Inversiones)
    {'fila': 30, 'label': 'Otros activos financieros corrientes',
     'puc_prefijos': ['12'], 'puc_excluir': ['1280'],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 31: Otros activos no financieros corrientes
    {'fila': 31, 'label': 'Otros activos no financieros corrientes',
     'puc_prefijos': ['1910', '1930', '1970'], 'puc_excluir': ['1975'],
     'periodo_tipo': 'instant', 'es_ife': False},

    # ── ACTIVOS NO CORRIENTES (filas 33-63) ───────────────────────────────────

    # Fila 34: Propiedades, planta y equipo (neto)
    {'fila': 34, 'label': 'Propiedades, planta y equipo',
     'puc_prefijos': ['16'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 35: Efectivo restringido no corriente
    {'fila': 35, 'label': 'Efectivo restringido no corriente',
     'puc_prefijos': ['113210'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 37: Inversiones en asociadas
    {'fila': 37, 'label': 'Inversiones en asociadas',
     'puc_prefijos': ['1230'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 38: Inversiones en negocios conjuntos
    {'fila': 38, 'label': 'Inversiones en negocios conjuntos',
     'puc_prefijos': ['1233'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 39: Inversiones en controladas
    {'fila': 39, 'label': 'Inversiones en controladas',
     'puc_prefijos': ['1227'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 40: Inversiones en entidades en liquidación
    {'fila': 40, 'label': 'Inversiones entidades en liquidación',
     'puc_prefijos': ['1216'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 53: Activos por impuestos diferidos
    {'fila': 53, 'label': 'Activos por impuestos diferidos',
     'puc_prefijos': ['1905'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 55: Planes de activos (beneficios empleados LP)
    {'fila': 55, 'label': 'Planes de activos',
     'puc_prefijos': ['1920'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 57: Propiedad de inversión
    {'fila': 57, 'label': 'Propiedad de inversión',
     'puc_prefijos': ['1975'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 59: Activos intangibles (17 Bienes de uso público)
    {'fila': 59, 'label': 'Activos intangibles',
     'puc_prefijos': ['17'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 61: Otros activos no corrientes (resto de 19)
    {'fila': 61, 'label': 'Otros activos no corrientes',
     'puc_prefijos': ['19'],
     'puc_excluir': ['1905', '1910', '1920', '1930', '1970', '1975'],
     'periodo_tipo': 'instant', 'es_ife': False},
]

# ─── HOJA 2: PASIVOS ─────────────────────────────────────────────────────────

MAPEOS_ESF_PASIVOS = [
    # ── PASIVOS CORRIENTES (filas 67-88) ──────────────────────────────────────

    # Fila 69: Provisiones beneficios empleados CP
    {'fila': 69, 'label': 'Provisiones beneficios empleados corrientes',
     'puc_prefijos': ['2511'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 70: Otras provisiones corrientes
    {'fila': 70, 'label': 'Otras provisiones corrientes',
     'puc_prefijos': ['27'], 'puc_excluir': ['2790'],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 73: CxP por servicios
    {'fila': 73, 'label': 'Cuentas por pagar servicios',
     'puc_prefijos': ['240101'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 74: CxP proveedores bienes
    {'fila': 74, 'label': 'Cuentas por pagar proveedores',
     'puc_prefijos': ['2401', '2406'], 'puc_excluir': ['240101'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 75: CxP partes relacionadas
    {'fila': 75, 'label': 'Cuentas por pagar partes relacionadas',
     'puc_prefijos': ['249056', '249057'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 76: Otras CxP
    {'fila': 76, 'label': 'Otras cuentas por pagar',
     'puc_prefijos': ['2424', '2407', '2490'], 'puc_excluir': ['249056', '249057'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 78: Títulos de deuda CP
    {'fila': 78, 'label': 'Títulos de deuda corrientes',
     'puc_prefijos': ['2222', '2224'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 79: Préstamos CP
    {'fila': 79, 'label': 'Préstamos por pagar corrientes',
     'puc_prefijos': ['2313', '2316'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 80: Impuesto ganancias por pagar
    {'fila': 80, 'label': 'Impuesto ganancias por pagar',
     'puc_prefijos': ['244001'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 82: Ingresos diferidos corrientes
    {'fila': 82, 'label': 'Ingresos diferidos corrientes',
     'puc_prefijos': ['2910'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 83: Pasivos impuestos diferidos corrientes
    {'fila': 83, 'label': 'Pasivos impuestos diferidos corrientes',
     'puc_prefijos': ['291801'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 86: Otros pasivos financieros corrientes
    {'fila': 86, 'label': 'Otros pasivos financieros corrientes',
     'puc_prefijos': ['21'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 87: Otros pasivos no financieros corrientes
    {'fila': 87, 'label': 'Otros pasivos no financieros corrientes',
     'puc_prefijos': ['2436', '2440', '2445', '29'],
     'puc_excluir': ['244001', '2910', '2918', '2990'],
     'periodo_tipo': 'instant', 'es_ife': True},

    # ── PASIVOS NO CORRIENTES (filas 89-110) ──────────────────────────────────

    # Fila 91: Provisiones beneficios empleados LP
    {'fila': 91, 'label': 'Provisiones beneficios empleados LP',
     'puc_prefijos': ['2512', '2513', '2514', '2515'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 92: Otras provisiones LP
    {'fila': 92, 'label': 'Otras provisiones no corrientes',
     'puc_prefijos': ['2790'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 95: CxP bienes LP
    {'fila': 95, 'label': 'Cuentas por pagar bienes LP',
     'puc_prefijos': ['2495'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 100: Títulos de deuda LP
    {'fila': 100, 'label': 'Títulos de deuda LP',
     'puc_prefijos': ['2223', '2225'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 101: Préstamos LP
    {'fila': 101, 'label': 'Préstamos por pagar LP',
     'puc_prefijos': ['2314', '2317'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 103: Pasivos impuestos diferidos LP
    {'fila': 103, 'label': 'Pasivos por impuestos diferidos LP',
     'puc_prefijos': ['2918'], 'puc_excluir': ['291801'],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 105: Ingresos diferidos LP
    {'fila': 105, 'label': 'Ingresos diferidos LP',
     'puc_prefijos': ['2990'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 108: Otros pasivos financieros LP
    {'fila': 108, 'label': 'Otros pasivos financieros LP',
     'puc_prefijos': ['26'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},
]

# ─── HOJA 2: PATRIMONIO ──────────────────────────────────────────────────────

MAPEOS_ESF_PATRIMONIO = [
    # ── PATRIMONIO (filas 112-130) ────────────────────────────────────────────
    # PUC Clase 32 — Patrimonio de las empresas

    # Fila 113: Aportes sociales
    {'fila': 113, 'label': 'Aportes sociales',
     'puc_prefijos': ['3203'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 114: Capital suscrito y pagado
    {'fila': 114, 'label': 'Capital suscrito y pagado',
     'puc_prefijos': ['3204'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 115: Capital fiscal
    {'fila': 115, 'label': 'Capital fiscal',
     'puc_prefijos': ['3208'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 116: Prima en colocación
    {'fila': 116, 'label': 'Prima en colocación',
     'puc_prefijos': ['3210'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 117: Reserva legal
    {'fila': 117, 'label': 'Reserva legal',
     'puc_prefijos': ['321501'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 118: Otras reservas
    {'fila': 118, 'label': 'Otras reservas',
     'puc_prefijos': ['3215'], 'puc_excluir': ['321501'],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 119: Dividendos decretados en especie
    {'fila': 119, 'label': 'Dividendos decretados especie',
     'puc_prefijos': ['3220'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 120: Ganancias acumuladas
    {'fila': 120, 'label': 'Ganancias acumuladas',
     'puc_prefijos': ['3225', '3230'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': True},

    # Fila 121: Impactos por transición NIIF
    {'fila': 121, 'label': 'Impactos transición NIIF',
     'puc_prefijos': ['3290'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 123: ORI Inversiones a valor razonable
    {'fila': 123, 'label': 'ORI Inversiones',
     'puc_prefijos': ['3271'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 124: ORI Coberturas de flujos de efectivo
    {'fila': 124, 'label': 'ORI Coberturas flujos efectivo',
     'puc_prefijos': ['3272'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 126: ORI Método de participación
    {'fila': 126, 'label': 'ORI Método participación',
     'puc_prefijos': ['3274', '3275', '3276'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 127: ORI Cobertura inversión neta en extranjero
    {'fila': 127, 'label': 'ORI Cobertura inversión extranjero',
     'puc_prefijos': ['3273'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 129: ORI Beneficios a empleados (actuariales)
    {'fila': 129, 'label': 'ORI Beneficios empleados',
     'puc_prefijos': ['3280'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},

    # Fila 130: ORI Conversión de estados financieros
    {'fila': 130, 'label': 'ORI Conversión estados financieros',
     'puc_prefijos': ['3281'], 'puc_excluir': [],
     'periodo_tipo': 'instant', 'es_ife': False},
]

# ─── HOJA 3: ESTADO DE RESULTADOS ────────────────────────────────────────────

MAPEOS_ER = [
    # Fila 14: Ingresos de actividades ordinarias (43 Venta de servicios)
    {'fila': 14, 'label': 'Ingresos de actividades ordinarias',
     'puc_prefijos': ['43'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True},

    # Fila 15: Costo de ventas (clase 6)
    {'fila': 15, 'label': 'Costo de ventas',
     'puc_prefijos': ['6', '62', '63'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True},

    # Fila 17: Otros ingresos (41, 42, 44, 47, 48 excepto financieros)
    {'fila': 17, 'label': 'Otros ingresos',
     'puc_prefijos': ['41', '42', '44', '47', '48'],
     'puc_excluir': ['4802', '4807', '4808', '4810', '4815'],
     'periodo_tipo': 'duration', 'es_ife': True},

    # Fila 18: Gastos de administración, operación y ventas (51, 52)
    {'fila': 18, 'label': 'Gastos de administración, operación y ventas',
     'puc_prefijos': ['51', '52'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True},

    # Fila 19: Ingresos financieros (subcuentas de 48)
    {'fila': 19, 'label': 'Ingresos financieros',
     'puc_prefijos': ['4802', '4807', '4808', '4810'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True},

    # Fila 20: Costos financieros (5802, 5803, 5807)
    {'fila': 20, 'label': 'Costos financieros',
     'puc_prefijos': ['5802', '5803', '5807'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': True},

    # Fila 21: Participación en ganancias/pérdidas asociadas
    {'fila': 21, 'label': 'Participación asociadas',
     'puc_prefijos': ['4815', '5815'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 22: Otros gastos (53, 54, 56, 58 excepto financieros)
    {'fila': 22, 'label': 'Otros gastos',
     'puc_prefijos': ['53', '54', '56', '58'],
     'puc_excluir': ['5802', '5803', '5807', '5815', '5410'],
     'periodo_tipo': 'duration', 'es_ife': True},

    # Fila 25: Impuesto ganancias corriente
    {'fila': 25, 'label': 'Impuesto a las ganancias corriente',
     'puc_prefijos': ['540101'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 26: Impuesto ganancias diferido
    {'fila': 26, 'label': 'Impuesto a las ganancias diferido',
     'puc_prefijos': ['5410'], 'puc_excluir': ['540101'],
     'periodo_tipo': 'duration', 'es_ife': False},
]

# ─── HOJAS 16-22: FC01 GASTOS POR SERVICIO ───────────────────────────────────

MAPEOS_FC01_GASTOS = [
    # Fila 13: Beneficios a empleados
    {'fila': 13, 'label': 'Beneficios a empleados',
     'puc_prefijos': ['5101', '5103', '5104', '5107', '5108',
                      '5201', '5203', '5204', '5207', '5208'],
     'puc_excluir': [], 'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 14: Honorarios
    {'fila': 14, 'label': 'Honorarios',
     'puc_prefijos': ['5110', '5210'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 15: Impuestos, tasas y contribuciones
    {'fila': 15, 'label': 'Impuestos, tasas y contribuciones',
     'puc_prefijos': ['5120', '5220'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 16: Generales
    {'fila': 16, 'label': 'Generales',
     'puc_prefijos': ['5111', '5211'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 17: Deterioro
    {'fila': 17, 'label': 'Deterioro',
     'puc_prefijos': ['5350'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 18: Depreciación
    {'fila': 18, 'label': 'Depreciación',
     'puc_prefijos': ['5360'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 19: Amortización
    {'fila': 19, 'label': 'Amortización',
     'puc_prefijos': ['5365'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 21: Litigios y demandas
    {'fila': 21, 'label': 'Litigios y demandas',
     'puc_prefijos': ['537001', '537002'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 22: Garantías
    {'fila': 22, 'label': 'Garantías',
     'puc_prefijos': ['537003'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 23: Provisiones diversas
    {'fila': 23, 'label': 'Provisiones diversas',
     'puc_prefijos': ['5370'], 'puc_excluir': ['537001', '537002', '537003'],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 25: Arrendamientos
    {'fila': 25, 'label': 'Arrendamientos',
     'puc_prefijos': ['5115', '5124', '5215', '5224'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 27: Comisiones
    {'fila': 27, 'label': 'Comisiones',
     'puc_prefijos': ['5125', '5225'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 28: Diferencia en cambio
    {'fila': 28, 'label': 'Diferencia en cambio',
     'puc_prefijos': ['5807'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 29: Financieros
    {'fila': 29, 'label': 'Financieros',
     'puc_prefijos': ['5802', '5803'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 30: Pérdidas MPP
    {'fila': 30, 'label': 'Pérdidas MPP',
     'puc_prefijos': ['5815'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 31: Gastos diversos
    {'fila': 31, 'label': 'Gastos diversos',
     'puc_prefijos': ['5195', '5295', '5895', '56', '54'],
     'puc_excluir': ['540101', '5410', '5423'],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 32: Donaciones
    {'fila': 32, 'label': 'Donaciones',
     'puc_prefijos': ['5423'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 34: Impuesto ganancias corriente
    {'fila': 34, 'label': 'Impuesto ganancias corriente FC01',
     'puc_prefijos': ['540101'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 35: Impuesto ganancias diferido
    {'fila': 35, 'label': 'Impuesto ganancias diferido FC01',
     'puc_prefijos': ['5410'], 'puc_excluir': ['540101'],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 72: Mantenimiento y reparaciones
    {'fila': 72, 'label': 'Mantenimiento y reparaciones',
     'puc_prefijos': ['5140', '5145', '5240', '5245'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 77: Servicios públicos
    {'fila': 77, 'label': 'Servicios públicos',
     'puc_prefijos': ['5135', '5235'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 80: Seguros
    {'fila': 80, 'label': 'Seguros',
     'puc_prefijos': ['5130', '5230'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},

    # Fila 81: Otros servicios
    {'fila': 81, 'label': 'Otros servicios',
     'puc_prefijos': ['5150', '5155', '5250', '5255'], 'puc_excluir': [],
     'periodo_tipo': 'duration', 'es_ife': False},
]

# Filas con datos en FC01 (para columna G = E+F, solo estas filas)
FC01_FILAS_DATOS = {
    'standard': [13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 25, 27, 28, 29, 30, 31, 32, 34, 35, 72, 77, 80, 81],
    'aseo':     [13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 25, 27, 28, 29, 30, 31, 32, 34, 35, 72, 74, 77, 80, 81],
}

# Filas que deben tener 0 en columna F (costos de ventas — solo van en F72)
FC01_FILAS_CERO_F = {
    'standard': [13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 25, 26, 27, 28, 29, 30, 31, 32, 34, 35, 77, 80, 81],
    'aseo':     [13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 25, 26, 27, 28, 29, 30, 31, 32, 34, 35, 73, 77, 80, 81],
}

# Hojas FC01 por servicio
FC01_HOJAS = {
    'acueducto':     'Hoja16',
    'alcantarillado': 'Hoja17',
    'aseo':          'Hoja18',
    'total':         'Hoja22',
}

# ─── DICCIONARIO UNIFICADO POR HOJA ──────────────────────────────────────────

MAPEOS_R414 = {
    'Hoja2': MAPEOS_ESF_ACTIVOS + MAPEOS_ESF_PASIVOS + MAPEOS_ESF_PATRIMONIO,
    'Hoja3': MAPEOS_ER,
    'Hoja16': MAPEOS_FC01_GASTOS,   # FC01 Acueducto
    'Hoja17': MAPEOS_FC01_GASTOS,   # FC01 Alcantarillado
    'Hoja18': MAPEOS_FC01_GASTOS,   # FC01 Aseo
    'Hoja22': MAPEOS_FC01_GASTOS,   # FC01 Total
}
