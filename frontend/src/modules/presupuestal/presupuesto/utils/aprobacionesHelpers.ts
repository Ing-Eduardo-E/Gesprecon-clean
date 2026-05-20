/**
 * Utilidades para integración del sistema de aprobaciones
 * Funciones helper para validar estados y mostrar advertencias
 */

import { AprobacionesPresupuestalesService } from '../services/aprobacionesService'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import { TIPOS_PRESUPUESTO } from '../../shared/types/aprobaciones.types'
import type { EstadoAprobacionResponse } from '../../shared/types/aprobaciones.types'

/**
 * Hook/utility para verificar si una operación presupuestal está permitida
 */
export const validarOperacionPresupuestal = async (
  tipoPresupuesto: TipoPresupuesto,
  vigenciaFiscal: number,
  operacion: string = 'modificar_rubro'
): Promise<{
  permitida: boolean
  mensaje?: string
  requiereAprobacion: boolean
}> => {
  try {
    const validacion = await AprobacionesPresupuestalesService.validarOperacion(
      tipoPresupuesto, 
      vigenciaFiscal, 
      operacion
    )
    
    return {
      permitida: validacion.permitida,
      mensaje: validacion.motivo,
      requiereAprobacion: validacion.requiere_aprobacion
    }
  } catch {
    return {
      permitida: false,
      mensaje: 'Error al validar la operación. Contacte al administrador.',
      requiereAprobacion: true
    }
  }
}

/**
 * Obtener mensaje de estado para mostrar en formularios
 */
export const obtenerMensajeEstadoAprobacion = (
  aprobado: boolean,
  tipoPresupuesto: TipoPresupuesto
): {
  tipo: 'success' | 'warning' | 'error'
  mensaje: string
  icono: 'lock' | 'unlock' | 'warning'
} => {
  if (aprobado) {
    return {
      tipo: 'warning',
      mensaje: `El presupuesto de ${tipoPresupuesto.toLowerCase()} está aprobado y bloqueado contra modificaciones`,
      icono: 'lock'
    }
  } else {
    return {
      tipo: 'success',
      mensaje: `El presupuesto de ${tipoPresupuesto.toLowerCase()} permite modificaciones`,
      icono: 'unlock'
    }
  }
}

/**
 * Formatear fecha de aprobación para mostrar
 */
export const formatearFechaAprobacion = (fecha?: string): string => {
  if (!fecha) return 'No aprobado'
  
  return new Date(fecha).toLocaleDateString('es-CO', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

/**
 * Obtener color CSS para badges de estado
 */
export const obtenerColorEstadoAprobacion = (aprobado: boolean): string => {
  return aprobado 
    ? 'bg-green-100 text-green-800 border-green-200'
    : 'bg-yellow-100 text-yellow-800 border-yellow-200'
}

/**
 * Verificar permisos de usuario para operaciones de aprobación
 */
export const verificarPermisosAprobacion = async (): Promise<{
  puedeAprobar: boolean
  puedeDesaprobar: boolean
  limitaciones: string[]
}> => {
  try {
    const permisos = await AprobacionesPresupuestalesService.verificarPermisos()
    return {
      puedeAprobar: permisos.puede_aprobar,
      puedeDesaprobar: permisos.puede_desaprobar,
      limitaciones: permisos.limitaciones
    }
  } catch {
    return {
      puedeAprobar: false,
      puedeDesaprobar: false,
      limitaciones: ['Error al verificar permisos']
    }
  }
}

/**
 * Verificar rápidamente si un presupuesto está aprobado
 * Útil para validaciones síncronas con datos en caché
 *
 * @param estadoAprobacion - Estado de aprobación obtenido del servicio
 * @param tipo - Tipo de presupuesto (INGRESO o GASTO)
 * @returns boolean - true si el presupuesto está aprobado, false en caso contrario
 *
 * @example
 * ```typescript
 * const estado = await AprobacionesPresupuestalesService.consultarEstado(vigencia)
 * const aprobado = verificarPresupuestoAprobado(estado, TIPOS_PRESUPUESTO.GASTO)
 * if (aprobado) {
 *   // Mostrar advertencia o bloquear edición
 * }
 * ```
 */
export const verificarPresupuestoAprobado = (
  estadoAprobacion: EstadoAprobacionResponse | null,
  tipo: TipoPresupuesto
): boolean => {
  if (!estadoAprobacion) return false

  return tipo === TIPOS_PRESUPUESTO.INGRESO
    ? estadoAprobacion.INGRESO?.aprobado || false
    : estadoAprobacion.GASTO?.aprobado || false
}

/**
 * Obtener mensaje descriptivo del estado de aprobación
 *
 * @param estadoAprobacion - Estado de aprobación obtenido del servicio
 * @param tipo - Tipo de presupuesto (INGRESO o GASTO)
 * @returns Objeto con información del estado
 */
export const obtenerInfoEstadoAprobacion = (
  estadoAprobacion: EstadoAprobacionResponse | null,
  tipo: TipoPresupuesto
): {
  aprobado: boolean
  fecha?: string
  aprobadoPor?: string
  mensaje: string
} => {
  if (!estadoAprobacion) {
    return {
      aprobado: false,
      mensaje: 'Estado de aprobación no disponible'
    }
  }

  const info = tipo === TIPOS_PRESUPUESTO.INGRESO
    ? estadoAprobacion.INGRESO
    : estadoAprobacion.GASTO

  if (!info) {
    return {
      aprobado: false,
      mensaje: `Presupuesto de ${tipo.toLowerCase()} no configurado`
    }
  }

  return {
    aprobado: info.aprobado,
    fecha: info.fecha_aprobacion,
    aprobadoPor: info.aprobado_por,
    mensaje: info.aprobado
      ? `Presupuesto de ${tipo.toLowerCase()} aprobado y bloqueado`
      : `Presupuesto de ${tipo.toLowerCase()} permite modificaciones`
  }
}