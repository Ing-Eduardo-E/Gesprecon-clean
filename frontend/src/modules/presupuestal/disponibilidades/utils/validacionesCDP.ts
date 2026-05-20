/**
 * Utilidades de validación para CDPs
 * Centraliza todas las reglas de negocio y validaciones
 */

import { toISODateString } from '@/utils/dateUtils'

import type { CDPFormData } from '../types/cdp.types'
import { EstadoCDP } from '../types/cdp.types'

/**
 * Errores de validación tipados
 */
export interface ErroresValidacion {
  [campo: string]: string
}

/**
 * Valida un formulario completo de CDP
 * @param formData - Datos del formulario
 * @returns Objeto con errores encontrados
 */
export const validarFormularioCDP = (formData: Partial<CDPFormData>): ErroresValidacion => {
  const errores: ErroresValidacion = {}

  // Validaciones técnicas obligatorias
  if (!validarVigenciaFiscal(formData.vigencia_fiscal)) {
    errores.vigencia_fiscal = 'Debe especificar una vigencia fiscal válida (2020-2035)'
  }

  // Validación rubro único vs multirrubro
  const resultadoRubro = validarRubrosYValores(formData)
  if (resultadoRubro.error) {
    errores[resultadoRubro.campo] = resultadoRubro.error
  }

  // Validaciones de campos de texto obligatorios
  if (!validarTextoMinimo(formData.objeto_gasto, 10)) {
    errores.objeto_gasto = 'El objeto del gasto debe tener al menos 10 caracteres'
  }

  if (!validarTextoMinimo(formData.responsable_presupuesto, 3)) {
    errores.responsable_presupuesto = 'Debe indicar el responsable de presupuesto'
  }

  if (!validarTextoMinimo(formData.cargo_responsable, 3)) {
    errores.cargo_responsable = 'Debe especificar el cargo del responsable'
  }

  if (!validarTextoMinimo(formData.dependencia_solicitante, 3)) {
    errores.dependencia_solicitante = 'La dependencia solicitante es requerida'
  }

  if (!validarTextoMinimo(formData.situacion_fondos, 3)) {
    errores.situacion_fondos = 'La situación de fondos es requerida'
  }

  // Validaciones de valores numéricos
  if (!validarDiasVigencia(formData.dias_vigencia_cdp)) {
    errores.dias_vigencia_cdp = 'Los días de vigencia deben estar entre 1 y 365'
  }

  return errores
}

/**
 * Valida que una vigencia fiscal sea válida
 * @param vigencia - Año de vigencia
 * @returns true si es válida
 */
export const validarVigenciaFiscal = (vigencia?: number): boolean => {
  return !!(vigencia && vigencia >= 2020 && vigencia <= 2035)
}

/**
 * Valida rubros y valores de un CDP
 * Maneja tanto rubro único como multirrubro
 * @param formData - Datos del formulario
 * @returns Resultado de validación
 */
export const validarRubrosYValores = (formData: Partial<CDPFormData>) => {
  const detalles = Array.isArray(formData.detalles) ? formData.detalles : []
  const lineasValidas = detalles.filter(d => d.rubro_id > 0 && d.valor > 0)
  const hayLineasValidas = lineasValidas.length > 0

  // Si no hay líneas válidas, debe tener rubro único
  if (!hayLineasValidas) {
    if (!formData.rubro_presupuestal || formData.rubro_presupuestal === 0) {
      return {
        error: 'Debe seleccionar un rubro o agregar líneas válidas',
        campo: 'rubro_presupuestal'
      }
    }
  } else {
    // Si hay líneas válidas, validar suma
    // IMPORTANTE: Number(linea.valor) convierte strings del backend a números antes de sumar
    const sumaLineas = Number(
      lineasValidas.reduce((acc, linea) => acc + (Number(linea.valor) || 0), 0).toFixed(2)
    )
    const valorSolicitado = Number((formData.valor_solicitado || 0).toFixed(2))

    if (Math.abs(sumaLineas - valorSolicitado) > 0.005) {
      return {
        error: 'La suma de las líneas debe coincidir con el valor certificado',
        campo: 'detalles'
      }
    }
  }

  // Validar valor solicitado
  if (!formData.valor_solicitado || formData.valor_solicitado <= 0) {
    return {
      error: 'El valor solicitado debe ser mayor a cero',
      campo: 'valor_solicitado'
    }
  }

  return { error: null, campo: '' }
}

/**
 * Valida texto con longitud mínima
 * @param texto - Texto a validar
 * @param longitudMinima - Longitud mínima requerida
 * @returns true si es válido
 */
export const validarTextoMinimo = (texto?: string, longitudMinima: number = 3): boolean => {
  return !!(texto && texto.trim().length >= longitudMinima)
}

/**
 * Valida días de vigencia de CDP
 * @param dias - Días a validar
 * @returns true si es válido
 */
export const validarDiasVigencia = (dias?: number): boolean => {
  return !!(dias && dias >= 1 && dias <= 365)
}

/**
 * Valida si un CDP puede ser editado según su estado
 * @param estado - Estado actual del CDP
 * @returns true si puede editarse
 */
export const puedeEditarseCDP = (estado?: EstadoCDP): boolean => {
  return estado === EstadoCDP.ELABORADO
}

/**
 * Valida si un CDP puede ser anulado
 * @param estado - Estado actual del CDP
 * @returns true si puede anularse
 */
export const puedeAnularseCDP = (estado?: EstadoCDP): boolean => {
  return estado !== EstadoCDP.ANULADO && estado !== EstadoCDP.EXPIRADO
}

/**
 * Valida formato de fecha
 * @param fecha - Fecha en formato string
 * @returns true si es válida
 */
export const validarFecha = (fecha?: string): boolean => {
  if (!fecha) return false
  const fechaObj = new Date(fecha)
  return !isNaN(fechaObj.getTime())
}

/**
 * Valida que una fecha no sea anterior a hoy
 * @param fecha - Fecha a validar
 * @returns true si es válida
 */
export const validarFechaNoAnterior = (fecha?: string): boolean => {
  if (!validarFecha(fecha)) return false
  
  const fechaObj = new Date(fecha!)
  const hoy = new Date()
  hoy.setHours(0, 0, 0, 0)
  
  return fechaObj >= hoy
}

/**
 * Calcula fecha de vencimiento basada en fecha de expedición y días de vigencia
 * @param fechaExpedicion - Fecha de expedición
 * @param diasVigencia - Días de vigencia
 * @returns Fecha de vencimiento calculada
 */
export const calcularFechaVencimiento = (fechaExpedicion: string, diasVigencia: number): string => {
  const fecha = new Date(fechaExpedicion)
  fecha.setDate(fecha.getDate() + diasVigencia)
  return toISODateString(fecha) || fecha.toISOString().split('T')[0]
}

/**
 * Verifica si un CDP está próximo a vencer
 * @param fechaVencimiento - Fecha de vencimiento
 * @param diasAviso - Días de anticipación para aviso (default: 30)
 * @returns true si está próximo a vencer
 */
export const estaProximoAVencer = (fechaVencimiento?: string, diasAviso: number = 30): boolean => {
  if (!validarFecha(fechaVencimiento)) return false
  
  const vencimiento = new Date(fechaVencimiento!)
  const hoy = new Date()
  const diasDiferencia = Math.ceil((vencimiento.getTime() - hoy.getTime()) / (1000 * 3600 * 24))
  
  return diasDiferencia <= diasAviso && diasDiferencia >= 0
}