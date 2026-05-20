/**
 * formatters.ts
 * Sistema GESPRECON - Funciones de formateo
 * 
 * Utilidades para formatear valores (moneda, fechas, números, etc.)
 */

/**
 * Formatea un valor como moneda colombiana (COP)
 */
export function formatearMoneda(valor: number | string | null | undefined): string {
  if (valor === null || valor === undefined) return '$0'
  const numValue = typeof valor === 'string' ? parseFloat(valor) : valor
  if (isNaN(numValue)) return '$0'
  
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(numValue)
}

/**
 * Alias en inglés para formatearMoneda
 */
export const formatCurrency = formatearMoneda

/**
 * Formatea una fecha en formato DD/MM/YYYY
 */
export function formatearFecha(fecha: string | Date | null | undefined): string {
  if (!fecha) return ''
  
  const dateObj = typeof fecha === 'string' ? new Date(fecha) : fecha
  if (isNaN(dateObj.getTime())) return ''
  
  return new Intl.DateTimeFormat('es-CO', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  }).format(dateObj)
}

/**
 * Alias en inglés para formatearFecha
 */
export const formatDate = formatearFecha

/**
 * Formatea una fecha con hora
 */
export function formatearFechaHora(fecha: string | Date | null | undefined): string {
  if (!fecha) return ''
  
  const dateObj = typeof fecha === 'string' ? new Date(fecha) : fecha
  if (isNaN(dateObj.getTime())) return ''
  
  return new Intl.DateTimeFormat('es-CO', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  }).format(dateObj)
}

/**
 * Alias en inglés para formatearFechaHora
 */
export const formatDateTime = formatearFechaHora

/**
 * Formatea un número con separadores de miles
 */
export function formatearNumero(valor: number | string | null | undefined, decimales: number = 0): string {
  if (valor === null || valor === undefined) return '0'
  const numValue = typeof valor === 'string' ? parseFloat(valor) : valor
  if (isNaN(numValue)) return '0'
  
  return new Intl.NumberFormat('es-CO', {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales
  }).format(numValue)
}

/**
 * Formatea un porcentaje
 */
export function formatearPorcentaje(valor: number | string | null | undefined, decimales: number = 2): string {
  if (valor === null || valor === undefined) return '0%'
  const numValue = typeof valor === 'string' ? parseFloat(valor) : valor
  if (isNaN(numValue)) return '0%'
  
  return new Intl.NumberFormat('es-CO', {
    style: 'percent',
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales
  }).format(numValue / 100)
}

/**
 * Formatea un NIT colombiano (XXX.XXX.XXX-X)
 */
export function formatearNIT(nit: string | null | undefined): string {
  if (!nit) return ''
  
  // Remover todo excepto números
  const clean = nit.replace(/\D/g, '')
  
  if (clean.length < 2) return clean
  
  const base = clean.slice(0, -1)
  const dv = clean.slice(-1)
  
  // Formatear con puntos
  const formatted = base.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
  
  return `${formatted}-${dv}`
}

/**
 * Capitaliza la primera letra de cada palabra
 */
export function capitalizar(texto: string | null | undefined): string {
  if (!texto) return ''
  return texto
    .toLowerCase()
    .split(' ')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ')
}

/**
 * Trunca un texto a una longitud máxima
 */
export function truncar(texto: string | null | undefined, maxLength: number): string {
  if (!texto) return ''
  if (texto.length <= maxLength) return texto
  return texto.slice(0, maxLength) + '...'
}

/**
 * Formatea bytes a unidades legibles (KB, MB, GB)
 */
export function formatearBytes(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined || bytes === 0) return '0 Bytes'
  
  const k = 1024
  const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}
