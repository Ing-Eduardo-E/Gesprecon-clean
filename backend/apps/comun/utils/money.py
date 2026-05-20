"""
Utilidades para el manejo de valores monetarios.

Convención GESPRECON:
- Todo cálculo monetario interno usa Decimal con ROUND_HALF_UP.
- Toda salida hacia el cliente (JSON) se cuantiza a EXACTAMENTE 2 decimales
  antes de serializar, para evitar mostrar valores como 12345.6789 o
  123.4500000001 (artefactos de IEEE 754) y garantizar consistencia visual.

Uso típico (boundary de salida en ViewSets / servicios de presentación):

    from apps.comun.utils.money import m2

    return Response({
        'total_capital': m2(deuda['capital']),       # float con 2 decimales
        'total_intereses': m2(deuda['intereses']),
    })

Si necesitas serializar como string (recomendado para precisión exacta en
contabilidad / DIAN), usa `m2_str`.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Optional, Union

# Tipo aceptado por las helpers de dinero.
MoneyLike = Union[Decimal, int, float, str, None]

# Cuantum estándar: 2 decimales.
CENTAVO = Decimal('0.01')


def to_decimal_money(value: MoneyLike) -> Decimal:
    """
    Convierte cualquier valor numérico a Decimal con 2 decimales.

    - None y valores no convertibles se interpretan como 0.00.
    - float se convierte vía str para evitar contaminación IEEE 754.
    - Aplica ROUND_HALF_UP (estándar contable colombiano).
    """
    if value is None:
        return Decimal('0.00')
    if isinstance(value, Decimal):
        d = value
    elif isinstance(value, float):
        # str(float) preserva la representación textual razonable y evita
        # introducir más ruido binario que el ya presente en el float.
        d = Decimal(str(value))
    else:
        try:
            d = Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError):
            return Decimal('0.00')
    return d.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def m2(value: MoneyLike) -> float:
    """
    Cuantiza a 2 decimales y devuelve float.

    Usar en respuestas JSON existentes que ya devolvían float, para
    garantizar que el frontend reciba siempre máximo 2 decimales sin
    romper el contrato del API.
    """
    return float(to_decimal_money(value))


def m2_str(value: MoneyLike) -> str:
    """
    Cuantiza a 2 decimales y devuelve string fija ("123.45").

    Recomendado para nuevos endpoints donde se quiera precisión exacta
    (sin riesgo de IEEE 754) — el frontend puede parsearlo con
    parseFloat o mostrarlo directamente.
    """
    return f'{to_decimal_money(value):.2f}'


__all__ = ['CENTAVO', 'to_decimal_money', 'm2', 'm2_str', 'MoneyLike']
