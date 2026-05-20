"""Tipos de identificación colombianos + dígito de verificación NIT (DIAN).

Catálogo: CC, TI, CE, PAS, NIT, RUT, DNI, OTRO.
DV NIT: algoritmo oficial DIAN (factores [3,7,13,17,19,23,29,37,41,43,47,53,59,67,71]).
"""

from __future__ import annotations

from typing import Final

# Catálogo de tipos de identificación. Mantener orden DIAN.
TipoIdentificacion = str  # union literal sería ideal en Py 3.11, pero los servicios DRF
# serializan como string; mantenemos `str` para portabilidad.

TIPOS_IDENTIFICACION: Final[tuple[tuple[str, str], ...]] = (
    ("CC", "Cédula de Ciudadanía"),
    ("TI", "Tarjeta de Identidad"),
    ("CE", "Cédula de Extranjería"),
    ("PAS", "Pasaporte"),
    ("NIT", "NIT"),
    ("RUT", "RUT"),
    ("DNI", "Documento Nacional de Identidad"),
    ("OTRO", "Otro"),
)

TIPOS_VALIDOS: Final[frozenset[str]] = frozenset(c for c, _ in TIPOS_IDENTIFICACION)

# Factores DIAN para cálculo del dígito de verificación del NIT.
_FACTORES_DV_NIT: Final[tuple[int, ...]] = (
    3,
    7,
    13,
    17,
    19,
    23,
    29,
    37,
    41,
    43,
    47,
    53,
    59,
    67,
    71,
)


def es_tipo_valido(tipo: str) -> bool:
    return tipo in TIPOS_VALIDOS


def calcular_dv_nit(nit: str) -> int:
    """Calcula el dígito de verificación de un NIT colombiano según fórmula DIAN.

    El NIT se procesa de derecha a izquierda, multiplicando cada dígito por su factor.
    DV = 0 si resto < 2, sino 11 - resto.

    Args:
        nit: Sólo dígitos del NIT, sin DV ni separadores (ej. "900123456").

    Returns:
        Dígito de verificación 0-9.

    Raises:
        ValueError: si `nit` contiene caracteres no numéricos o tiene más de 15 dígitos.
    """
    nit = nit.strip().replace(".", "").replace("-", "")
    if not nit.isdigit():
        raise ValueError(f"NIT inválido (no numérico): {nit!r}")
    if len(nit) > 15:
        raise ValueError(f"NIT demasiado largo: {nit!r}")

    digitos = [int(d) for d in nit]
    digitos.reverse()
    total = sum(d * _FACTORES_DV_NIT[i] for i, d in enumerate(digitos))
    resto = total % 11
    return 0 if resto < 2 else 11 - resto


def formatear_nit(nit: str, incluir_dv: bool = True) -> str:
    """Devuelve `'900123456-1'` o `'900123456'`."""
    nit_limpio = nit.strip().replace(".", "").replace("-", "")
    if not incluir_dv:
        return nit_limpio
    return f"{nit_limpio}-{calcular_dv_nit(nit_limpio)}"


def validar_nit_con_dv(nit_con_dv: str) -> bool:
    """Acepta `'900123456-1'` y verifica que el DV calculado coincida."""
    nit_limpio = nit_con_dv.strip().replace(".", "")
    if "-" not in nit_limpio:
        return False
    cuerpo, dv = nit_limpio.rsplit("-", 1)
    if not dv.isdigit() or not cuerpo.isdigit():
        return False
    try:
        return calcular_dv_nit(cuerpo) == int(dv)
    except ValueError:
        return False


__all__ = [
    "TipoIdentificacion",
    "TIPOS_IDENTIFICACION",
    "TIPOS_VALIDOS",
    "es_tipo_valido",
    "calcular_dv_nit",
    "formatear_nit",
    "validar_nit_con_dv",
]
