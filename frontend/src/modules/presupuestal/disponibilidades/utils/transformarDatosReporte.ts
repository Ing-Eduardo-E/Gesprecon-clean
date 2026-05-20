/**
 * Utilidades para transformar datos de CDP a formato de reporte
 * Convierte DisponibilidadPresupuestal a DatosCDPReporte para generación PDF
 *
 * NOTA: Funcionalidad de reportes temporalmente deshabilitada mientras se completa integración base del módulo CDP
 */

import { toISODateString } from '@/utils/dateUtils'

import type { DisponibilidadPresupuestal } from '../types/cdp.types'
import { logger } from '@/utils/logger'

// 🚧 TEMPORALMENTE COMENTADO - Módulo de reportes deshabilitado
// import {
//   DatosCDPReporte,
//   ConfiguracionEmpresaReporte,
//   TipoDocumentoPresupuestal,
//   RubroReporte
// } from '../../reportes/types'
// import { valorEnLetras } from '../../reportes/utils'
// import { configuracionEmpresaService } from '../../reportes/services'

// Tipos temporales para mantener compatibilidad
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type ConfiguracionEmpresaReporte = any
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type DatosCDPReporte = any
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type RubroReporte = any
const TipoDocumentoPresupuestal = { CDP: 'CDP' }
// eslint-disable-next-line @typescript-eslint/no-unused-vars
const valorEnLetras = (_valor: number) => 'Pendiente'
const configuracionEmpresaService = { obtenerConfiguracion: async () => ({}) }

/**
 * Configuración mock de empresa para desarrollo
 * TODO: Reemplazar por configuración real desde API
 */
const CONFIGURACION_EMPRESA_MOCK: ConfiguracionEmpresaReporte = {
  id: 'mock-empresa-1',
  nombre: 'PERSONERÍA MUNICIPAL DE ALBÁN',
  nit: '814002965-4',
  direccion: 'Centro Administrativo Municipal "CAM" Calle 4 No. 2-04',
  telefono: '3166968618',
  codigo_postal: '521050',
  logo: '', // Sin logo por defecto

  responsables: {
    secretario_hacienda: {
      nombre: 'Ángela Yamilde Zambrano Cerón',
      cargo: 'Secretaria Personería de Albán',
      mostrar_en_reporte: true
    }
  },

  plantillas_texto: {
    texto_cdp: 'Que en el presupuesto de gastos de la {{empresa.nombre}}, vigencia fiscal {{vigencia}}, se genera una Disponibilidad Presupuestal por concepto de:',
    texto_rp: 'Que en el presupuesto de gastos de la {{empresa.nombre}}, vigencia fiscal {{vigencia}}, se genera un Registro Presupuestal por concepto de:',
    texto_op: 'Que en el presupuesto de gastos de la {{empresa.nombre}}, vigencia fiscal {{vigencia}}, se genera una Obligación Presupuestal por concepto de:',
    texto_pp: 'Que en el presupuesto de gastos de la {{empresa.nombre}}, vigencia fiscal {{vigencia}}, se genera un Pago Presupuestal por concepto de:',
    texto_ce: 'Que en el presupuesto de gastos de la {{empresa.nombre}}, vigencia fiscal {{vigencia}}, se genera un Comprobante de Egreso por concepto de:'
  },

  configuracion_visual: {
    color_principal: '#1e40af',
    fuente_titulo: 'Arial',
    fuente_cuerpo: 'Arial',
    mostrar_watermark: false
  }
}

/**
 * Extrae el año de vigencia desde diferentes formatos de fecha
 */
function extraerVigencia(cdp: DisponibilidadPresupuestal): number {
  // Prioridad: vigencia_fiscal del CDP > fecha_expedicion > fecha_elaboracion
  if ((cdp as Record<string, unknown>).vigencia_fiscal) {
    return Number((cdp as Record<string, unknown>).vigencia_fiscal)
  }

  const fechaStr = cdp.fecha_expedicion || cdp.fecha_elaboracion

  if (fechaStr) {
    const fecha = new Date(fechaStr)
    if (!isNaN(fecha.getTime())) {
      return fecha.getFullYear()
    }
  }

  // Fallback: 0 indica que no se pudo determinar la vigencia
  return 0
}

