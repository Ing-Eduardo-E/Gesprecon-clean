/**
 * Utilidades de cálculos para CDPs
 * Centraliza operaciones matemáticas y cálculos de disponibilidad
 */

import type { DisponibilidadPresupuestal, DetalleMultirrubro } from '../types/cdp.types'

/**
 * Información de disponibilidad calculada
 */
export interface DisponibilidadCalculada {
  valorDisponible: number
  valorComprometido: number
  valorSolicitado: number
  diferencia: number
  porcentajeUso: number
  esDisponible: boolean
  mensaje: string
}

/**
 * Calcula la suma total de un array de valores
 * @param valores - Array de números
 * @returns Suma total redondeada a 2 decimales
 */
export const sumarValores = (valores: number[]): number => {
  const suma = valores.reduce((acc, valor) => acc + (valor || 0), 0)
  return Math.round((suma + Number.EPSILON) * 100) / 100
}

/**
 * Calcula la suma de detalles multirrubro
 * @param detalles - Array de detalles multirrubro
 * @returns Suma total de los valores
 */
export const sumarDetallesMultirrubro = (detalles: DetalleMultirrubro[]): number => {
  const valores = detalles.map(detalle => detalle.valor || 0)
  return sumarValores(valores)
}

/**
 * Calcula disponibilidad presupuestal para un rubro
 * @param valorAprobado - Valor aprobado en el presupuesto
 * @param valorComprometido - Valor ya comprometido
 * @param valorSolicitado - Valor que se quiere solicitar
 * @returns Información de disponibilidad calculada
 */
export const calcularDisponibilidad = (
  valorAprobado: number,
  valorComprometido: number,
  valorSolicitado: number
): DisponibilidadCalculada => {
  const valorDisponible = valorAprobado - valorComprometido
  const diferencia = valorDisponible - valorSolicitado
  const porcentajeUso = valorAprobado > 0 ? ((valorComprometido + valorSolicitado) / valorAprobado) * 100 : 0
  const esDisponible = diferencia >= 0

  let mensaje = ''
  if (esDisponible) {
    if (diferencia === 0) {
      mensaje = `Disponibilidad exacta. Se comprometerá el 100% del rubro.`
    } else {
      mensaje = `Disponibilidad suficiente. Quedará un saldo de ${formatearMonto(diferencia)}.`
    }
  } else {
    mensaje = `Disponibilidad insuficiente. Faltan ${formatearMonto(Math.abs(diferencia))} para completar el CDP.`
  }

  return {
    valorDisponible: Math.round((valorDisponible + Number.EPSILON) * 100) / 100,
    valorComprometido: Math.round((valorComprometido + Number.EPSILON) * 100) / 100,
    valorSolicitado: Math.round((valorSolicitado + Number.EPSILON) * 100) / 100,
    diferencia: Math.round((diferencia + Number.EPSILON) * 100) / 100,
    porcentajeUso: Math.round((porcentajeUso + Number.EPSILON) * 100) / 100,
    esDisponible,
    mensaje
  }
}

/**
 * Calcula estadísticas de un conjunto de CDPs
 * @param cdps - Array de CDPs
 * @returns Estadísticas calculadas
 */
export const calcularEstadisticasCDPs = (cdps: DisponibilidadPresupuestal[]) => {
  const cantidadTotal = cdps.length
  
  if (cantidadTotal === 0) {
    return {
      cantidadTotal: 0,
      valorTotal: 0,
      valorPromedio: 0,
      valorMinimo: 0,
      valorMaximo: 0,
      porEstado: {}
    }
  }

  const valores = cdps.map(cdp => cdp.valor_solicitado || 0)
  const valorTotal = sumarValores(valores)
  const valorPromedio = valorTotal / cantidadTotal
  const valorMinimo = Math.min(...valores)
  const valorMaximo = Math.max(...valores)

  // Contar por estado
  const porEstado = cdps.reduce((acc, cdp) => {
    const estado = cdp.estado || 'SIN_ESTADO'
    acc[estado] = (acc[estado] || 0) + 1
    return acc
  }, {} as Record<string, number>)

  return {
    cantidadTotal,
    valorTotal: Math.round((valorTotal + Number.EPSILON) * 100) / 100,
    valorPromedio: Math.round((valorPromedio + Number.EPSILON) * 100) / 100,
    valorMinimo: Math.round((valorMinimo + Number.EPSILON) * 100) / 100,
    valorMaximo: Math.round((valorMaximo + Number.EPSILON) * 100) / 100,
    porEstado
  }
}

