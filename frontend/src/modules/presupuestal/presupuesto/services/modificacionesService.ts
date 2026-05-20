/**
 * Servicio para gestión de modificaciones presupuestales
 * Maneja adiciones, reducciones, créditos, contracréditos, aplazamientos y desaplazamientos
 */

import api from '@/services/api'
import type { ModificacionPresupuestal, FormularioModificacion, TipoModificacion } from '../../modificaciones/types/modificaciones.types'
import type { PaginatedResponse } from '@/types'

export class ModificacionesPresupuestalesService {
  private static baseURL = 'presupuestal/modificaciones'

  /**
   * Obtener modificaciones presupuestales paginadas
   */
  static async obtenerModificaciones(
    page: number = 1,
    pageSize: number = 10,
    filtros?: {
      vigencia_fiscal?: number
      tipo_modificacion?: TipoModificacion
      estado?: string
      fecha_desde?: string
      fecha_hasta?: string
    }
  ): Promise<PaginatedResponse<ModificacionPresupuestal>> {
    const params = new URLSearchParams()
    params.append('page', page.toString())
    params.append('page_size', pageSize.toString())

    if (filtros) {
      Object.entries(filtros).forEach(([key, value]) => {
        if (value) params.append(key, value.toString())
      })
    }

    const response = await api.get(`${this.baseURL}/?${params}`)
    return response.data
  }

  /**
   * Obtener una modificación específica
   */
  static async obtenerModificacion(id: number): Promise<ModificacionPresupuestal> {
    const response = await api.get(`${this.baseURL}/${id}/`)
    return response.data
  }

