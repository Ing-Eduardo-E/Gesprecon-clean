"""
Conversión de números enteros a letras en español — pesos colombianos.

Uso:
    from apps.nomina.application.utils.numero_a_letras import pesos_a_letras
    pesos_a_letras(4786459)
    → "CUATRO MILLONES SETECIENTOS OCHENTA Y SEIS MIL CUATROCIENTOS
       CINCUENTA Y NUEVE PESOS ($ 4.786.459) M/CTE"
"""

_UNIDADES = [
    '', 'UN', 'DOS', 'TRES', 'CUATRO', 'CINCO', 'SEIS', 'SIETE', 'OCHO', 'NUEVE',
    'DIEZ', 'ONCE', 'DOCE', 'TRECE', 'CATORCE', 'QUINCE', 'DIECISÉIS',
    'DIECISIETE', 'DIECIOCHO', 'DIECINUEVE', 'VEINTE', 'VEINTIUNO', 'VEINTIDÓS',
    'VEINTITRÉS', 'VEINTICUATRO', 'VEINTICINCO', 'VEINTISÉIS', 'VEINTISIETE',
    'VEINTIOCHO', 'VEINTINUEVE',
]

_DECENAS = [
    '', 'DIEZ', 'VEINTE', 'TREINTA', 'CUARENTA', 'CINCUENTA',
    'SESENTA', 'SETENTA', 'OCHENTA', 'NOVENTA',
]

_CENTENAS = [
    '', 'CIENTO', 'DOSCIENTOS', 'TRESCIENTOS', 'CUATROCIENTOS', 'QUINIENTOS',
    'SEISCIENTOS', 'SETECIENTOS', 'OCHOCIENTOS', 'NOVECIENTOS',
]


def _tres_cifras(n: int) -> str:
    """Convierte un entero 0-999 a letras."""
    if n == 0:
        return ''
    if n == 100:
        return 'CIEN'

    partes = []

    if n >= 100:
        partes.append(_CENTENAS[n // 100])
        n = n % 100

    if n > 0:
        if n < 30:
            partes.append(_UNIDADES[n])
        else:
            decena = _DECENAS[n // 10]
            unidad = n % 10
            if unidad:
                partes.append(f'{decena} Y {_UNIDADES[unidad]}')
            else:
                partes.append(decena)

    return ' '.join(p for p in partes if p)


def numero_a_letras(numero: int) -> str:
    """
    Convierte un entero no negativo a su escritura en letras (español colombiano).

    Ejemplos:
        711750  → "SETECIENTOS ONCE MIL SETECIENTOS CINCUENTA"
        1000000 → "UN MILLÓN"
        3025738 → "TRES MILLONES VEINTICINCO MIL SETECIENTOS TREINTA Y OCHO"
    """
    if numero == 0:
        return 'CERO'
    if numero < 0:
        return 'MENOS ' + numero_a_letras(-numero)

    billones  = numero // 1_000_000_000
    millones  = (numero % 1_000_000_000) // 1_000_000
    miles     = (numero % 1_000_000) // 1_000
    resto     = numero % 1_000

    partes = []

    if billones:
        if billones == 1:
            partes.append('UN BILLÓN')
        else:
            partes.append(f'{_tres_cifras(billones)} BILLONES')

    if millones:
        if millones == 1:
            partes.append('UN MILLÓN')
        else:
            partes.append(f'{_tres_cifras(millones)} MILLONES')

    if miles:
        if miles == 1:
            partes.append('MIL')
        else:
            partes.append(f'{_tres_cifras(miles)} MIL')

    if resto:
        partes.append(_tres_cifras(resto))

    return ' '.join(partes)


def pesos_a_letras(valor: float | int) -> str:
    """
    Devuelve la representación en letras de un valor en pesos colombianos,
    incluyendo el monto numérico entre paréntesis al estilo de documentos legales.

    Ejemplo:
        pesos_a_letras(4786459)
        → "CUATRO MILLONES SETECIENTOS OCHENTA Y SEIS MIL CUATROCIENTOS
           CINCUENTA Y NUEVE PESOS ($ 4.786.459) M/CTE"
    """
    entero = round(float(valor))
    letras = numero_a_letras(entero)
    # Formato colombiano: punto como separador de miles
    monto_fmt = f'{entero:,}'.replace(',', '.')
    return f'{letras} PESOS ($ {monto_fmt}) M/CTE'
