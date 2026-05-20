/**
 * Utilidades para formateo de moneda y valores numéricos
 * Centraliza el formato COP (Peso Colombiano) usado en CDPs
 */

/**
 * Formatea un valor numérico como moneda colombiana (COP)
 * @param valor - Valor numérico a formatear
 * @param incluirDecimales - Si incluir decimales (default: false para CDPs)
 * @returns Valor formateado como "$1.234.567" o "$1.234.567,00"
 */
export const formatearValor = (valor: number, incluirDecimales: boolean = false): string => {
  if (typeof valor !== 'number' || isNaN(valor)) {
    return '$0'
  }
  
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: incluirDecimales ? 2 : 0,
    maximumFractionDigits: incluirDecimales ? 2 : 0
  }).format(valor)
}

/**
 * Formatea un valor numérico sin símbolo de moneda
 * @param valor - Valor numérico a formatear  
 * @param incluirDecimales - Si incluir decimales
 * @returns Valor formateado como "1.234.567" o "1.234.567,00"
 */
export const formatearNumero = (valor: number, incluirDecimales: boolean = false): string => {
  if (typeof valor !== 'number' || isNaN(valor)) {
    return '0'
  }
  
  return new Intl.NumberFormat('es-CO', {
    minimumFractionDigits: incluirDecimales ? 2 : 0,
    maximumFractionDigits: incluirDecimales ? 2 : 0
  }).format(valor)
}

/**
 * Convierte un string formateado a número
 * Ejemplo: "$1.234.567,89" -> 1234567.89
 * @param valorFormateado - String con formato de moneda/número
 * @returns Número parseado o 0 si no es válido
 */
export const parsearValorFormateado = (valorFormateado: string): number => {
  if (!valorFormateado || typeof valorFormateado !== 'string') {
    return 0
  }
  
  // Remover símbolos de moneda y espacios
  const numeroLimpio = valorFormateado
    .replace(/[$\s]/g, '')
    .replace(/\./g, '') // Remover separadores de miles
    .replace(',', '.') // Convertir separador decimal
  
  const numero = parseFloat(numeroLimpio)
  return isNaN(numero) ? 0 : numero
}

/**
 * Valida si un valor es un número válido para CDPs
 * @param valor - Valor a validar
 * @returns true si es válido para CDPs (> 0 y <= límite)
 */
export const esValorValidoCDP = (valor: number): boolean => {
  const VALOR_MAXIMO_CDP = 999999999999.99 // Límite según esquema
  return typeof valor === 'number' && 
         !isNaN(valor) && 
         valor > 0 && 
         valor <= VALOR_MAXIMO_CDP
}

/**
 * Redondea un valor a 2 decimales (precisión contable)
 * @param valor - Valor a redondear
 * @returns Valor redondeado a 2 decimales
 */
export const redondearValor = (valor: number): number => {
  if (typeof valor !== 'number' || isNaN(valor)) {
    return 0
  }
  return Math.round((valor + Number.EPSILON) * 100) / 100
}

/**
 * Calcula la diferencia entre dos valores y la formatea
 * Útil para mostrar diferencias presupuestales
 * @param valor1 - Primer valor
 * @param valor2 - Segundo valor  
 * @returns Objeto con diferencia y formato
 */
export const calcularDiferencia = (valor1: number, valor2: number) => {
  const diferencia = redondearValor(valor1 - valor2)
  const porcentaje = valor2 !== 0 ? redondearValor((diferencia / valor2) * 100) : 0
  
  return {
    valor: diferencia,
    valorFormateado: formatearValor(Math.abs(diferencia)),
    porcentaje,
    esPositiva: diferencia > 0,
    esNegativa: diferencia < 0,
    esCero: diferencia === 0
  }
}