/**
 * Convierte detalles multirrubro a formato de reporte
 */
function convertirRubrosMultirrubro(cdp: DisponibilidadPresupuestal): RubroReporte[] {
  if (cdp.detalles && cdp.detalles.length > 0) {
    return cdp.detalles.map(detalle => ({
      codigo_completo: detalle.rubro_codigo || `RUBRO-${detalle.id}`,
      nombre_cuenta: detalle.rubro_nombre || 'Rubro sin nombre',
      valor: detalle.valor
    }))
  }

  // CDP de rubro único
  return [{
    codigo_completo: cdp.rubro_codigo_completo || 'SIN-CODIGO',
    nombre_cuenta: cdp.rubro_presupuestal_nombre || 'Rubro sin nombre',
    valor: cdp.valor_solicitado
  }]
}

/**
 * Determina la fecha de expedición para el reporte
 * Solo usa fecha_expedicion, no hace fallback a fecha_elaboracion
 */
function determinarFechaExpedicion(cdp: DisponibilidadPresupuestal): Date {
  // Usar únicamente fecha de expedición - es la fecha oficial del documento
  if (cdp.fecha_expedicion) {
    const fecha = new Date(cdp.fecha_expedicion)
    if (!isNaN(fecha.getTime())) {
      return fecha
    }
  }

  // Si no tiene fecha de expedición, usar fecha actual como placeholder
  // En un sistema real, todos los CDPs deberían tener fecha_expedicion
  logger.warn(`CDP ${cdp.numero_cdp} sin fecha_expedicion válida, usando fecha actual`)
  return new Date()
}

/**
 * Transforma DisponibilidadPresupuestal a DatosCDPReporte
 */
export function transformarCDPAReporte(
  cdp: DisponibilidadPresupuestal,
  configuracionEmpresa?: ConfiguracionEmpresaReporte
): DatosCDPReporte {
  logger.debug('🔍 [DEBUG] transformarCDPAReporte - CDP recibido:', {
    numero_cdp: cdp.numero_cdp,
    id: cdp.id,
    fecha_expedicion_raw: cdp.fecha_expedicion,
    fecha_elaboracion_raw: cdp.fecha_elaboracion,
    estado: cdp.estado
  })

  const empresa = configuracionEmpresa || CONFIGURACION_EMPRESA_MOCK
  const vigencia = extraerVigencia(cdp)
  const fechaExpedicion = determinarFechaExpedicion(cdp)

  logger.debug('✅ [DEBUG] fechaExpedicion determinada:', fechaExpedicion.toISOString())

  const rubros = convertirRubrosMultirrubro(cdp)

  // Sobrescribir responsables con los datos específicos del CDP si existen
  if (cdp.responsable_presupuesto_nombre || (cdp.responsable_presupuesto && cdp.cargo_responsable)) {
    empresa.responsables = {
      ...empresa.responsables,
      responsable_cdp: {
        nombre: cdp.responsable_presupuesto_nombre || cdp.responsable_presupuesto,
        cargo: cdp.cargo_responsable,
        mostrar_en_reporte: true
      }
    }
  } else if (cdp.elaborado_por_nombre || cdp.elaborado_por) {
    // Fallback: usar elaborado_por como responsable temporal
    empresa.responsables = {
      ...empresa.responsables,
      responsable_cdp: {
        nombre: cdp.elaborado_por_nombre || cdp.elaborado_por,
        cargo: 'Responsable Presupuesto',
        mostrar_en_reporte: true
      }
    }
  }

  const datosReporte = {
    tipo_documento: TipoDocumentoPresupuestal.CDP,
    numero_documento: cdp.numero_cdp || `CDP-${cdp.id}`,
    fecha_expedicion: fechaExpedicion,
    vigencia_fiscal: vigencia,
    empresa: empresa,

    objeto: cdp.objeto_gasto,
    valor_total: cdp.valor_solicitado,
    valor_total_letras: valorEnLetras(cdp.valor_solicitado),
    rubros: rubros,

    // Información opcional
    beneficiario: (cdp.elaborado_por_nombre || cdp.elaborado_por) ? {
      nombre: cdp.elaborado_por_nombre || cdp.elaborado_por,
      identificacion: 'N/A' // TODO: Obtener del sistema de usuarios
    } : undefined,

    centro_costos: cdp.dependencia_solicitante,
    observaciones: cdp.observaciones,
    estado: cdp.estado, // Incluir el estado del CDP

    // ✨ NUEVOS CAMPOS: Datos directos de responsables para generar firmas
    // Estos campos permiten que reporteCDPService acceda directamente a los datos
    responsable_presupuesto: cdp.responsable_presupuesto_nombre || cdp.responsable_presupuesto,
    cargo_responsable: cdp.cargo_responsable,
    elaborado_por: cdp.elaborado_por_nombre || cdp.elaborado_por
  } as DatosCDPReporte

  logger.debug('🔍 [DEBUG] Datos de responsables en reporte CDP:', {
    responsable_presupuesto: datosReporte.responsable_presupuesto,
    cargo_responsable: datosReporte.cargo_responsable,
    elaborado_por: datosReporte.elaborado_por
  })

  return datosReporte
}

