/**
 * Utilidades para detectar automáticamente el tipo de operación y fuente de financiación
 * basado en códigos CCPET (Catálogo de Clasificación Presupuestal para Entidades Territoriales)
 */

import { TipoOperacionCDP, FuenteFinanciacionCDP } from '../types/cdp.types'
import { logger } from '@/utils/logger'

/**
 * Detecta el tipo de operación basado en el código CCPET del rubro presupuestal
 * ✅ VERSIÓN MEJORADA con detección más granular y mapeo específico
 */
export function detectarTipoOperacionPorCCPET(codigoCCPET: string): TipoOperacionCDP | null {
  if (!codigoCCPET) return null

  // Normalizar código (quitar espacios y puntos)
  const codigo = codigoCCPET.replace(/[\s.]/g, '').toUpperCase()

  // 🎯 PRIMERO: Verificar mapeo específico de códigos exactos
  const codigoCorto = codigo.substring(0, 5) // Tomar primeros 5 dígitos (ej: 21201)
  const mapeoEspecifico = MAPEO_CCPET_ESPECIALES[codigoCorto]
  if (mapeoEspecifico) {
    logger.debug(`🎯 [DeteccionEspecifica] Código ${codigoCorto} mapeado específicamente a: ${mapeoEspecifico.tipo}`)
    return mapeoEspecifico.tipo
  }

  // 🎯 SEGUNDO: Detección por subcategorías específicas (más granular)
  
  // 2.1.1.01 - Sueldos básicos → TP1_NOMINA
  if (codigo.startsWith('21101')) {
    return TipoOperacionCDP.TP1_NOMINA
  }

  // 2.1.1.02 - Sobresueldos → TP1_NOMINA  
  if (codigo.startsWith('21102')) {
    return TipoOperacionCDP.TP1_NOMINA
  }

  // 2.1.2.01 - Cesantías → TP3_PRESTACIONES_SOCIALES
  if (codigo.startsWith('21201')) {
    return TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES
  }

  // 2.1.2.02 - Prima de servicios → TP3_PRESTACIONES_SOCIALES
  if (codigo.startsWith('21202')) {
    return TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES
  }

  // 2.1.2.03 - Vacaciones → TP3_PRESTACIONES_SOCIALES
  if (codigo.startsWith('21203')) {
    return TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES
  }

  // 2.1.2.04 - Prima de Navidad → TP3_PRESTACIONES_SOCIALES
  if (codigo.startsWith('21204')) {
    return TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES
  }

  // 2.1.3.01 - Aportes salud → TP2_CONTRIBUCIONES_NOMINA
  if (codigo.startsWith('21301')) {
    return TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA
  }

  // 2.1.3.02 - Aportes pensión → TP2_CONTRIBUCIONES_NOMINA
  if (codigo.startsWith('21302')) {
    return TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA
  }

  // 2.1.3.03 - Aportes riesgos laborales → TP2_CONTRIBUCIONES_NOMINA
  if (codigo.startsWith('21303')) {
    return TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA
  }

  // 2.1.3.04 - Aportes parafiscales → TP2_CONTRIBUCIONES_NOMINA
  if (codigo.startsWith('21304')) {
    return TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA
  }

  // 2.1.5.01 - Auxilio transporte → TP1_NOMINA
  if (codigo.startsWith('21501')) {
    return TipoOperacionCDP.TP1_NOMINA
  }

  // 🎯 TERCERO: Detección por grupos generales (fallback)

  // 2.1.1 - Servicios Personales (Salarios, sueldos, sobresueldos)
  if (codigo.startsWith('211')) {
    logger.debug(`📊 [DeteccionGrupal] Código ${codigo} clasificado como TP1_NOMINA (Servicios Personales)`)
    return TipoOperacionCDP.TP1_NOMINA
  }

  // 2.1.2 - Prestaciones Sociales (Cesantías, primas, vacaciones)
  if (codigo.startsWith('212')) {
    logger.debug(`📊 [DeteccionGrupal] Código ${codigo} clasificado como TP3_PRESTACIONES_SOCIALES (Prestaciones Sociales)`)
    return TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES
  }

  // 2.1.3 - Aportes Patronales (Salud, pensión, riesgos, SENA, ICBF)
  if (codigo.startsWith('213')) {
    logger.debug(`📊 [DeteccionGrupal] Código ${codigo} clasificado como TP2_CONTRIBUCIONES_NOMINA (Aportes Patronales)`)
    return TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA
  }

  // 2.1.4 - Indemnizaciones Laborales → TP3_PRESTACIONES_SOCIALES
  if (codigo.startsWith('214')) {
    return TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES
  }

  // 2.1.5 - Otros Gastos de Personal (Auxilios, bonificaciones) → TP1_NOMINA
  if (codigo.startsWith('215')) {
    return TipoOperacionCDP.TP1_NOMINA
  }

  // 🚗 Viáticos y gastos de transporte
  if (codigo.includes('VIATICOS') || codigo.includes('TRANSPORTE') || codigo.startsWith('223')) {
    logger.debug(`🚗 [DeteccionEspecial] Código ${codigo} clasificado como TP4_VIATICOS_GASTOS_TRANSPORTE`)
    return TipoOperacionCDP.TP4_VIATICOS_GASTOS_TRANSPORTE
  }

  // 💳 Servicio de la deuda
  if (codigo.includes('DEUDA') || codigo.includes('INTERES') || codigo.startsWith('24')) {
    logger.debug(`💳 [DeteccionEspecial] Código ${codigo} clasificado como TP5_SERVICIO_DEUDA`)
    return TipoOperacionCDP.TP5_SERVICIO_DEUDA
  }

  // 🏗️ Contratos específicos basados en códigos CCPET
  
  // Obra pública
  if (codigo.startsWith('22') && (codigo.includes('OBRA') || codigo.includes('CONSTRUCCION'))) {
    logger.debug(`🏗️ [DeteccionContrato] Código ${codigo} clasificado como C4_OBRA_PUBLICA`)
    return TipoOperacionCDP.C4_OBRA_PUBLICA
  }

  // Mantenimiento y reparación
  if (codigo.includes('MANTENIMIENTO') || codigo.includes('REPARACION')) {
    logger.debug(`🔧 [DeteccionContrato] Código ${codigo} clasificado como C3_MANTENIMIENTO_REPARACION`)
    return TipoOperacionCDP.C3_MANTENIMIENTO_REPARACION
  }

  // Compra, venta y suministro
  if (codigo.includes('SUMINISTRO') || codigo.includes('COMPRA') || codigo.includes('ADQUISICION')) {
    logger.debug(`📦 [DeteccionContrato] Código ${codigo} clasificado como C5_COMPRA_VENTA_SUMINISTRO`)
    return TipoOperacionCDP.C5_COMPRA_VENTA_SUMINISTRO
  }

  // Servicios profesionales y consultorías
  if (codigo.includes('CONSULTORIA') || codigo.includes('ASESORIA')) {
    logger.debug(`👨‍💼 [DeteccionContrato] Código ${codigo} clasificado como C2_CONSULTORIAS`)
    return TipoOperacionCDP.C2_CONSULTORIAS
  }

  // Prestación de servicios (general)
  if (codigo.includes('SERVICIO')) {
    logger.debug(`🔧 [DeteccionContrato] Código ${codigo} clasificado como C1_PRESTACION_SERVICIOS`)
    return TipoOperacionCDP.C1_PRESTACION_SERVICIOS
  }

  // 🔧 Por defecto para otros tipos de contrato
  logger.debug(`❓ [DeteccionDefault] Código ${codigo} no reconocido, asignando C12_OTROS`)
  return TipoOperacionCDP.C12_OTROS
}

