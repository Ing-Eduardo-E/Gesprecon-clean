/**
 * Service - Vigencias (Adaptador Presupuestal)
 * Sistema GESPRECON - Frontend
 *
 * ADAPTADOR para el módulo presupuestal que usa el servicio central de vigencias.
 * Este archivo mantiene la API esperada por el módulo presupuestal mientras
 * usa el servicio central de vigencias como backend.
 */

import { vigenciaService as centralVigenciaService } from '@/modules/vigencias/services/vigenciaService'
import type { Vigencia as CentralVigencia } from '@/modules/vigencias/types/vigencia.types'
import { authService } from '@/modules/autenticacion/services/authService'
import { logger } from '@/utils/logger'

// ============================================================================
// TIPOS (Mantenidos para compatibilidad con el módulo presupuestal)
// ============================================================================

export interface Vigencia {
  vigencia: number
  empresa_id: number
  empresa_nombre?: string
  estado: 'abierta' | 'cerrada'
  fecha_inicio: string
  fecha_cierre?: string
  rubros_count?: number
  presupuesto_inicial?: number
  presupuesto_ejecutado?: number
}

export interface VigenciasDisponibles {
  vigencias: number[]
  vigencia_actual: number
  empresa: string
}

export interface EstadisticasVigencia {
  vigencia: number
  empresa: string
  rubros: {
    total: number
    gastos: number
    ingresos: number
  }
  presupuesto: {
    inicial: number
    modificado: number
    ejecutado: number
    disponible: number
    porcentaje_ejecucion: number
  }
  documentos?: {
    cdps: number
    rps: number
    ops: number
    pps: number
  }
  estado: 'abierta' | 'cerrada'
}

export interface CopiarEstructuraData {
  vigencia_origen: number
  vigencia_destino: number
  copiar_valores: boolean
}

export interface CopiarEstructuraResponse {
  rubros_copiados: number
  mensaje: string
}

// ============================================================================
// UTILIDADES DE MAPEO
// ============================================================================

/**
 * Convierte Vigencia central a Vigencia presupuestal
 */
function mapCentralToPresupuestal(vigencia: CentralVigencia): Vigencia {
  return {
    vigencia: vigencia.anio,
    empresa_id: vigencia.empresa_id,
    empresa_nombre: vigencia.empresa_nombre,
    estado: vigencia.estado.toLowerCase() as 'abierta' | 'cerrada',
    fecha_inicio: vigencia.fecha_apertura || '',
    fecha_cierre: vigencia.fecha_cierre || undefined,
  }
}

// ============================================================================
// SERVICIO ADAPTADOR
// ============================================================================

class VigenciaService {
  /**
   * Obtener vigencias disponibles para la empresa del usuario
   */
  async getVigenciasDisponibles(): Promise<VigenciasDisponibles> {
    try {
      // Obtener empresa del usuario autenticado
      const user = authService.getCurrentUser()
      if (!user || !user.empresa?.id) {
        throw new Error('Usuario no autenticado o sin empresa asignada')
      }

      // Usar el servicio central
      const vigencias = await centralVigenciaService.listarPorEmpresa(user.empresa.id, {
        incluir_cerradas: true,
        incluir_futuras: true
      })

      // Mapear al formato esperado
      const vigenciaAbierta = vigencias.find(v => v.estado === 'ABIERTA')
      const vigenciaActual = vigenciaAbierta?.anio || vigencias[0]?.anio || 0

      return {
        vigencias: vigencias.map(v => v.anio),
        vigencia_actual: vigenciaActual,
        empresa: user.empresa.nombre || ''
      }
    } catch (error) {
      logger.error('Error al obtener vigencias disponibles:', error)
      // Fallback: retornar sin vigencia activa (no usar año calendario)
      return {
        vigencias: [],
        vigencia_actual: 0,
        empresa: ''
      }
    }
  }