/**
 * Genera nombre de archivo para el reporte CDP
 */
export function generarNombreArchivoCDP(cdp: DisponibilidadPresupuestal): string {
  const fecha = determinarFechaExpedicion(cdp)
  const fechaStr = toISODateString(fecha) || fecha.toISOString().split('T')[0]
  const numero = cdp.numero_cdp?.replace(/[^\w-]/g, '_') || `CDP_${cdp.id}`

  return `${numero}_${fechaStr}.pdf`
}

/**
 * Obtiene configuración de empresa desde la API
 */
export async function obtenerConfiguracionEmpresa(empresaId?: number): Promise<ConfiguracionEmpresaReporte> {
  try {
    if (!empresaId) {
      throw new Error('ID de empresa requerido')
    }

    // @ts-expect-error - Mock temporal mientras se integra el sistema de reportes
    return await configuracionEmpresaService.obtenerConfiguracion(empresaId.toString())
  } catch (error) {
    logger.warn('Error obteniendo configuración de empresa, usando mock:', error)
    return CONFIGURACION_EMPRESA_MOCK
  }
}

/**
 * Valida que un CDP tenga los datos mínimos para generar reporte
 */
export function validarCDPParaReporte(cdp: DisponibilidadPresupuestal): string[] {
  const errores: string[] = []

  if (!cdp.objeto_gasto?.trim()) {
    errores.push('Objeto del gasto es requerido')
  }

  if (!cdp.valor_solicitado || cdp.valor_solicitado <= 0) {
    errores.push('Valor solicitado debe ser mayor a cero')
  }

  if (!cdp.numero_cdp?.trim() && !cdp.id) {
    errores.push('Número CDP o ID es requerido')
  }

  // Validar rubros
  const rubros = convertirRubrosMultirrubro(cdp)
  if (rubros.length === 0) {
    errores.push('Debe tener al menos un rubro asociado')
  }

  const totalRubros = rubros.reduce((sum, rubro) => sum + rubro.valor, 0)
  if (Math.abs(totalRubros - cdp.valor_solicitado) > 0.01) {
    errores.push('La suma de rubros no coincide con el valor total')
  }

  return errores
}

/**
 * Información de estado para mostrar en la interfaz
 */
export function obtenerInfoEstadoCDP(cdp: DisponibilidadPresupuestal) {
  return {
    puedeGenerarReporte: validarCDPParaReporte(cdp).length === 0,
    tieneMultirrubro: (cdp.detalles?.length || 0) > 1,
    fechaExpedicion: determinarFechaExpedicion(cdp),
    vigenciaFiscal: extraerVigencia(cdp),
    totalRubros: cdp.detalles?.length || 1
  }
}