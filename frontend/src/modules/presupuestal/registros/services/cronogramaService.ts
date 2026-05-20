/**
 * Servicio para gestión del cronograma de pagos
 */

import api from '@/services/api'
import { CronogramaPago } from '../types/rp.types'
import { logger } from '@/utils/logger'

export class CronogramaService {
  private baseURL = 'presupuestal/api/v1/cronograma-pagos'

  /**
   * Actualiza la fecha de pago de una cuota específica del cronograma
   */
  async actualizarFechaCuota(cuotaId: string | number, nuevaFecha: string): Promise<CronogramaPago> {
    try {
      const response = await api.patch(`${this.baseURL}/${cuotaId}/`, {
        fecha_pago: nuevaFecha
      })
      return response.data
    } catch (error: unknown) {
      logger.error('Error actualizando fecha de cuota:', error)
      const msg = error instanceof Error ? error.message : 'Error desconocido'
      throw new Error(`Error actualizando fecha de cuota: ${msg}`)
    }
  }

  /**
   * Actualiza múltiples fechas del cronograma en una sola operación
   */
  async actualizarFechasCronograma(actualizaciones: Array<{
    id: string | number
    fecha_pago: string
  }>): Promise<CronogramaPago[]> {
    try {
      // Realizar las actualizaciones en paralelo para mejor rendimiento
      const promesas = actualizaciones.map(actualizacion =>
        this.actualizarFechaCuota(actualizacion.id, actualizacion.fecha_pago)
      )
      
      return await Promise.all(promesas)
    } catch (error: unknown) {
      logger.error('Error actualizando fechas del cronograma:', error)
      const msg = error instanceof Error ? error.message : 'Error desconocido'
      throw new Error(`Error actualizando fechas del cronograma: ${msg}`)
    }
  }

  /**
   * Obtiene el cronograma completo de un RP específico
   */
  async obtenerCronogramaRP(rpId: string | number): Promise<CronogramaPago[]> {
    try {
      const response = await api.get(`${this.baseURL}/`, {
        params: { rp_id: rpId }
      })
      return response.data.results || response.data
    } catch (error: unknown) {
      logger.error('Error obteniendo cronograma del RP:', error)
      const msg = error instanceof Error ? error.message : 'Error desconocido'
      throw new Error(`Error obteniendo cronograma del RP: ${msg}`)
    }
  }
}

// Exportar instancia singleton del servicio
export const cronogramaService = new CronogramaService()