/**
 * Detecta si es un gasto de nómina basado en código CCPET
 */
export function esGastoNomina(codigoCCPET: string): boolean {
  if (!codigoCCPET) return false

  const codigo = codigoCCPET.replace(/[\s.]/g, '').toUpperCase()
  
  // Todos los códigos que empiecen con 21 (2.1) son gastos de funcionamiento - personal
  return codigo.startsWith('21')
}

/**
 * Detecta la fuente de financiación recomendada basada en el tipo de gasto
 */
export function detectarFuenteFinanciacion(codigoCCPET: string, tipoOperacion?: TipoOperacionCDP): FuenteFinanciacionCDP {
  // Para gastos de nómina, siempre recursos propios
  if (esGastoNomina(codigoCCPET)) {
    return FuenteFinanciacionCDP.FF1_RECURSOS_PROPIOS
  }

  // Para tipos específicos de operación
  switch (tipoOperacion) {
    case TipoOperacionCDP.TP1_NOMINA:
    case TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA:
    case TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES:
      return FuenteFinanciacionCDP.FF1_RECURSOS_PROPIOS

    case TipoOperacionCDP.TP5_SERVICIO_DEUDA:
      return FuenteFinanciacionCDP.FF9_CREDITOS

    default:
      return FuenteFinanciacionCDP.FF1_RECURSOS_PROPIOS
  }
}

/**
 * Obtiene información descriptiva sobre la detección automática
 */
export function obtenerInfoDeteccion(codigoCCPET: string) {
  const tipoOperacion = detectarTipoOperacionPorCCPET(codigoCCPET)
  const esNomina = esGastoNomina(codigoCCPET)
  const fuenteFinanciacion = detectarFuenteFinanciacion(codigoCCPET, tipoOperacion || undefined)

  return {
    tipoOperacion,
    fuenteFinanciacion,
    esNomina,
    razon: esNomina 
      ? '💰 Gasto de nómina detectado automáticamente por código CCPET'
      : '🔧 Tipo de operación sugerido por código CCPET'
  }
}

/**
 * Mapeo de códigos CCPET específicos para casos especiales
 */
export const MAPEO_CCPET_ESPECIALES: Record<string, { tipo: TipoOperacionCDP; descripcion: string }> = {
  // Subcategorías específicas de nómina
  '21101': { tipo: TipoOperacionCDP.TP1_NOMINA, descripcion: 'Sueldos y Salarios' },
  '21201': { tipo: TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES, descripcion: 'Cesantías' },
  '21202': { tipo: TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES, descripcion: 'Prima de Servicios' },
  '21203': { tipo: TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES, descripcion: 'Vacaciones' },
  '21204': { tipo: TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES, descripcion: 'Prima de Navidad' },
  '21301': { tipo: TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA, descripcion: 'Aportes a salud' },
  '21302': { tipo: TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA, descripcion: 'Aportes a pensión' },
  '21303': { tipo: TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA, descripcion: 'Aportes a riesgos laborales' },
  '21304': { tipo: TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA, descripcion: 'Aportes parafiscales' },
  '21501': { tipo: TipoOperacionCDP.TP1_NOMINA, descripcion: 'Auxilio de transporte' },
  '21502': { tipo: TipoOperacionCDP.TP1_NOMINA, descripcion: 'Bonificaciones' }
}
