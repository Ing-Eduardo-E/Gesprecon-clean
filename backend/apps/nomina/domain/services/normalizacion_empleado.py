"""
F4.1 — Normalización de datos del Empleado de nómina.

Funciones puras e idempotentes que limpian datos del Empleado antes de
persistirlos. Complementan a ``apps.beneficiarios.domain.services.normalizadores``
(que normaliza datos personales del Beneficiario vinculado).

Cada función:
- Es pura (sin efectos secundarios).
- Es idempotente: ``f(f(x)) == f(x)``.
- Devuelve cadena vacía para entradas ``None`` o vacías.
"""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any


def normalizar_codigo_empleado(valor: str | None) -> str:
    """
    Normaliza el código interno del empleado.

    Reglas:
    - ``strip`` externo.
    - Colapsa espacios internos.
    - Mayúsculas.

    Ejemplos:
        >>> normalizar_codigo_empleado('  emp-001  ')
        'EMP-001'
    """
    if not valor:
        return ""
    return re.sub(r"\s+", " ", valor.strip()).upper()


def normalizar_cargo(valor: str | None) -> str:
    """
    Normaliza un cargo o área (texto libre).

    - ``strip`` externo.
    - Colapsa espacios internos.
    - Conserva tildes y mayúsculas/minúsculas originales (lo demás se
      espera ya formateado por el caller).
    """
    if not valor:
        return ""
    return re.sub(r"\s+", " ", valor.strip())


# Alias semántico — comparte la misma regla.
normalizar_area = normalizar_cargo


def normalizar_telefono(valor: str | None) -> str:
    """
    Normaliza un teléfono: solo dígitos y ``+`` inicial opcional.

    Ejemplos:
        >>> normalizar_telefono('(+57) 301 234-5678')
        '+573012345678'
        >>> normalizar_telefono('601-555 1234')
        '6015551234'
    """
    if not valor:
        return ""
    texto = valor.strip()
    # Detecta '+' aunque venga dentro de un prefijo tipo '(+57)'.
    prefijo = "+" if re.match(r"^\s*[\(\s]*\+", texto) else ""
    digitos = re.sub(r"\D", "", texto)
    return f"{prefijo}{digitos}"


def normalizar_numero_cuenta(valor: str | None) -> str:
    """Solo dígitos. Re-exportado para conveniencia (idéntico a Beneficiarios)."""
    if not valor:
        return ""
    return re.sub(r"\D", "", valor)


def normalizar_tipo_cuenta(valor: str | None) -> str:
    """
    Normaliza el tipo de cuenta a una etiqueta canónica.

    Mapea variantes comunes:
        ``ahorros`` | ``ahorro`` | ``CTA AHORROS``  → ``AHORROS``
        ``corriente`` | ``cta corriente``           → ``CORRIENTE``

    Si el valor no coincide con un alias conocido, se devuelve en
    mayúsculas y sin espacios externos (no se inventa un valor).
    """
    if not valor:
        return ""
    canon = re.sub(r"\s+", " ", valor.strip()).upper()
    if "AHORRO" in canon:
        return "AHORROS"
    if "CORRIENTE" in canon:
        return "CORRIENTE"
    return canon


def normalizar_salario(valor: Any) -> Decimal:
    """
    Convierte un salario a ``Decimal`` con dos decimales.

    - Acepta ``int``, ``float``, ``str``, ``Decimal``.
    - Devuelve ``Decimal('0.00')`` para entradas vacías o no convertibles.
    - **No** redondea a centavos en cálculos: solo recorta a 2 dp al guardar.
    """
    if valor is None or valor == "":
        return Decimal("0.00")
    try:
        d = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0.00")
    return d.quantize(Decimal("0.01"))


__all__ = [
    "normalizar_codigo_empleado",
    "normalizar_cargo",
    "normalizar_area",
    "normalizar_telefono",
    "normalizar_numero_cuenta",
    "normalizar_tipo_cuenta",
    "normalizar_salario",
]