  /**
   * Crear una nueva modificación presupuestal
   */
  static async crearModificacion(data: FormularioModificacion): Promise<ModificacionPresupuestal> {
    const formData = new FormData()
    
    // Información básica
    formData.append('tipo_modificacion', data.tipo_modificacion)
    formData.append('vigencia_fiscal', data.vigencia_fiscal.toString())
    formData.append('objeto', data.objeto)

    // Acto administrativo (opcional)
    if (data.numero_acto_administrativo) {
      formData.append('numero_acto_administrativo', data.numero_acto_administrativo)
    }
    if (data.fecha_expedicion) {
      formData.append('fecha_expedicion', data.fecha_expedicion)
    }

    // Documento soporte (opcional)
    if (data.documento_acto) {
      formData.append('documento_acto', data.documento_acto)
    }

    // Transformar rubros de ingresos al formato del backend
    const detallesIngresos = data.rubros_ingresos.map(rubro => {
      if (rubro.es_rubro_nuevo && rubro.datos_rubro_nuevo) {
        // Crear rubro nuevo
        return {
          codigo_rubro_nuevo: rubro.datos_rubro_nuevo.codigo_rubro_nuevo,
          nombre_rubro_nuevo: rubro.datos_rubro_nuevo.nombre_rubro_nuevo,
          nivel_rubro_nuevo: rubro.datos_rubro_nuevo.nivel_rubro_nuevo,
          tipo_cuenta_nuevo: rubro.datos_rubro_nuevo.tipo_cuenta_nuevo,
          tipo_movimiento: 'INCREMENTO',
          presupuesto_afectado: 'INGRESOS',
          monto: rubro.valor_modificacion,
          saldo_anterior: 0,
          saldo_posterior: rubro.valor_modificacion,
          justificacion: rubro.justificacion || ''
        }
      } else {
        // Rubro existente
        return {
          rubro: rubro.rubro_id,
          tipo_movimiento: 'INCREMENTO', // O determinar según el tipo de modificación
          presupuesto_afectado: 'INGRESOS',
          monto: rubro.valor_modificacion,
          saldo_anterior: 0, // TODO: Obtener del rubro existente
          saldo_posterior: rubro.valor_modificacion, // TODO: Calcular correctamente
          justificacion: rubro.justificacion || ''
        }
      }
    })
    
    // Transformar rubros de gastos al formato del backend
    const detallesGastos = data.rubros_gastos.map(rubro => {
      if (rubro.es_rubro_nuevo && rubro.datos_rubro_nuevo) {
        // Crear rubro nuevo
        return {
          codigo_rubro_nuevo: rubro.datos_rubro_nuevo.codigo_rubro_nuevo,
          nombre_rubro_nuevo: rubro.datos_rubro_nuevo.nombre_rubro_nuevo,
          nivel_rubro_nuevo: rubro.datos_rubro_nuevo.nivel_rubro_nuevo,
          tipo_cuenta_nuevo: rubro.datos_rubro_nuevo.tipo_cuenta_nuevo,
          tipo_movimiento: 'INCREMENTO',
          presupuesto_afectado: 'GASTOS',
          monto: rubro.valor_modificacion,
          saldo_anterior: 0,
          saldo_posterior: rubro.valor_modificacion,
          justificacion: rubro.justificacion || ''
        }
      } else {
        // Rubro existente
        return {
          rubro: rubro.rubro_id,
          tipo_movimiento: 'INCREMENTO', // O determinar según el tipo de modificación
          presupuesto_afectado: 'GASTOS',
          monto: rubro.valor_modificacion,
          saldo_anterior: 0, // TODO: Obtener del rubro existente
          saldo_posterior: rubro.valor_modificacion, // TODO: Calcular correctamente
          justificacion: rubro.justificacion || ''
        }
      }
    })
    
    // Combinar todos los detalles
    const detalles_data = [...detallesIngresos, ...detallesGastos]
    formData.append('detalles_data', JSON.stringify(detalles_data))

    const response = await api.post(`${this.baseURL}/`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
    return response.data
  }

  /**
   * Actualizar una modificación presupuestal
   */
  static async actualizarModificacion(id: number, data: Partial<FormularioModificacion>): Promise<ModificacionPresupuestal> {
    const formData = new FormData()
    
    Object.entries(data).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        if (key === 'documento_acto' && value instanceof File) {
          formData.append(key, value)
        } else if (typeof value === 'object') {
          formData.append(key, JSON.stringify(value))
        } else {
          formData.append(key, value.toString())
        }
      }
    })

    const response = await api.patch(`${this.baseURL}/${id}/`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
    return response.data
  }

  /**
   * Validar equilibrio presupuestal (para créditos)
   */
  static async validarEquilibrio(data: {
    tipo_modificacion: string
    rubros_ingresos: Array<{rubro_id: number, valor_modificacion: number}>
    rubros_gastos: Array<{rubro_id: number, valor_modificacion: number}>
  }): Promise<{
    equilibrado: boolean
    total_ingresos: number
    total_gastos: number
    diferencia: number
    mensaje: string
  }> {
    const response = await api.post(`${this.baseURL}/validar_equilibrio/`, data)
    return response.data
  }

  /**
   * Aplicar una modificación presupuestal (actualiza el presupuesto)
   */
  static async aplicarModificacion(id: number): Promise<ModificacionPresupuestal> {
    const response = await api.post(`${this.baseURL}/${id}/aplicar/`)
    return response.data
  }

  /**
   * Reversar una modificación presupuestal aplicada
   */
  static async reversarModificacion(id: number): Promise<ModificacionPresupuestal> {
    const response = await api.post(`${this.baseURL}/${id}/reversar/`)
    return response.data
  }

  /**
   * Obtener dashboard de modificaciones
   */
  static async obtenerDashboard(vigencia_fiscal?: number): Promise<{
    estadisticas_tipo: Record<string, { nombre: string; cantidad: number; valor_total: number }>
    estadisticas_estado: Record<string, { nombre: string; cantidad: number }>
    modificaciones_recientes: ModificacionPresupuestal[]
    total_modificaciones: number
    valor_total_vigencia: number
  }> {
    const params = vigencia_fiscal ? `?vigencia=${vigencia_fiscal}` : ''
    const response = await api.get(`${this.baseURL}/dashboard/${params}`)
    return response.data
  }

  /**
   * Obtener historial de una modificación
   */
  static async obtenerHistorial(id: number): Promise<{
    modificacion_id: number
    estado_actual: string
    fecha_creacion: string
    fecha_ultima_actualizacion: string
    creado_por: string
    numero_acto: string
    mensaje: string
  }> {
    const response = await api.get(`${this.baseURL}/${id}/historial/`)
    return response.data
  }

  /**
   * Obtener rubros disponibles para modificación
   */
  static async obtenerRubrosDisponibles(
    tipo_presupuesto: 'INGRESO' | 'GASTO',
    vigencia_fiscal: number
  ): Promise<Array<{
    id: number
    codigo_completo: string
    nombre_cuenta: string
    presupuesto_inicial: number
    presupuesto_actual: number
    disponible: number
  }>> {
    const response = await api.get(`/presupuestal/disponibilidades/rubros-disponibles/`, {
      params: {
        tipo: tipo_presupuesto,
        vigencia_fiscal
      }
    })
    return response.data
  }

  /**
   * Obtener reporte de modificaciones presupuestales
   */
  static async obtenerReporteModificaciones(
    vigencia_fiscal: number,
    formato: 'PDF' | 'EXCEL' = 'PDF'
  ): Promise<Blob> {
    const response = await api.get(`${this.baseURL}/reporte/`, {
      params: {
        vigencia_fiscal,
        formato
      },
      responseType: 'blob'
    })
    return response.data
  }
}

export default ModificacionesPresupuestalesService
