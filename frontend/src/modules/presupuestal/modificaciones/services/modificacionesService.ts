/**
 * Servicio completo de API para Modificaciones Presupuestales
 * Conecta frontend con backend Django REST
 */

import api from '@/services/api'
import type {
  ModificacionPresupuestal,
  CrearSolicitudDTO,
  AprobarSolicitudDTO,
  DetalleModificacion,
  EstadisticasModificaciones
} from '../types/modificaciones.types'

interface PaginatedResponse<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

class ModificacionesService {
  private baseURL = '/presupuestal/modificaciones'

  /**
   * Obtener lista de solicitudes con filtros
   */
  async getSolicitudes(params?: {
    page?: number
    page_size?: number
    vigencia_fiscal?: number
    tipo_modificacion?: string
    estado?: string
    search?: string
  }): Promise<PaginatedResponse<ModificacionPresupuestal>> {
    const response = await api.get(`${this.baseURL}/`, { params })
    return response.data
  }

  /**
   * Obtener una solicitud específica
   */
  async getSolicitud(id: number): Promise<ModificacionPresupuestal> {
    const response = await api.get(`${this.baseURL}/${id}/`)
    return response.data
  }

  /**
   * Crear nueva solicitud de modificación
   */
  async crearSolicitud(data: CrearSolicitudDTO | FormData): Promise<ModificacionPresupuestal> {
    // Si es FormData, configurar headers para multipart/form-data
    const config = data instanceof FormData ? {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    } : {}
    
    const response = await api.post(`${this.baseURL}/`, data, config)
    return response.data
  }

  /**
   * Actualizar solicitud existente
   */
  async actualizarSolicitud(
    id: number,
    data: Partial<CrearSolicitudDTO> | FormData
  ): Promise<ModificacionPresupuestal> {
    // Si es FormData, configurar headers para multipart/form-data
    const config = data instanceof FormData ? {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    } : {}
    
    const response = await api.patch(`${this.baseURL}/${id}/`, data, config)
    return response.data
  }

  /**
   * Eliminar solicitud (solo si está en ELABORACION)
   */
  async eliminarSolicitud(id: number): Promise<void> {
    await api.delete(`${this.baseURL}/${id}/`)
  }

  /**
   * Aprobar o rechazar solicitud
   */
  async aprobarSolicitud(
    id: number,
    data: AprobarSolicitudDTO
  ): Promise<ModificacionPresupuestal> {
    const response = await api.post(`${this.baseURL}/${id}/aprobar/`, data)
    return response.data
  }

  /**
   * Ejecutar modificación (actualizar rubros presupuestales)
   */
  async ejecutarModificacion(id: number): Promise<ModificacionPresupuestal> {
    const response = await api.post(`${this.baseURL}/${id}/ejecutar/`)
    return response.data
  }

  /**
   * Obtener historial de modificaciones
   */
  async getHistorial(params?: {
    vigencia_fiscal?: number
    fecha_inicio?: string
    fecha_fin?: string
  }): Promise<ModificacionPresupuestal[]> {
    const response = await api.get(`${this.baseURL}/historial/`, { params })
    return response.data
  }

  /**
   * Obtener estadísticas del dashboard
   */
  async getEstadisticas(vigencia_fiscal?: number): Promise<EstadisticasModificaciones> {
    const response = await api.get(`${this.baseURL}/estadisticas/`, {
      params: { vigencia_fiscal }
    })
    return response.data
  }

  /**
   * Validar equilibrio antes de enviar
   * Soporta tanto modificaciones simples (string) como compuestas (array)
   */
  validarEquilibrio(
    tipo_modificacion: string | string[],
    detalles: DetalleModificacion[]
  ): { valido: boolean; mensaje: string } {
    // Normalizar a array
    const tipos = Array.isArray(tipo_modificacion) ? tipo_modificacion : [tipo_modificacion]
    
    const totalIngresos = detalles
      .filter(d => d.presupuesto_afectado === 'INGRESO')
      .reduce((sum, d) => sum + Number(d.monto), 0)

    const totalGastos = detalles
      .filter(d => d.presupuesto_afectado === 'GASTO')
      .reduce((sum, d) => sum + Number(d.monto), 0)

    // Si incluye ADICION o REDUCCION, validar equilibrio ingreso-gasto
    if (tipos.includes('ADICION') || tipos.includes('REDUCCION')) {
      if (Math.abs(totalIngresos - totalGastos) > 0.01) {
        return {
          valido: false,
          mensaje: `Para modificaciones que afectan presupuesto total, los montos de ingresos y gastos deben ser iguales. Ingresos: $${totalIngresos.toFixed(2)}, Gastos: $${totalGastos.toFixed(2)}`
        }
      }
    }

    // Si incluye CREDITO o CONTRACREDITO, validar equilibrio interno
    if (tipos.includes('CREDITO') || tipos.includes('CONTRACREDITO')) {
      const balance = detalles
        .filter(d => {
          // Filtrar solo detalles relevantes para traslados
          const tipoOperacion = d.tipo_operacion
          return tipoOperacion === 'CREDITO' || tipoOperacion === 'CONTRACREDITO'
        })
        .reduce((sum, d) => {
          const monto = Number(d.monto)
          return d.tipo_movimiento === 'AUMENTO' ? sum + monto : sum - monto
        }, 0)

      if (Math.abs(balance) > 0.01) {
        return {
          valido: false,
          mensaje: `Para traslados presupuestales, el balance debe ser cero (créditos = contracréditos). Balance actual: $${balance.toFixed(2)}`
        }
      }
    }

    return { valido: true, mensaje: 'Equilibrio correcto para todos los tipos de modificación' }
  }
}

export const modificacionesService = new ModificacionesService()
export default modificacionesService