  /**
   * Obtener estadísticas de una vigencia específica
   *
   * NOTA: Este método no está implementado en el servicio central.
   * El módulo presupuestal debe implementar esta funcionalidad
   * usando sus propios endpoints o servicios.
   */
  async getEstadisticasVigencia(_vigencia: number): Promise<EstadisticasVigencia> {
    // Las estadísticas de vigencias presupuestales deben venir
    // de endpoints específicos del módulo presupuestal
    throw new Error('Endpoint no implementado. Use los servicios específicos del módulo presupuestal.')
  }

  /**
   * Crear una nueva vigencia
   *
   * NOTA: Usa el servicio central para crear vigencias futuras
   */
  async crearVigencia(data: {
    vigencia: number
    copiar_estructura?: boolean
    vigencia_origen?: number
  }): Promise<Vigencia> {
    const user = authService.getCurrentUser()
    if (!user || !user.empresa?.id) {
      throw new Error('Usuario no autenticado o sin empresa asignada')
    }

    // Usar el servicio central para crear vigencia futura
    const creada = await centralVigenciaService.crearVigenciaFutura({
      empresa_id: user.empresa.id,
      anio: data.vigencia,
      tipo_periodo: 'TRIMESTRAL' // Por defecto
    })

    // Nota: Si copiar_estructura es true, esto debe manejarse
    // con un servicio específico del módulo presupuestal

    return mapCentralToPresupuestal(creada)
  }

  /**
   * Cerrar una vigencia
   *
   * NOTA: Usa el servicio central para cerrar vigencias
   */
  async cerrarVigencia(vigencia: number): Promise<{ mensaje: string }> {
    // Para cerrar, necesitamos el ID de la vigencia, no solo el año
    const user = authService.getCurrentUser()
    if (!user || !user.empresa?.id) {
      throw new Error('Usuario no autenticado o sin empresa asignada')
    }

    const vigencias = await centralVigenciaService.listarPorEmpresa(user.empresa.id)
    const vigenciaACerrar = vigencias.find(v => v.anio === vigencia)

    if (!vigenciaACerrar) {
      throw new Error(`No se encontró vigencia con año ${vigencia}`)
    }

    await centralVigenciaService.cerrarVigencia(vigenciaACerrar.id, {
      notas_cierre: ''
    })

    return { mensaje: `Vigencia ${vigencia} cerrada exitosamente` }
  }

  /**
   * Copiar estructura de una vigencia a otra
   *
   * NOTA: Este método debe implementarse en el servicio de rubros
   * del módulo presupuestal, ya que copia la estructura presupuestal,
   * no la vigencia fiscal.
   */
  async copiarEstructura(_data: CopiarEstructuraData): Promise<CopiarEstructuraResponse> {
    throw new Error('Endpoint no implementado. Use el servicio de rubros del módulo presupuestal.')
  }

  /**
   * Validar si se puede cambiar a una vigencia
   */
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  async validarCambioVigencia(_vigencia: number): Promise<{ puede_cambiar: boolean; mensaje?: string }> {
    // Por ahora, permitir cambio a cualquier vigencia
    return { puede_cambiar: true }
  }

  /**
   * Obtener la vigencia actual del servidor (sin cache)
   */
  async getVigenciaActual(): Promise<number> {
    try {
      const disponibles = await this.getVigenciasDisponibles()
      return disponibles.vigencia_actual
    } catch (error) {
      logger.error('Error al obtener vigencia actual:', error)
      return 0
    }
  }

  /**
   * Cambiar la vigencia activa (solo en memoria)
   */
  async cambiarVigenciaActiva(vigencia: number): Promise<void> {
    const validacion = await this.validarCambioVigencia(vigencia)

    if (!validacion.puede_cambiar) {
      throw new Error(validacion.mensaje || 'No se puede cambiar a esta vigencia')
    }

    // Disparar evento personalizado para que otros componentes se actualicen
    window.dispatchEvent(new CustomEvent('vigencia-changed', { detail: { vigencia } }))
  }
}

export const vigenciaService = new VigenciaService()
