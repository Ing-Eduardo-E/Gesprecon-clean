/**
 * Hook simplificado para verificación rápida del estado de aprobación presupuestal
 * Proporciona una interfaz ligera sin cargar todos los datos de aprobaciones
 */

import { useState, useCallback } from 'react'
import { AprobacionesPresupuestalesService } from '../services/aprobacionesService'
import type {
  EstadoAprobacionResponse,
  ValidacionOperacion
} from '../../shared/types/aprobaciones.types'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import { logger } from '@/utils/logger'

// Constantes locales para tipos de presupuesto
const TIPOS_PRESUPUESTO = {
  INGRESO: TipoPresupuesto.INGRESO,
  GASTO: TipoPresupuesto.GASTO
} as const

export interface UseEstadoAprobacionReturn {
  /**
   * Consultar estado de aprobación para una vigencia
   * @param vigencia - Año de la vigencia fiscal (opcional, usa vigencia actual del sistema si no se proporciona)
   */
  consultarEstado: (vigencia?: number) => Promise<EstadoAprobacionResponse | null>

  /**
   * Verificar si un tipo de presupuesto específico está aprobado
   * @param tipo - Tipo de presupuesto (INGRESO o GASTO)
   * @param vigencia - Año de la vigencia fiscal
   */
  estaAprobado: (tipo: typeof TipoPresupuesto[keyof typeof TipoPresupuesto], vigencia: number) => Promise<boolean>

  /**
   * Validar si una operación presupuestal está permitida
   * @param tipo - Tipo de presupuesto
   * @param vigencia - Año de la vigencia fiscal
   * @param operacion - Tipo de operación (por defecto 'modificar_rubro')
   */
  puedeModificar: (
    tipo: typeof TipoPresupuesto[keyof typeof TipoPresupuesto],
    vigencia: number,
    operacion?: string
  ) => Promise<{
    permitida: boolean
    motivo?: string
  }>

  /**
   * Obtener información completa del estado para un tipo específico
   * @param tipo - Tipo de presupuesto
   * @param vigencia - Año de la vigencia fiscal
   */
  obtenerInfo: (
    tipo: typeof TipoPresupuesto[keyof typeof TipoPresupuesto],
    vigencia: number
  ) => Promise<{
    aprobado: boolean
    fecha?: string
    aprobadoPor?: string
    mensaje: string
  }>

  /** Indica si hay una consulta en progreso */
  cargando: boolean

  /** Último error ocurrido */
  error: Error | null
}

/**
 * Hook para verificaciones rápidas de estado de aprobación
 *
 * @example Verificar si el presupuesto de gastos está aprobado
 * ```typescript
 * function MiComponente() {
 *   const { estaAprobado, cargando } = useEstadoAprobacion()
 *   const vigenciaActual = useVigenciaContext()
 *
 *   const verificar = async () => {
 *     const aprobado = await estaAprobado(TIPOS_PRESUPUESTO.GASTO, vigenciaActual.anio)
 *     if (aprobado) {
 *       toast.warning('Presupuesto bloqueado contra modificaciones')
 *     }
 *   }
 *
 *   return <Button onClick={verificar} disabled={cargando}>Verificar</Button>
 * }
 * ```
 *
 * @example Validar operación antes de editar rubro
 * ```typescript
 * const { puedeModificar } = useEstadoAprobacion()
 *
 * const handleEditarRubro = async (tipoPresupuesto, vigencia) => {
 *   const { permitida, motivo } = await puedeModificar(tipoPresupuesto, vigencia)
 *
 *   if (!permitida) {
 *     toast.error(motivo || 'Operación no permitida')
 *     return
 *   }
 *
 *   // Continuar con la edición...
 * }
 * ```
 */
export function useEstadoAprobacion(): UseEstadoAprobacionReturn {
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<Error | null>(null)

  /**
   * Consultar estado de aprobación
   */
  const consultarEstado = useCallback(async (vigencia?: number): Promise<EstadoAprobacionResponse | null> => {
    try {
      setCargando(true)
      setError(null)

      const response = await AprobacionesPresupuestalesService.consultarEstado(vigencia)
      return response
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Error consultando estado de aprobación')
      setError(error)
      logger.error('Error consultando estado de aprobación:', error)
      return null
    } finally {
      setCargando(false)
    }
  }, [])

  /**
   * Verificar si está aprobado
   */
  const estaAprobado = useCallback(async (tipo: typeof TipoPresupuesto[keyof typeof TipoPresupuesto], vigencia: number): Promise<boolean> => {
    try {
      setCargando(true)
      setError(null)

      const estado = await AprobacionesPresupuestalesService.consultarEstado(vigencia)

      if (!estado) return false

      const aprobado = tipo === TIPOS_PRESUPUESTO.INGRESO
        ? estado.INGRESO?.aprobado || false
        : estado.GASTO?.aprobado || false

      return aprobado
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Error verificando estado de aprobación')
      setError(error)
      logger.error('Error verificando estado de aprobación:', error)
      return false
    } finally {
      setCargando(false)
    }
  }, [])

  /**
   * Validar si puede modificar
   */
  const puedeModificar = useCallback(
    async (
      tipo: typeof TipoPresupuesto[keyof typeof TipoPresupuesto],
      vigencia: number,
      operacion: string = 'modificar_rubro'
    ): Promise<{ permitida: boolean; motivo?: string }> => {
      try {
        setCargando(true)
        setError(null)

        const validacion: ValidacionOperacion = await AprobacionesPresupuestalesService.validarOperacion(
          tipo,
          vigencia,
          operacion
        )

        return {
          permitida: validacion.permitida,
          motivo: validacion.motivo
        }
      } catch (err) {
        const error = err instanceof Error ? err : new Error('Error validando operación')
        setError(error)
        logger.error('Error validando operación:', error)
        return {
          permitida: false,
          motivo: 'Error al validar la operación. Contacte al administrador.'
        }
      } finally {
        setCargando(false)
      }
    },
    []
  )

  /**
   * Obtener información completa
   */
  const obtenerInfo = useCallback(
    async (
      tipo: typeof TipoPresupuesto[keyof typeof TipoPresupuesto],
      vigencia: number
    ): Promise<{
      aprobado: boolean
      fecha?: string
      aprobadoPor?: string
      mensaje: string
    }> => {
      try {
        setCargando(true)
        setError(null)

        const estado = await AprobacionesPresupuestalesService.consultarEstado(vigencia)

        if (!estado) {
          return {
            aprobado: false,
            mensaje: 'Estado de aprobación no disponible'
          }
        }

        const info = tipo === TIPOS_PRESUPUESTO.INGRESO ? estado.INGRESO : estado.GASTO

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
      } catch (err) {
        const error = err instanceof Error ? err : new Error('Error obteniendo información')
        setError(error)
        logger.error('Error obteniendo información de aprobación:', error)
        return {
          aprobado: false,
          mensaje: 'Error al obtener información de aprobación'
        }
      } finally {
        setCargando(false)
      }
    },
    []
  )

  return {
    consultarEstado,
    estaAprobado,
    puedeModificar,
    obtenerInfo,
    cargando,
    error
  }
}
