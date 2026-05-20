"""Helpers monetarios para Gesprecon.

Convención obligatoria del proyecto:
- TODOS los cálculos contables internos usan `Decimal` con `ROUND_HALF_UP`.
- TODA salida hacia el cliente (JSON) se cuantiza EXACTAMENTE a 2 decimales antes
  de serializar, para evitar artefactos IEEE 754 (`123.4500000001`, `12345.6789`).

Reglas:
- `to_decimal` acepta cualquier valor numérico convertible y devuelve Decimal cuantizado.
- `m2` devuelve `float` para endpoints existentes que aún tipan números (compatibilidad).
- `m2_str` devuelve `"123.45"` (preferido para nuevos endpoints + nómina DIAN).
- `redondear(valor, decimales=2)` para cualquier número de decimales arbitrarios.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

MoneyLike = Decimal | int | float | str | None

CENTAVO = Decimal("0.01")
CERO = Decimal("0.00")


def to_decimal(value: MoneyLike, decimales: int = 2) -> Decimal:
    """Convierte cualquier valor a Decimal con `decimales` decimales (ROUND_HALF_UP).

    - `None` o entrada no convertible → 0 cuantizado.
    - `float` se convierte vía `str()` para evitar ruido binario.
    """
    quantum = _cuantum(decimales)
    if value is None:
        return Decimal("0").quantize(quantum, rounding=ROUND_HALF_UP)
    if isinstance(value, Decimal):
        d = value
    elif isinstance(value, float):
        d = Decimal(str(value))
    else:
        try:
            d = Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError):
            return Decimal("0").quantize(quantum, rounding=ROUND_HALF_UP)
    return d.quantize(quantum, rounding=ROUND_HALF_UP)


def redondear(value: MoneyLike, decimales: int = 2) -> Decimal:
    """Alias de `to_decimal` con énfasis en el redondeo (lectura más natural)."""
    return to_decimal(value, decimales=decimales)


def m2(value: MoneyLike) -> float:
    """Cuantiza a 2 decimales y devuelve `float` (compatibilidad con APIs legadas)."""
    return float(to_decimal(value, 2))


def m2_str(value: MoneyLike) -> str:
    """Cuantiza a 2 decimales y devuelve `'123.45'` (preferido para nuevos endpoints)."""
    return f"{to_decimal(value, 2):.2f}"


def _cuantum(decimales: int) -> Decimal:
    if decimales <= 0:
        return Decimal("1")
    return Decimal("1").scaleb(-decimales)


__all__ = [
    "MoneyLike",
    "CENTAVO",
    "CERO",
    "to_decimal",
    "redondear",
    "m2",
    "m2_str",
]
