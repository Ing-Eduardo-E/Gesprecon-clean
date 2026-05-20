/**
 * Formateadores de datos para el módulo de contabilidad.
 * Todos los valores monetarios deben ser string|number (Decimal del backend).
 */

const COP = new Intl.NumberFormat('es-CO', {
  style: 'currency',
  currency: 'COP',
  minimumFractionDigits: 0,
  maximumFractionDigits: 0,
})

const NUMBER_ES = new Intl.NumberFormat('es-CO', {
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
})

const DATE_ES = new Intl.DateTimeFormat('es-CO', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  timeZone: 'America/Bogota',
})

/** Formatea un valor a COP: "$1.250.000" */
export function formatCOP(value: number | string | null | undefined): string {
  if (value === null || value === undefined || value === '') return '—'
  const n = typeof value === 'string' ? parseFloat(value) : value
  if (isNaN(n)) return '—'
  return COP.format(n)
}

/** Formatea un número con separadores de miles: "1.250.000" */
export function formatNumber(value: number | string | null | undefined): string {
  if (value === null || value === undefined || value === '') return '—'
  const n = typeof value === 'string' ? parseFloat(value) : value
  if (isNaN(n)) return '—'
  return NUMBER_ES.format(n)
}

/** Formatea una fecha ISO a DD/MM/AAAA (zona Colombia) */
export function formatDate(value: string | null | undefined): string {
  if (!value) return '—'
  try {
    const d = new Date(value)
    if (isNaN(d.getTime())) return '—'
    return DATE_ES.format(d)
  } catch {
    return '—'
  }
}

/** Formatea un porcentaje: 0.045 → "4.50%" */
export function formatPercent(value: number | null | undefined, decimals = 2): string {
  if (value === null || value === undefined || isNaN(value)) return '—'
  return `${(value * 100).toFixed(decimals)}%`
}

/** Formato cuentas contables: 1105 → "1105" (sin transformación adicional) */
export function formatCuenta(codigo: string | null | undefined): string {
  return codigo ?? '—'
}
