"""
Utilidades para manejo de festivos colombianos
Sistema GESPRECON - Ley Emiliani (Ley 51 de 1983)

Implementa el cálculo de festivos según legislación colombiana:
- Festivos de fecha fija
- Festivos que se trasladan al siguiente lunes (Ley Emiliani)
- Festivos móviles basados en la Pascua

Referencias:
- Ley 51 de 1983 (Ley Emiliani)
- Código Sustantivo del Trabajo
"""

from datetime import date, timedelta
from typing import List, Optional, Dict, Tuple
from functools import lru_cache


# Festivos de fecha fija en Colombia (no se mueven)
FESTIVOS_FIJOS: List[Dict] = [
    {'mes': 1, 'dia': 1, 'nombre': 'Año Nuevo'},
    {'mes': 5, 'dia': 1, 'nombre': 'Día del Trabajo'},
    {'mes': 7, 'dia': 20, 'nombre': 'Día de la Independencia'},
    {'mes': 8, 'dia': 7, 'nombre': 'Batalla de Boyacá'},
    {'mes': 12, 'dia': 8, 'nombre': 'Día de la Inmaculada Concepción'},
    {'mes': 12, 'dia': 25, 'nombre': 'Navidad'}
]

# Festivos que se trasladan al siguiente lunes (Ley Emiliani)
FESTIVOS_TRASLADABLES: List[Dict] = [
    {'mes': 1, 'dia': 6, 'nombre': 'Día de los Reyes Magos'},
    {'mes': 3, 'dia': 19, 'nombre': 'Día de San José'},
    {'mes': 6, 'dia': 29, 'nombre': 'San Pedro y San Pablo'},
    {'mes': 8, 'dia': 15, 'nombre': 'Asunción de la Virgen'},
    {'mes': 10, 'dia': 12, 'nombre': 'Día de la Raza'},
    {'mes': 11, 'dia': 1, 'nombre': 'Día de Todos los Santos'},
    {'mes': 11, 'dia': 11, 'nombre': 'Independencia de Cartagena'}
]


def calcular_domingo_pascua(anio: int) -> date:
    """
    Calcula la fecha del Domingo de Pascua usando el algoritmo de Computus.
    
    Este es el algoritmo anónimo gregoriano, válido para años entre 1583 y 4099.
    
    Args:
        anio: Año para calcular la Pascua
        
    Returns:
        Fecha del Domingo de Pascua
    """
    a = anio % 19
    b = anio // 100
    c = anio % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    
    return date(anio, mes, dia)


def mover_a_siguiente_lunes(fecha: date) -> date:
    """
    Mueve una fecha al siguiente lunes si no cae en lunes.
    Implementa la Ley Emiliani (Ley 51 de 1983).
    
    Args:
        fecha: Fecha a ajustar
        
    Returns:
        Fecha ajustada al siguiente lunes (o la misma si ya es lunes)
    """
    dia_semana = fecha.weekday()  # 0=Lunes, 6=Domingo
    
    # Si ya es lunes (0), retornar la misma fecha
    if dia_semana == 0:
        return fecha
    
    # Calcular días hasta el siguiente lunes
    dias_hasta_lunes = 7 - dia_semana
    
    return fecha + timedelta(days=dias_hasta_lunes)


@lru_cache(maxsize=50)
def obtener_festivos_colombianos(anio: int) -> Tuple[date, ...]:
    """
    Obtiene todos los festivos colombianos de un año específico.
    
    Incluye:
    - Festivos de fecha fija
    - Festivos trasladables (Ley Emiliani)
    - Festivos móviles basados en la Pascua
    
    Args:
        anio: Año para obtener festivos
        
    Returns:
        Tupla de fechas de festivos (ordenadas)
    """
    festivos: List[date] = []
    
    # 1. Festivos de fecha fija
    for festivo in FESTIVOS_FIJOS:
        festivos.append(date(anio, festivo['mes'], festivo['dia']))
    
    # 2. Festivos trasladables (Ley Emiliani)
    for festivo in FESTIVOS_TRASLADABLES:
        fecha_original = date(anio, festivo['mes'], festivo['dia'])
        fecha_ajustada = mover_a_siguiente_lunes(fecha_original)
        festivos.append(fecha_ajustada)
    
    # 3. Festivos relacionados con la Pascua
    pascua = calcular_domingo_pascua(anio)
    
    # Jueves Santo (3 días antes de Pascua)
    jueves_santo = pascua - timedelta(days=3)
    festivos.append(jueves_santo)
    
    # Viernes Santo (2 días antes de Pascua)
    viernes_santo = pascua - timedelta(days=2)
    festivos.append(viernes_santo)
    
    # Ascensión del Señor (43 días después de Pascua, trasladado al siguiente lunes)
    ascension = pascua + timedelta(days=43)
    festivos.append(mover_a_siguiente_lunes(ascension))
    
    # Corpus Christi (64 días después de Pascua, trasladado al siguiente lunes)
    corpus_christi = pascua + timedelta(days=64)
    festivos.append(mover_a_siguiente_lunes(corpus_christi))
    
    # Sagrado Corazón (71 días después de Pascua, trasladado al siguiente lunes)
    sagrado_corazon = pascua + timedelta(days=71)
    festivos.append(mover_a_siguiente_lunes(sagrado_corazon))
    
    # Ordenar y retornar como tupla (para cache)
    return tuple(sorted(festivos))


