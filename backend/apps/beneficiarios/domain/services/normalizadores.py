"""
Normalizadores puros para el módulo Beneficiarios.

Cada función:
- Es pura (sin efectos secundarios).
- Es idempotente: f(f(x)) == f(x).
- Devuelve string vacío para entradas None o vacías.
"""

from __future__ import annotations

import re
import unicodedata


def normalizar_identificacion(valor: str | None) -> str:
    """
    Normaliza un número de identificación.

    Reglas:
    - Quita espacios (incluso intermedios).
    - Quita puntos.
    - Conserva guiones (importantes para NIT: ``900123456-7``).
    - Convierte a mayúsculas.

    Ejemplos:
        >>> normalizar_identificacion(' 1.234.567 ')
        '1234567'
        >>> normalizar_identificacion('900.123.456-7')
        '900123456-7'
        >>> normalizar_identificacion('abc123')
        'ABC123'
    """
    if not valor:
        return ""
    limpio = valor.replace(".", "").replace(" ", "")
    return limpio.upper()


def normalizar_email(valor: str | None) -> str:
    """
    Normaliza un email a minúsculas y sin espacios externos.

    Ejemplos:
        >>> normalizar_email('  JUAN@Test.CO ')
        'juan@test.co'
    """
    if not valor:
        return ""
    return valor.strip().lower()


def normalizar_texto(valor: str | None) -> str:
    """
    Normaliza un texto libre (nombres, apellidos, razón social, dirección):

    - ``strip`` externo.
    - Colapsa espacios internos múltiples a uno solo.
    - Conserva tildes (no eliminamos diacríticos para no perder ortografía oficial).

    Ejemplos:
        >>> normalizar_texto('  María   González  ')
        'María González'
    """
    if not valor:
        return ""
    texto = valor.strip()
    texto = re.sub(r"\s+", " ", texto)
    return texto


def normalizar_numero_cuenta(valor: str | None) -> str:
    """
    Normaliza un número de cuenta bancaria: solo dígitos.

    Ejemplos:
        >>> normalizar_numero_cuenta(' 123-456 789 ')
        '123456789'
    """
    if not valor:
        return ""
    return re.sub(r"\D", "", valor)


def sin_diacriticos(valor: str | None) -> str:
    """
    Auxiliar: elimina diacríticos. Útil para comparaciones case-insensitive,
    pero NO se usa al guardar (preservamos tildes en BD).
    """
    if not valor:
        return ""
    norm = unicodedata.normalize("NFKD", valor)
    return "".join(c for c in norm if not unicodedata.combining(c))
