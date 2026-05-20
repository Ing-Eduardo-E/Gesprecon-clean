"""
Validación de número de cuenta bancaria.

Reglas:
- Solo dígitos (luego de normalizar).
- Longitud mínima 6, máxima 20.
- Si se conoce el ``tipo_cuenta`` (AHORROS/CORRIENTE), no aplicamos reglas
  por banco aquí (catálogos por banco varían y no son fuente confiable);
  validamos sólo la consistencia básica.
"""

from __future__ import annotations

LONGITUD_MINIMA = 6
LONGITUD_MAXIMA = 20


def validar_numero_cuenta(numero: str) -> None:
    """
    Valida el formato de un número de cuenta bancaria ya normalizado
    (solo dígitos).

    - Vacío → no es error (cuenta opcional).
    - Longitud fuera de rango → error.
    - Caracteres no numéricos → error.
    """
    if not numero:
        return
    if not numero.isdigit():
        raise ValueError(f"Número de cuenta inválido: solo se permiten dígitos ({numero!r})")
    if len(numero) < LONGITUD_MINIMA:
        raise ValueError(f"Número de cuenta demasiado corto: mínimo {LONGITUD_MINIMA} dígitos")
    if len(numero) > LONGITUD_MAXIMA:
        raise ValueError(f"Número de cuenta demasiado largo: máximo {LONGITUD_MAXIMA} dígitos")
