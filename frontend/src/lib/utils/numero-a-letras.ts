/**
 * numero-a-letras.ts
 * Convierte un número a su representación en letras (español colombiano)
 * Soporta hasta 999.999.999.999 (billones no)
 */

const UNIDADES = ['', 'UN', 'DOS', 'TRES', 'CUATRO', 'CINCO', 'SEIS', 'SIETE', 'OCHO', 'NUEVE']
const ESPECIALES = ['DIEZ', 'ONCE', 'DOCE', 'TRECE', 'CATORCE', 'QUINCE', 'DIECISÉIS', 'DIECISIETE', 'DIECIOCHO', 'DIECINUEVE']
const DECENAS = ['', '', 'VEINTE', 'TREINTA', 'CUARENTA', 'CINCUENTA', 'SESENTA', 'SETENTA', 'OCHENTA', 'NOVENTA']
const CENTENAS = ['', 'CIENTO', 'DOSCIENTOS', 'TRESCIENTOS', 'CUATROCIENTOS', 'QUINIENTOS', 'SEISCIENTOS', 'SETECIENTOS', 'OCHOCIENTOS', 'NOVECIENTOS']

function convertirGrupo(n: number): string {
  if (n === 0) return ''
  if (n === 100) return 'CIEN'

  let resultado = ''
  const c = Math.floor(n / 100)
  const resto = n % 100
  const d = Math.floor(resto / 10)
  const u = resto % 10

  if (c > 0) resultado += CENTENAS[c] + ' '

  if (d === 1) {
    resultado += ESPECIALES[u]
  } else if (d === 2 && u > 0) {
    resultado += 'VEINTI' + UNIDADES[u]
  } else {
    if (d > 0) resultado += DECENAS[d]
    if (d > 2 && u > 0) resultado += ' Y '
    if (u > 0 && d !== 1) resultado += UNIDADES[u]
  }

  return resultado.trim()
}

/**
 * Convierte un número entero a su representación en letras en español
 * @param numero - Número a convertir (hasta ~999.999.999)
 * @returns Representación en letras, e.g. "TRESCIENTOS SETENTA Y DOS MIL CUATROCIENTOS"
 */
export function numeroALetras(numero: number | undefined | null): string {
  if (numero === null || numero === undefined || isNaN(numero)) return 'CERO'

  const entero = Math.floor(Math.abs(numero))
  if (entero === 0) return 'CERO'

  const millones = Math.floor(entero / 1_000_000)
  const miles = Math.floor((entero % 1_000_000) / 1_000)
  const resto = entero % 1_000

  const partes: string[] = []

  if (millones > 0) {
    partes.push(millones === 1 ? 'UN MILLÓN' : `${convertirGrupo(millones)} MILLONES`)
  }

  if (miles > 0) {
    partes.push(miles === 1 ? 'MIL' : `${convertirGrupo(miles)} MIL`)
  }

  if (resto > 0) {
    partes.push(convertirGrupo(resto))
  }

  return partes.join(' ').trim()
}

/**
 * Convierte un monto (puede tener decimales) a texto completo con moneda
 * @param monto - Monto a convertir
 * @param moneda - Texto de la moneda (default: "PESOS")
 * @returns Texto completo, e.g. "TRESCIENTOS SETENTA Y DOS MIL CUATROCIENTOS PESOS CON CERO CENTAVOS"
 */
export function montoEnLetras(monto: number | string | undefined | null, moneda = 'PESOS'): string {
  if (monto === null || monto === undefined) return `CERO ${moneda} CON CERO CENTAVOS`

  const num = typeof monto === 'string' ? parseFloat(monto) : monto
  if (isNaN(num)) return `CERO ${moneda} CON CERO CENTAVOS`

  const entero = Math.floor(Math.abs(num))
  const centavos = Math.round((Math.abs(num) - entero) * 100)

  const textoEntero = numeroALetras(entero)
  const textoCentavos = centavos === 0 ? 'CERO' : numeroALetras(centavos)

  return `${textoEntero} ${moneda} CON ${textoCentavos} CENTAVOS`
}