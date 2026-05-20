/**
 * Centros de Costos / Fuentes de Recursos por Tipo de Entidad
 * 
 * Según el marco fiscal colombiano, cada tipo de entidad tiene
 * diferentes fuentes de recursos para financiar sus gastos:
 * 
 * - EICE (Acueducto/Alcantarillado/Aseo): Centros de costo operativos
 * - Personería/Concejo Municipal: Solo transferencias de la Alcaldía
 * - Alcaldías: Múltiples fuentes (SGP, SGR, Propios, etc.)
 */

// ============================================================================
// EICE - Empresa Industrial y Comercial del Estado (Servicios Públicos)
// ============================================================================
export const CentroCostoEICE = {
  ADMINISTRATIVO: 'Administrativo',
  ACUEDUCTO: 'Acueducto',
  ALCANTARILLADO: 'Alcantarillado',
  ASEO: 'Aseo',
} as const

export type CentroCostoEICE = typeof CentroCostoEICE[keyof typeof CentroCostoEICE]

export const CENTROS_COSTO_EICE: string[] = [
  CentroCostoEICE.ADMINISTRATIVO,
  CentroCostoEICE.ACUEDUCTO,
  CentroCostoEICE.ALCANTARILLADO,
  CentroCostoEICE.ASEO,
]

// ============================================================================
// ALCALDÍAS MUNICIPALES
// Fuentes de recursos según Decreto 111/1996 y Ley 715/2001
// ============================================================================
export const CENTROS_COSTO_ALCALDIA: string[] = [
  // RECURSOS PROPIOS (Ingresos tributarios y no tributarios del municipio)
  'Recursos propios',
  
  // SISTEMA GENERAL DE PARTICIPACIONES (SGP) - Ley 715/2001
  'SGP - Educación',
  'SGP - Salud',
  'SGP - Agua potable y saneamiento básico',
  'SGP - Propósito general',
  'SGP - Alimentación escolar (PAE)',
  'SGP - Primera infancia',
  
  // SISTEMA GENERAL DE REGALÍAS (SGR) - Ley 1530/2012
  'SGR - Inversión regional',
  'SGR - Ciencia, tecnología e innovación',
  
  // OTRAS FUENTES
  'Cofinanciación departamental',
  'Cofinanciación nacional',
  'Convenios interadministrativos',
  'Crédito interno',
  'Crédito externo',
  'Donaciones',
  'Recursos de capital',
]

// ============================================================================
// PERSONERÍAS Y CONCEJOS MUNICIPALES
// Entidades que dependen exclusivamente del presupuesto municipal
// ============================================================================
export const CENTROS_COSTO_PERSONERIA: string[] = [
  'Transferencias de la Alcaldía',
]

// Alias para Concejo Municipal (misma fuente que Personería)
export const CENTROS_COSTO_CONCEJO = CENTROS_COSTO_PERSONERIA

// ============================================================================
// FUNCIÓN PRINCIPAL
// ============================================================================
export type TipoEntidadCentroCostos = 'PUBLICA' | 'PERSONERIA' | 'CONCEJO' | 'EICE' | 'ALCALDIA'

export function obtenerCentrosCostosPorEntidad(
  tipo: TipoEntidadCentroCostos
): string[] {
  switch (tipo) {
    case 'EICE':
      return CENTROS_COSTO_EICE
    case 'PERSONERIA':
    case 'CONCEJO':
      return CENTROS_COSTO_PERSONERIA
    case 'ALCALDIA':
    case 'PUBLICA':
    default:
      return CENTROS_COSTO_ALCALDIA
  }
}
