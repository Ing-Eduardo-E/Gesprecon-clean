"""Validación de fechas hábiles (puro, sin Django ni DRF).

Cada servicio que use DRF envuelve `validar_fecha_habil` en su propio `Validator` class.
La consulta a festivos personalizados por empresa NO está aquí — vive en `core-platform`
(con su FestivoEmpresa local) y se inyecta opcionalmente como callback.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

from .festivos_colombianos import es_festivo_colombiano, obtener_nombre_festivo

# Callback opcional para festivos por empresa.
# Firma: (fecha, empresa_id) -> Optional[str] (nombre del festivo si aplica, sino None).
FestivoEmpresaLookup = Callable[[date, Any], str | None]


def validar_fecha_habil(
    fecha: date,
    empresa_id: Any | None = None,
    campo: str = "fecha",
    festivo_empresa_lookup: FestivoEmpresaLookup | None = None,
) -> dict[str, Any]:
    """Valida que `fecha` no sea fin de semana ni festivo (nacional o de la empresa).

    Si NO es hábil, devuelve también `fecha_sugerida` (siguiente día hábil).

    Args:
        fecha: fecha a validar
        empresa_id: ID/UUID de la empresa (sólo usado si se pasa `festivo_empresa_lookup`).
        campo: nombre del campo para mensajes de error.
        festivo_empresa_lookup: callback opcional que consulta festivos de empresa.
            Si retorna un string, se considera festivo con ese nombre.

    Returns:
        Dict con keys: campo, fecha (iso), es_valida, mensaje, fecha_sugerida.
    """
    es_fds = fecha.weekday() >= 5
    es_festivo = es_festivo_colombiano(fecha)

    festivo_empresa: str | None = None
    if empresa_id and festivo_empresa_lookup and not es_fds and not es_festivo:
        nombre = festivo_empresa_lookup(fecha, empresa_id)
        if nombre:
            es_festivo = True
            festivo_empresa = nombre

    es_valida = not es_fds and not es_festivo

    if es_valida:
        return {
            "campo": campo,
            "fecha": fecha.isoformat(),
            "es_valida": True,
            "mensaje": None,
            "fecha_sugerida": None,
        }

    if es_fds:
        nombre_dia = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"][
            fecha.weekday()
        ]
        mensaje = f"La fecha {fecha} cae en {nombre_dia} (fin de semana)"
    else:
        nombre_festivo = festivo_empresa or obtener_nombre_festivo(fecha) or "festivo"
        mensaje = f"La fecha {fecha} es {nombre_festivo}"

    fecha_sugerida = ajustar_a_dia_habil(
        fecha + timedelta(days=1),
        empresa_id=empresa_id,
        festivo_empresa_lookup=festivo_empresa_lookup,
    )

    return {
        "campo": campo,
        "fecha": fecha.isoformat(),
        "es_valida": False,
        "mensaje": mensaje,
        "fecha_sugerida": fecha_sugerida,
    }


def ajustar_a_dia_habil(
    fecha: date,
    direccion: str = "siguiente",
    empresa_id: Any | None = None,
    festivo_empresa_lookup: FestivoEmpresaLookup | None = None,
    max_iter: int = 365,
) -> date:
    """Devuelve el día hábil más cercano en la dirección indicada."""
    delta = timedelta(days=1 if direccion == "siguiente" else -1)
    cursor = fecha
    for _ in range(max_iter):
        resultado = validar_fecha_habil(
            cursor, empresa_id=empresa_id, festivo_empresa_lookup=festivo_empresa_lookup
        )
        if resultado["es_valida"]:
            return cursor
        cursor += delta
    return fecha


__all__ = ["FestivoEmpresaLookup", "validar_fecha_habil", "ajustar_a_dia_habil"]
