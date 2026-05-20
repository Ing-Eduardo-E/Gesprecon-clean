/**
 * Utilidades de formateo compartidas entre módulos presupuestales
 * Funciones reutilizables extraídas del módulo RP para uso común
 * Cumple reglas CLAUDE.md de reutilización de código
 */

// Importación de tipos desde registros para completar las funciones
import type { 
  ModalidadPago as ModalidadPagoRP,
  TipoContrato,
  EstadoRP
} from '../registros/types/rp.types'

/**
 * Formateo de valores monetarios siguiendo estándar colombiano
 * Reutilizable en todos los módulos presupuestales
 */
export const formatearMonedaColombiana = (valor: number): string => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(valor)
}

import { formatISODate, toISODateString } from '@/utils/dateUtils'

/**
 * Formateo de fechas siguiendo estándar colombiano
 * Reutilizable en todos los módulos presupuestales
 */
export const formatearFechaColombiana = (fecha: string | Date): string => {
  const isoStr = typeof fecha === 'string' ? fecha : toISODateString(fecha)
  return formatISODate(isoStr, {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  })
}

/**
 * Formateo de fechas con hora siguiendo estándar colombiano
 * Reutilizable en todos los módulos presupuestales
 */
export const formatearFechaHoraColombiana = (fecha: string | Date): string => {
  const fechaObj = typeof fecha === 'string' ? new Date(fecha) : fecha
  return fechaObj.toLocaleString('es-CO', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

/**
 * Formateo de números grandes con separadores de miles
 * Reutilizable para cantidades, códigos, etc.
 */
export const formatearNumeroGrande = (numero: number): string => {
  return new Intl.NumberFormat('es-CO').format(numero)
}

/**
 * Formateo de porcentajes siguiendo estándar colombiano
 * Reutilizable para porcentajes de ejecución, anticipos, etc.
 */
export const formatearPorcentaje = (valor: number, decimales: number = 1): string => {
  return `${valor.toFixed(decimales)}%`
}

/**
 * Obtener colores CSS estándar para estados de documentos presupuestales
 * Reutilizable en CDP, RP, OP, PP, CE
 */
export const getColoresEstadoDocumento = (estado: string): string => {
  const colores: Record<string, string> = {
    // Estados CDP
    'ELABORADO': 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
    'EXPEDIDO': 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    'ANULADO': 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
    'EXPIRADO': 'bg-gray-100 text-gray-800 dark:bg-gray-800/30 dark:text-gray-300',
    
    // Estados RP
    'BORRADOR': 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300',
    'COMPROMETIDO': 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    'PARCIALMENTE_EJECUTADO': 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-300',
    'EJECUTADO': 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-300',
    
    // Estados OP
    'ELABORADA': 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
    'CAUSADA': 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    
    // Estados PP
    'PROGRAMADA': 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-300',
    
    // Estados CE
    'PAGADO': 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-300',
    
    // Estados genéricos
    'ACTIVO': 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    'INACTIVO': 'bg-gray-100 text-gray-800 dark:bg-gray-800/30 dark:text-gray-300',
    'PENDIENTE': 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300'
  }
  
  return colores[estado.toUpperCase()] || 'bg-gray-100 text-gray-800 dark:bg-gray-800/30 dark:text-gray-300'
}

/**
 * Obtener etiquetas legibles para modalidades de pago
 * Reutilizable entre CDP y RP que manejan modalidades similares
 */
export const getEtiquetaModalidadPago = (modalidad: string): string => {
  const etiquetas: Record<string, string> = {
    'UNICO': 'Pago Único',
    'UNICO_PAGO': 'Pago Único',
    'MENSUAL': 'Mensual',
    'BIMESTRAL': 'Bimestral',
    'TRIMESTRAL': 'Trimestral',
    'SEMESTRAL': 'Semestral',
    'ANUAL': 'Anual',
    'ANTICIPO_SALDOS': 'Anticipo y Saldos'
  }
  
  return etiquetas[modalidad] || modalidad
}

/**
 * Obtener colores CSS para tipos de contrato
 * Reutilizable entre módulos que manejan contratos
 */
export const getColorTipoContrato = (tipo: string): string => {
  const colores: Record<string, string> = {
    'PRESTACION_SERVICIOS': 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
    'OBRA_PUBLICA': 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-300',
    'SUMINISTRO': 'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-300',
    'CONSULTORIA': 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/30 dark:text-indigo-300',
    'CONCESION': 'bg-teal-100 text-teal-800 dark:bg-teal-900/30 dark:text-teal-300',
    'INTERADMINISTRATIVO': 'bg-gray-100 text-gray-800 dark:bg-gray-800/30 dark:text-gray-300',
    'CONVENIO_ASOCIACION': 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    'ARRENDAMIENTO': 'bg-cyan-100 text-cyan-800 dark:bg-cyan-900/30 dark:text-cyan-300',
    'COMODATO': 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300',
    'ENCARGO_FIDUCIARIO': 'bg-pink-100 text-pink-800 dark:bg-pink-900/30 dark:text-pink-300',
    'FIDUCIA_PUBLICA': 'bg-violet-100 text-violet-800 dark:bg-violet-900/30 dark:text-violet-300',
    'EMPRESTITO': 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
    // Tipos No Contractuales
    'NOMINA': 'bg-slate-100 text-slate-800 dark:bg-slate-800/30 dark:text-slate-300',
    'SEGURIDAD_SOCIAL': 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-300',
    'SERVICIOS_PUBLICOS': 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-300',
    'VIATICOS': 'bg-lime-100 text-lime-800 dark:bg-lime-900/30 dark:text-lime-300',
    'GASTOS_GENERALES': 'bg-neutral-100 text-neutral-800 dark:bg-neutral-800/30 dark:text-neutral-300',
    'TRANSFERENCIAS': 'bg-sky-100 text-sky-800 dark:bg-sky-900/30 dark:text-sky-300',
    'SENTENCIAS': 'bg-rose-100 text-rose-800 dark:bg-rose-900/30 dark:text-rose-300',
    'OTROS_NO_CONTRACTUALES': 'bg-stone-100 text-stone-800 dark:bg-stone-800/30 dark:text-stone-300',
  }
  
  return colores[tipo] || 'bg-gray-100 text-gray-800 dark:bg-gray-800/30 dark:text-gray-300'
}

/**
 * Validar si una fecha está en formato válido
 * Reutilizable para validaciones de fecha en todos los módulos
 */
export const esFechaValida = (fecha: string): boolean => {
  if (!fecha || fecha.trim() === '') return false
  const fechaObj = new Date(fecha)
  return fechaObj instanceof Date && !isNaN(fechaObj.getTime())
}

/**
 * Calcular diferencia en días entre dos fechas
 * Reutilizable para cálculos de vigencia, plazos, etc.
 */
export const calcularDiferenciaDias = (fechaInicio: string, fechaFin: string): number => {
  if (!esFechaValida(fechaInicio) || !esFechaValida(fechaFin)) return 0
  
  const inicio = new Date(fechaInicio)
  const fin = new Date(fechaFin)
  const diffTime = fin.getTime() - inicio.getTime()
  return Math.ceil(diffTime / (1000 * 60 * 60 * 24))
}

/**
 * Validar si un valor monetario está en rango válido
 * Reutilizable para validaciones de valores en todos los módulos
 */
export const esValorMonetarioValido = (valor: number, minimo: number = 0, maximo: number = Number.MAX_SAFE_INTEGER): boolean => {
  return typeof valor === 'number' && 
         !isNaN(valor) && 
         valor >= minimo && 
         valor <= maximo
}

/**
 * Formatear código presupuestal con guiones para mejor legibilidad
 * Reutilizable para códigos de rubro, CDP, RP, etc.
 */
export const formatearCodigoPresupuestal = (codigo: string): string => {
  if (!codigo || codigo.trim() === '') return ''
  
  // Para códigos largos (más de 8 caracteres), agregar guiones cada 4 dígitos
  if (codigo.length > 8) {
    return codigo.replace(/(\d{4})(?=\d)/g, '$1-')
  }
  
  return codigo
}

/**
 * Obtener inicial del mes en español
 * Reutilizable para cronogramas y calendarios
 */
export const getInicialMes = (fecha: string | Date): string => {
  const fechaObj = typeof fecha === 'string' ? new Date(fecha) : fecha
  const meses = ['E', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D']
  return meses[fechaObj.getMonth()]
}

/**
 * Agrupar elementos por criterio para reportes y tablas
 * Reutilizable para agrupaciones de datos presupuestales
 */
export const agruparPor = <T>(array: T[], criterio: (item: T) => string): Record<string, T[]> => {
  return array.reduce((grupos, item) => {
    const clave = criterio(item)
    if (!grupos[clave]) {
      grupos[clave] = []
    }
    grupos[clave].push(item)
    return grupos
  }, {} as Record<string, T[]>)
}

// Exportación por defecto para facilitar importación
export default {
  formatearMonedaColombiana,
  formatearFechaColombiana,
  formatearFechaHoraColombiana,
  formatearNumeroGrande,
  formatearPorcentaje,
  getColoresEstadoDocumento,
  getEtiquetaModalidadPago,
  getColorTipoContrato,
  esFechaValida,
  calcularDiferenciaDias,
  esValorMonetarioValido,
  formatearCodigoPresupuestal,
  getInicialMes,
  agruparPor
}