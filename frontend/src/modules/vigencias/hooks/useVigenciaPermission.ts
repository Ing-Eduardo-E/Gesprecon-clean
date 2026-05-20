/**
 * Hook: useVigenciaPermission
 * Sistema GESPRECON - Frontend
 *
 * Hook para verificar permisos según el estado de la vigencia actual
 */

import { useMemo } from 'react'
import { useVigencia } from './useVigencia'
import {
  tienePermiso,
  getModoTrabajo,
  getDescripcionModo,
  getMensajeErrorPermiso,
  type AccionPresupuestal,
  type ModoTrabajo,
} from '@/lib/permissions/vigenciaPermissions'

// ============================================================================
// TYPES
// ============================================================================

interface UseVigenciaPermissionReturn {
  /**
   * Verifica si tiene permiso para realizar una acción
   * @param accion - Acción a verificar
   * @returns true si tiene permiso, false si no
   */
  can: (accion: AccionPresupuestal) => boolean

  /**
   * Modo de trabajo actual (operacion, planificacion, consulta)
   */
  modo: ModoTrabajo

  /**
   * Descripción del modo de trabajo
   */
  descripcionModo: string

  /**
   * Indica si está en modo operación (vigencia ABIERTA)
   */
  puedeOperar: boolean

  /**
   * Indica si está en modo planificación (vigencia FUTURA)
   */
  puedePlanificar: boolean

  /**
   * Indica si está en modo consulta (vigencia CERRADA)
   */
  soloConsulta: boolean

  /**
   * Obtiene mensaje de error para una acción no permitida
   * @param accion - Acción a verificar
   * @returns Mensaje de error descriptivo
   */
  getMensajeError: (accion: AccionPresupuestal) => string
}

// ============================================================================
// HOOK
// ============================================================================

/**
 * Hook para verificar permisos según estado de vigencia
 *
 * @returns Objeto con funciones y estados de permisos
 *
 * @example
 * const { can, modo, puedeOperar } = useVigenciaPermission()
 *
 * if (can('crear_cdp')) {
 *   // Mostrar botón de crear CDP
 * }
 *
 * if (puedeOperar) {
 *   // Mostrar opciones de operación
 * }
 */
export function useVigenciaPermission(): UseVigenciaPermissionReturn {
  const { vigenciaActual } = useVigencia()

  // Modo de trabajo según estado
  const modo = useMemo(() => {
    if (!vigenciaActual) return 'consulta' as const
    return getModoTrabajo(vigenciaActual.estado)
  }, [vigenciaActual])

  // Descripción del modo
  const descripcionModo = useMemo(() => {
    return getDescripcionModo(modo)
  }, [modo])

  // Flags de modo
  const puedeOperar = modo === 'operacion'
  const puedePlanificar = modo === 'planificacion'
  const soloConsulta = modo === 'consulta'

  /**
   * Función para verificar permisos
   */
  const can = (accion: AccionPresupuestal): boolean => {
    if (!vigenciaActual) return false
    return tienePermiso(vigenciaActual.estado, accion)
  }

  /**
   * Función para obtener mensaje de error
   */
  const getMensajeError = (accion: AccionPresupuestal): string => {
    if (!vigenciaActual) return 'No hay vigencia seleccionada'
    return getMensajeErrorPermiso(vigenciaActual.estado, accion)
  }

  return {
    can,
    modo,
    descripcionModo,
    puedeOperar,
    puedePlanificar,
    soloConsulta,
    getMensajeError,
  }
}
