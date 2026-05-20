"""Festivos colombianos — Ley 51 de 1983 (Ley Emiliani).

Implementación pura (sin Django). Migrado desde `apps/comun/utils/festivos_colombianos.py`.

Festivos:
- 6 fijos: Año Nuevo, Día del Trabajo, 20 Julio, 7 Agosto, 8 Diciembre, Navidad.
- 7 trasladables (Ley Emiliani — al siguiente lunes): Reyes, San José, San Pedro y San Pablo,
  Asunción, Día de la Raza, Todos los Santos, Independencia de Cartagena.
- 5 móviles (basados en la Pascua, Computus gregoriano): Jueves Santo, Viernes Santo,
  Ascensión, Corpus Christi, Sagrado Corazón.

Referencias: Ley 51 de 1983, Código Sustantivo del Trabajo.
"""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

FESTIVOS_FIJOS: list[dict] = [
    {"mes": 1, "dia": 1, "nombre": "Año Nuevo"},
    {"mes": 5, "dia": 1, "nombre": "Día del Trabajo"},
    {"mes": 7, "dia": 20, "nombre": "Día de la Independencia"},
    {"mes": 8, "dia": 7, "nombre": "Batalla de Boyacá"},
    {"mes": 12, "dia": 8, "nombre": "Día de la Inmaculada Concepción"},
    {"mes": 12, "dia": 25, "nombre": "Navidad"},
]

FESTIVOS_TRASLADABLES: list[dict] = [
    {"mes": 1, "dia": 6, "nombre": "Día de los Reyes Magos"},
    {"mes": 3, "dia": 19, "nombre": "Día de San José"},
    {"mes": 6, "dia": 29, "nombre": "San Pedro y San Pablo"},
    {"mes": 8, "dia": 15, "nombre": "Asunción de la Virgen"},
    {"mes": 10, "dia": 12, "nombre": "Día de la Raza"},
    {"mes": 11, "dia": 1, "nombre": "Día de Todos los Santos"},
    {"mes": 11, "dia": 11, "nombre": "Independencia de Cartagena"},
]


def calcular_domingo_pascua(anio: int) -> date:
    """Domingo de Pascua por algoritmo anónimo gregoriano (Computus). Válido 1583-4099."""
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
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * el) // 451
    mes = (h + el - 7 * m + 114) // 31
    dia = ((h + el - 7 * m + 114) % 31) + 1
    return date(anio, mes, dia)


def mover_a_siguiente_lunes(fecha: date) -> date:
    """Ley Emiliani: mueve la fecha al siguiente lunes (si no cae en lunes)."""
    dia_semana = fecha.weekday()  # 0=lunes
    if dia_semana == 0:
        return fecha
    return fecha + timedelta(days=7 - dia_semana)


@lru_cache(maxsize=50)
def obtener_festivos_colombianos(anio: int) -> tuple[date, ...]:
    """Tupla ordenada con los 18 festivos del año (cacheado)."""
    festivos: list[date] = []

    for f in FESTIVOS_FIJOS:
        festivos.append(date(anio, f["mes"], f["dia"]))

    for f in FESTIVOS_TRASLADABLES:
        festivos.append(mover_a_siguiente_lunes(date(anio, f["mes"], f["dia"])))

    pascua = calcular_domingo_pascua(anio)
    festivos.append(pascua - timedelta(days=3))  # Jueves Santo
    festivos.append(pascua - timedelta(days=2))  # Viernes Santo
    festivos.append(mover_a_siguiente_lunes(pascua + timedelta(days=43)))  # Ascensión
    festivos.append(mover_a_siguiente_lunes(pascua + timedelta(days=64)))  # Corpus Christi
    festivos.append(mover_a_siguiente_lunes(pascua + timedelta(days=71)))  # Sagrado Corazón

    return tuple(sorted(festivos))


def es_festivo_colombiano(fecha: date) -> bool:
    if hasattr(fecha, "date"):
        fecha = fecha.date()  # type: ignore[assignment]
    return fecha in obtener_festivos_colombianos(fecha.year)


def obtener_nombre_festivo(fecha: date) -> str | None:
    """Devuelve el nombre del festivo si la fecha es festivo, sino None."""
    if hasattr(fecha, "date"):
        fecha = fecha.date()  # type: ignore[assignment]

    anio = fecha.year

    for f in FESTIVOS_FIJOS:
        if f["mes"] == fecha.month and f["dia"] == fecha.day:
            return f["nombre"]

    for f in FESTIVOS_TRASLADABLES:
        ajustada = mover_a_siguiente_lunes(date(anio, f["mes"], f["dia"]))
        if ajustada == fecha:
            return f["nombre"]

    pascua = calcular_domingo_pascua(anio)
    if pascua - timedelta(days=3) == fecha:
        return "Jueves Santo"
    if pascua - timedelta(days=2) == fecha:
        return "Viernes Santo"
    if mover_a_siguiente_lunes(pascua + timedelta(days=43)) == fecha:
        return "Ascensión del Señor"
    if mover_a_siguiente_lunes(pascua + timedelta(days=64)) == fecha:
        return "Corpus Christi"
    if mover_a_siguiente_lunes(pascua + timedelta(days=71)) == fecha:
        return "Sagrado Corazón"

    return None


def obtener_festivos_del_mes(anio: int, mes: int) -> list[dict]:
    """Festivos de un mes con nombre y día de la semana (en inglés vía strftime)."""
    resultado: list[dict] = []
    for festivo in obtener_festivos_colombianos(anio):
        if festivo.month == mes:
            resultado.append(
                {
                    "fecha": festivo,
                    "nombre": obtener_nombre_festivo(festivo) or "Festivo",
                    "dia_semana": festivo.strftime("%A"),
                }
            )
    return sorted(resultado, key=lambda x: x["fecha"])


def contar_dias_habiles_entre_fechas(
    fecha_inicio: date,
    fecha_fin: date,
    config_dias_laborales: dict | None = None,
) -> int:
    """Cuenta días hábiles entre fechas (incluyentes), excluyendo festivos y no-laborales."""
    if config_dias_laborales is None:
        config_dias_laborales = {
            "lunes": True,
            "martes": True,
            "miercoles": True,
            "jueves": True,
            "viernes": True,
            "sabado": False,
            "domingo": False,
        }

    dias_semana_map = {
        0: "lunes",
        1: "martes",
        2: "miercoles",
        3: "jueves",
        4: "viernes",
        5: "sabado",
        6: "domingo",
    }

    festivos: set[date] = set()
    for anio in range(fecha_inicio.year, fecha_fin.year + 1):
        festivos.update(obtener_festivos_colombianos(anio))

    dias_habiles = 0
    cursor = fecha_inicio
    while cursor <= fecha_fin:
        dia_nombre = dias_semana_map[cursor.weekday()]
        if config_dias_laborales.get(dia_nombre, False) and cursor not in festivos:
            dias_habiles += 1
        cursor += timedelta(days=1)

    return dias_habiles


__all__ = [
    "FESTIVOS_FIJOS",
    "FESTIVOS_TRASLADABLES",
    "calcular_domingo_pascua",
    "mover_a_siguiente_lunes",
    "obtener_festivos_colombianos",
    "es_festivo_colombiano",
    "obtener_nombre_festivo",
    "obtener_festivos_del_mes",
    "contar_dias_habiles_entre_fechas",
]