def es_festivo_colombiano(fecha: date) -> bool:
    """
    Verifica si una fecha es festivo colombiano.
    
    Args:
        fecha: Fecha a verificar (date o datetime)
        
    Returns:
        True si es festivo, False si no
    """
    # Asegurar que es tipo date
    if hasattr(fecha, 'date'):
        fecha = fecha.date()
    
    festivos = obtener_festivos_colombianos(fecha.year)
    return fecha in festivos


def obtener_nombre_festivo(fecha: date) -> Optional[str]:
    """
    Obtiene el nombre del festivo si la fecha es festivo.
    
    Args:
        fecha: Fecha a verificar
        
    Returns:
        Nombre del festivo o None si no es festivo
    """
    # Asegurar que es tipo date
    if hasattr(fecha, 'date'):
        fecha = fecha.date()
    
    anio = fecha.year
    
    # Verificar festivos fijos
    for festivo in FESTIVOS_FIJOS:
        if festivo['mes'] == fecha.month and festivo['dia'] == fecha.day:
            return festivo['nombre']
    
    # Verificar festivos trasladables
    for festivo in FESTIVOS_TRASLADABLES:
        fecha_original = date(anio, festivo['mes'], festivo['dia'])
        fecha_ajustada = mover_a_siguiente_lunes(fecha_original)
        if fecha_ajustada == fecha:
            return festivo['nombre']
    
    # Verificar festivos de Pascua
    pascua = calcular_domingo_pascua(anio)
    
    jueves_santo = pascua - timedelta(days=3)
    if jueves_santo == fecha:
        return 'Jueves Santo'
    
    viernes_santo = pascua - timedelta(days=2)
    if viernes_santo == fecha:
        return 'Viernes Santo'
    
    ascension = mover_a_siguiente_lunes(pascua + timedelta(days=43))
    if ascension == fecha:
        return 'Ascensión del Señor'
    
    corpus_christi = mover_a_siguiente_lunes(pascua + timedelta(days=64))
    if corpus_christi == fecha:
        return 'Corpus Christi'
    
    sagrado_corazon = mover_a_siguiente_lunes(pascua + timedelta(days=71))
    if sagrado_corazon == fecha:
        return 'Sagrado Corazón'
    
    return None


def obtener_festivos_del_mes(anio: int, mes: int) -> List[Dict]:
    """
    Obtiene todos los festivos de un mes específico con sus nombres.
    
    Args:
        anio: Año
        mes: Mes (1-12)
        
    Returns:
        Lista de diccionarios con fecha y nombre del festivo
    """
    festivos = obtener_festivos_colombianos(anio)
    resultado = []
    
    for festivo in festivos:
        if festivo.month == mes:
            nombre = obtener_nombre_festivo(festivo)
            resultado.append({
                'fecha': festivo,
                'nombre': nombre or 'Festivo',
                'dia_semana': festivo.strftime('%A')
            })
    
    return sorted(resultado, key=lambda x: x['fecha'])


def contar_dias_habiles_entre_fechas(
    fecha_inicio: date, 
    fecha_fin: date, 
    config_dias_laborales: Optional[Dict] = None
) -> int:
    """
    Cuenta los días hábiles entre dos fechas, excluyendo festivos.
    
    Args:
        fecha_inicio: Fecha de inicio
        fecha_fin: Fecha de fin
        config_dias_laborales: Configuración de días laborales (opcional).
            Si no se proporciona, asume Lunes-Viernes.
            Formato: {'lunes': True, 'martes': True, ..., 'domingo': False}
            
    Returns:
        Número de días hábiles
    """
    if config_dias_laborales is None:
        config_dias_laborales = {
            'lunes': True, 'martes': True, 'miercoles': True,
            'jueves': True, 'viernes': True, 'sabado': False, 'domingo': False
        }
    
    dias_semana_map = {
        0: 'lunes', 1: 'martes', 2: 'miercoles', 
        3: 'jueves', 4: 'viernes', 5: 'sabado', 6: 'domingo'
    }
    
    # Obtener festivos de los años involucrados
    festivos = set()
    for anio in range(fecha_inicio.year, fecha_fin.year + 1):
        festivos.update(obtener_festivos_colombianos(anio))
    
    # Contar días hábiles
    dias_habiles = 0
    fecha_actual = fecha_inicio
    
    while fecha_actual <= fecha_fin:
        dia_nombre = dias_semana_map[fecha_actual.weekday()]
        es_laboral = config_dias_laborales.get(dia_nombre, False)
        es_festivo = fecha_actual in festivos
        
        if es_laboral and not es_festivo:
            dias_habiles += 1
        
        fecha_actual += timedelta(days=1)
    
    return dias_habiles


# Exportar funciones principales
__all__ = [
    'calcular_domingo_pascua',
    'mover_a_siguiente_lunes',
    'obtener_festivos_colombianos',
    'es_festivo_colombiano',
    'obtener_nombre_festivo',
    'obtener_festivos_del_mes',
    'contar_dias_habiles_entre_fechas',
    'FESTIVOS_FIJOS',
    'FESTIVOS_TRASLADABLES',
]