/**
 * Calcula el porcentaje de ejecución presupuestal
 * @param valorEjecutado - Valor ejecutado
 * @param valorAprobado - Valor aprobado
 * @returns Porcentaje de ejecución
 */
export const calcularPorcentajeEjecucion = (valorEjecutado: number, valorAprobado: number): number => {
  if (valorAprobado === 0) return 0
  const porcentaje = (valorEjecutado / valorAprobado) * 100
  return Math.round((porcentaje + Number.EPSILON) * 100) / 100
}

/**
 * Calcula diferencia porcentual entre dos valores
 * @param valorActual - Valor actual
 * @param valorAnterior - Valor anterior
 * @returns Diferencia porcentual
 */
export const calcularDiferenciaPorcentual = (valorActual: number, valorAnterior: number): number => {
  if (valorAnterior === 0) return valorActual > 0 ? 100 : 0
  const diferencia = ((valorActual - valorAnterior) / valorAnterior) * 100
  return Math.round((diferencia + Number.EPSILON) * 100) / 100
}

/**
 * Valida si la suma de líneas multirrubro coincide con el total
 * @param detalles - Detalles multirrubro
 * @param valorTotal - Valor total esperado
 * @param tolerancia - Tolerancia permitida (default: 0.01)
 * @returns true si coincide dentro de la tolerancia
 */
export const validarSumaMultirrubro = (
  detalles: DetalleMultirrubro[], 
  valorTotal: number,
  tolerancia: number = 0.01
): boolean => {
  const suma = sumarDetallesMultirrubro(detalles)
  return Math.abs(suma - valorTotal) <= tolerancia
}

/**
 * Distribuye un valor total en partes proporcionales
 * @param valorTotal - Valor total a distribuir
 * @param proporciones - Array con las proporciones (deben sumar 100)
 * @returns Array con valores distribuidos
 */
export const distribuirValorProporcional = (valorTotal: number, proporciones: number[]): number[] => {
  const sumaProporciones = sumarValores(proporciones)
  
  if (sumaProporciones === 0) {
    return proporciones.map(() => 0)
  }
  
  return proporciones.map(prop => {
    const valor = (valorTotal * prop) / sumaProporciones
    return Math.round((valor + Number.EPSILON) * 100) / 100
  })
}

/**
 * Calcula valor con descuento/incremento porcentual
 * @param valorBase - Valor base
 * @param porcentaje - Porcentaje a aplicar (positivo=incremento, negativo=descuento)
 * @returns Valor calculado
 */
export const aplicarPorcentaje = (valorBase: number, porcentaje: number): number => {
  const factor = 1 + (porcentaje / 100)
  const resultado = valorBase * factor
  return Math.round((resultado + Number.EPSILON) * 100) / 100
}

/**
 * Calcula días transcurridos entre dos fechas
 * @param fechaInicio - Fecha de inicio
 * @param fechaFin - Fecha de fin (opcional, default: hoy)
 * @returns Días transcurridos
 */
export const calcularDiasTranscurridos = (fechaInicio: string, fechaFin?: string): number => {
  const inicio = new Date(fechaInicio)
  const fin = fechaFin ? new Date(fechaFin) : new Date()
  
  const diferenciaMilisegundos = fin.getTime() - inicio.getTime()
  const dias = Math.floor(diferenciaMilisegundos / (1000 * 60 * 60 * 24))
  
  return dias
}

/**
 * Formatea un monto para mensajes (versión simplificada)
 * @param valor - Valor a formatear
 * @returns Valor formateado como "$1.234.567"
 */
const formatearMonto = (valor: number): string => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2
  }).format(valor)
}