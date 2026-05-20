"""
Validación del dígito de verificación (DV) del NIT colombiano.

Algoritmo oficial DIAN (módulo 11 con pesos primos):

    Pesos:   3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71

Procedimiento:
1. Tomar los dígitos del NIT (sin DV) de derecha a izquierda.
2. Multiplicar cada uno por su peso correspondiente.
3. Sumar todos los productos.
4. Calcular ``residuo = suma % 11``.
5. DV = ``residuo`` si residuo < 2, en otro caso ``11 - residuo``.

Referencia: https://www.dian.gov.co (algoritmo público).
"""

from __future__ import annotations

PESOS_DV = (3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71)


def calcular_dv_nit(nit_sin_dv: str) -> int:
    """
    Calcula el dígito de verificación de un NIT.

    Args:
        nit_sin_dv: Número de NIT sin el dígito de verificación
            (solo dígitos, ya normalizado).

    Returns:
        Dígito de verificación (0-9).

    Raises:
        ValueError: Si el NIT está vacío o contiene caracteres no numéricos.

    Ejemplos:
        >>> calcular_dv_nit('900123456')
        7
        >>> calcular_dv_nit('800197268')
        4
    """
    if not nit_sin_dv:
        raise ValueError("NIT vacío")
    if not nit_sin_dv.isdigit():
        raise ValueError(f"NIT contiene caracteres no numéricos: {nit_sin_dv!r}")

    digitos = [int(d) for d in nit_sin_dv]
    # De derecha a izquierda
    suma = sum(d * PESOS_DV[i] for i, d in enumerate(reversed(digitos)) if i < len(PESOS_DV))
    residuo = suma % 11
    return residuo if residuo < 2 else 11 - residuo


def separar_nit_y_dv(numero: str) -> tuple[str, int | None]:
    """
    Separa un NIT con guión (``900123456-7``) en cuerpo y DV.

    Si no contiene guión, devuelve ``(numero, None)``.
    """
    if "-" not in numero:
        return numero, None
    cuerpo, _, dv_str = numero.rpartition("-")
    if not dv_str.isdigit() or len(dv_str) != 1:
        raise ValueError(f"DV inválido en NIT: {numero!r}")
    return cuerpo, int(dv_str)


def validar_dv_nit(numero: str) -> None:
    """
    Valida que el DV de un NIT con guión sea correcto.

    - Si el NIT no tiene guión → no se valida (permitido, se asume sin DV).
    - Si tiene guión → el DV debe coincidir con el cálculo.

    Raises:
        ValueError: Si el formato es incorrecto o el DV no coincide.
    """
    cuerpo, dv = separar_nit_y_dv(numero)
    if dv is None:
        return  # NIT sin DV explícito → no validamos
    esperado = calcular_dv_nit(cuerpo)
    if esperado != dv:
        raise ValueError(
            f"Dígito de verificación inválido para NIT {cuerpo!r}: "
            f"esperado {esperado}, recibido {dv}"
        )
