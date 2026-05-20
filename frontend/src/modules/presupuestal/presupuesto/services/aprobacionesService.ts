/**
 * Servicio para gestión de aprobaciones presupuestales
 * Maneja el bloqueo/desbloqueo de presupuestos antes de modificaciones
 */

import api from '@/services/api'
import type {
  AprobacionPresupuestal,
  FormularioAprobacion,
  EstadoAprobacionResponse,
  ValidacionOperacion,
  EstadisticasAprobacion,
  TipoPresupuesto
} from '../../shared/types/aprobaciones.types'
import type { PaginatedResponse } from '@/types'

export class AprobacionesPresupuestalesService {
  private static baseURL = 'presupuestal/aprobaciones-presupuestales'

  /**
   * Obtener todas las aprobaciones presupuestales
   */
  static async obtenerAprobaciones(
    page: number = 1,
    pageSize: number = 10,
    filtros?: {
      vigencia_fiscal?: number
      tipo_presupuesto?: TipoPresupuesto
      estado?: string
    }
  ): Promise<PaginatedResponse<AprobacionPresupuestal>> {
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
   * Obtener una aprobación específica
   */
  static async obtenerAprobacion(id: number): Promise<AprobacionPresupuestal> {
    const response = await api.get(`${this.baseURL}/${id}/`)
    return response.data
  }

  /**
   * Crear una nueva aprobación (aprobar presupuesto)
   */
  static async aprobarPresupuesto(data: FormularioAprobacion): Promise<AprobacionPresupuestal> {
    const response = await api.post(`${this.baseURL}/aprobar/`, data)
    return response.data
  }

  /**
   * Desaprobar presupuesto (permitir modificaciones)
   */
  static async desaprobarPresupuesto(
    empresaId: number,
    tipoPresupuesto: TipoPresupuesto,
    vigencia: number,
    observaciones?: string
  ): Promise<{ message: string }> {
    const response = await api.post(`${this.baseURL}/desaprobar/`, {
      empresa_id: empresaId,
      tipo_presupuesto: tipoPresupuesto,
      vigencia: vigencia,
      observaciones
    })
    return response.data
  }

  /**
   * Consultar estado de aprobación
   * Vigencia es opcional - si no se proporciona, usa la vigencia actual del sistema
   */
  static async consultarEstado(
    vigenciaFiscal?: number
  ): Promise<EstadoAprobacionResponse> {
    const params: Record<string, string> = {}
    
    if (vigenciaFiscal) {
      params.vigencia = vigenciaFiscal.toString()
    }
    
    const response = await api.get(`${this.baseURL}/estado/`, { params })
    return response.data
  }

  /**
   * Validar si una operación está permitida
   */
  static async validarOperacion(
    tipoPresupuesto: TipoPresupuesto,
    vigenciaFiscal: number,
    operacion: string = 'modificar_rubro'
  ): Promise<ValidacionOperacion> {
    const response = await api.post(`${this.baseURL}/validar-operacion/`, {
      tipo_presupuesto: tipoPresupuesto,
      vigencia_fiscal: vigenciaFiscal,
      operacion
    })
    return response.data
  }

  /**
   * Obtener estadísticas de aprobaciones
   * Vigencia es opcional - si no se proporciona, usa la vigencia actual del sistema
   */
  static async obtenerEstadisticas(vigenciaFiscal?: number): Promise<EstadisticasAprobacion> {
    const params = vigenciaFiscal ? `?vigencia=${vigenciaFiscal}` : ''
    const response = await api.get(`${this.baseURL}/estadisticas/${params}`)
    return response.data
  }

  /**
   * Obtener historial de aprobaciones por vigencia
   */
  static async obtenerHistorial(vigenciaFiscal?: number): Promise<{
    vigencia: number
    historial: Array<{
      id: number
      tipo_presupuesto: TipoPresupuesto
      estado: string
      fecha: string
      usuario: string
      accion: string
      observaciones?: string
    }>
  }[]> {
    const params = vigenciaFiscal ? `?vigencia=${vigenciaFiscal}` : ''
    const response = await api.get(`${this.baseURL}/historial/${params}`)
    return response.data
  }

  /**
   * Verificar permisos de usuario para aprobar
   */
  static async verificarPermisos(): Promise<{
    puede_aprobar: boolean
    puede_desaprobar: boolean
    limitaciones: string[]
  }> {
    const response = await api.get(`${this.baseURL}/permisos/`)
    return response.data
  }

  /**
   * Consultar balance presupuestal (ingresos vs gastos)
   * Vigencia es opcional - si no se proporciona, usa la vigencia actual del sistema
   */
  static async consultarBalance(vigenciaFiscal?: number): Promise<{
    balanceado: boolean
    total_ingresos: number
    total_gastos: number
    diferencia: number
    ingreso_aprobado: boolean
    gasto_aprobado: boolean
    puede_ejecutar: boolean
    vigencia: number
    mensaje: string
  }> {
    const params = vigenciaFiscal ? `?vigencia=${vigenciaFiscal}` : ''
    const response = await api.get(`${this.baseURL}/balance/${params}`)
    return response.data.data
  }

  /**
   * Validar campos contables de rubros tipo C
   */
  static async validarCamposContables(
    tipoPresupuesto: TipoPresupuesto,
    vigenciaFiscal?: number
  ): Promise<{
    valido: boolean
    total_rubros: number
    rubros_validos: number
    rubros_invalidos: number
    rubros_con_errores: Array<{
      id: number
      codigo: string
      nombre: string
      campos_faltantes: string[]
    }>
  }> {
    const params = new URLSearchParams()
    params.append('tipo_presupuesto', tipoPresupuesto)
    if (vigenciaFiscal) {
      params.append('vigencia', vigenciaFiscal.toString())
    }
    const response = await api.get(`${this.baseURL}/validar-campos-contables/?${params}`)
    return response.data.data
  }
}

export default AprobacionesPresupuestalesService