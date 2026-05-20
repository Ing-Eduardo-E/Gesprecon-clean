/**
 * Servicio para Plan de Cuentas
 */

import api from '@/services/api'
import { getTodayISO } from '@/utils/dateUtils'
import type {
  ApiResponse,
  PaginatedResponse
} from '../types/contabilidad.types'
import type {
import { logger } from '@/utils/logger'
  PlanCuentas,
  PlanCuentasConPropiedades,
  FiltrosPlanCuentas,
  FormularioPlanCuentas,
  OpcionesImportacionPlanCuentas,
  ResultadoValidacionImportacion,
  MetricasPlanCuentas,
  NodoArbolCuentas
} from '../types/plan-cuentas.types'

const BASE_URL = '/contabilidad/plan-cuentas'

/**
 * Servicio para gestión del plan de cuentas
 */
class PlanCuentasService {

  /**
   * Obtiene lista de cuentas con filtros
   */
  static async obtenerCuentas(
    filtros?: FiltrosPlanCuentas
  ): Promise<ApiResponse<PaginatedResponse<PlanCuentas>>> {
    try {
      const params = new URLSearchParams()

      if (filtros) {
        Object.entries(filtros).forEach(([key, value]) => {
          if (value !== undefined && value !== null && value !== '') {
            params.append(key, String(value))
          }
        })
      }

      const queryString = params.toString()
      const url = queryString ? `${BASE_URL}/?${queryString}` : `${BASE_URL}/`

      const response = await api.get<ApiResponse<PaginatedResponse<PlanCuentas>>>(url)
      return response.data
    } catch (error) {
      logger.error('Error al obtener plan de cuentas:', error)
      throw error
    }
  }

  /**
   * Obtiene una cuenta específica
   */
  static async obtenerCuenta(
    cuentaId: string
  ): Promise<ApiResponse<PlanCuentasConPropiedades>> {
    try {
      const response = await api.get<ApiResponse<PlanCuentasConPropiedades>>(
        `${BASE_URL}/${cuentaId}/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener cuenta:', error)
      throw error
    }
  }

  /**
   * Crea una nueva cuenta
   */
  static async crearCuenta(
    datos: FormularioPlanCuentas
  ): Promise<ApiResponse<PlanCuentas>> {
    try {
      const response = await api.post<ApiResponse<PlanCuentas>>(
        `${BASE_URL}/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al crear cuenta:', error)
      throw error
    }
  }

  /**
   * Actualiza una cuenta existente
   */
  static async actualizarCuenta(
    cuentaId: string,
    datos: Partial<FormularioPlanCuentas>
  ): Promise<ApiResponse<PlanCuentas>> {
    try {
      const response = await api.put<ApiResponse<PlanCuentas>>(
        `${BASE_URL}/${cuentaId}/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al actualizar cuenta:', error)
      throw error
    }
  }

  /**
   * Elimina una cuenta
   */
  static async eliminarCuenta(
    cuentaId: string
  ): Promise<ApiResponse<void>> {
    try {
      const response = await api.delete<ApiResponse<void>>(
        `${BASE_URL}/${cuentaId}/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al eliminar cuenta:', error)
      throw error
    }
  }

  /**
   * Obtiene métricas del plan de cuentas
   */
  static async obtenerMetricas(): Promise<ApiResponse<MetricasPlanCuentas>> {
    try {
      const response = await api.get<ApiResponse<MetricasPlanCuentas>>(
        `${BASE_URL}/metricas/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener métricas del plan de cuentas:', error)
      throw error
    }
  }

  /**
   * Importa cuentas desde archivo
   */
  static async importarCuentas(
    opciones: OpcionesImportacionPlanCuentas
  ): Promise<ApiResponse<ResultadoValidacionImportacion>> {
    try {
      const formData = new FormData()
      formData.append('archivo', opciones.archivo)
      formData.append('sobreescribir_existentes', String(opciones.sobreescribir_existentes))
      formData.append('validar_estructura', String(opciones.validar_estructura))
      formData.append('crear_cuentas_padre', String(opciones.crear_cuentas_padre))

      const response = await api.post<ApiResponse<ResultadoValidacionImportacion>>(
        `${BASE_URL}/importar/`,
        formData,
        {
          headers: {
            'Content-Type': 'multipart/form-data'
          }
        }
      )
      return response.data
    } catch (error) {
      logger.error('Error al importar cuentas:', error)
      throw error
    }
  }

  /**
   * Exporta el plan de cuentas
   */
  static async exportarCuentas(
    filtros?: FiltrosPlanCuentas
  ): Promise<Blob> {
    try {
      const response = await api.post(
        `${BASE_URL}/exportar/`,
        { filtros },
        {
          responseType: 'blob'
        }
      )

      // Crear URL y descargar archivo
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute(
        'download',
        `plan_cuentas_${getTodayISO()}.xlsx`
      )
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      return response.data
    } catch (error) {
      logger.error('Error al exportar plan de cuentas:', error)
      throw error
    }
  }

  /**
   * Obtiene el árbol jerárquico de cuentas
   */
  static async obtenerArbolCuentas(
    nivelMaximo?: number
  ): Promise<ApiResponse<NodoArbolCuentas[]>> {
    try {
      const params = nivelMaximo ? `?nivel_maximo=${nivelMaximo}` : ''
      const response = await api.get<ApiResponse<NodoArbolCuentas[]>>(
        `${BASE_URL}/arbol/${params}`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener árbol de cuentas:', error)
      throw error
    }
  }

  /**
   * Valida la estructura de una cuenta
   */
  static async validarCuenta(
    datos: FormularioPlanCuentas
  ): Promise<ApiResponse<{
    valido: boolean
    errores: string[]
    advertencias: string[]
  }>> {
    try {
      const response = await api.post<ApiResponse<{
        valido: boolean
        errores: string[]
        advertencias: string[]
      }>>(
        `${BASE_URL}/validar/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al validar cuenta:', error)
      throw error
    }
  }
}

export default PlanCuentasService