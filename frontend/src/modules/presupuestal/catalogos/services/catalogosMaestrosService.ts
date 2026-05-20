/**
 * Servicio para API de Catálogos Maestros Presupuestales (SuperAdmin)
 * Integración con endpoints REST del backend Django
 */

import api from '@/services/api'
import type { TipoCatalogo } from '../types/catalogos.types'
import { logger } from '@/utils/logger'

// Interfaces específicas para SuperAdmin
export interface CatalogoMaestro {
  id: number
  codigo_completo: string
  nombre_cuenta: string
  nivel: number
  tipo: 'A' | 'C'  // A=Auxiliar, C=Cuenta Final
  created_at: string
  updated_at: string
}

export interface CrearRubroRequest {
  tipo_catalogo: TipoCatalogo
  codigo_completo: string
  nombre_cuenta: string
  nivel: number
  tipo: 'A' | 'C'
}

export interface ActualizarRubroRequest {
  nombre_cuenta?: string
  tipo?: 'A' | 'C'
}

export interface ImportarCatalogosRequest {
  tipo_catalogo: TipoCatalogo
  modo: 'AGREGAR' | 'AGREGAR_NUEVOS'
  archivo_csv: File
  validar_solo: boolean
}

export interface ResultadoImportacion {
  tipo_catalogo: string
  modo: string
  total_filas: number
  exitosos: number
  omitidos: number
  errores: number
  validacion_solo: boolean
  detalles_errores?: Array<{
    fila: number
    codigo: string
    error: string
  }>
  mensaje: string
}

export interface EstadisticasCatalogo {
  tipo_catalogo: string
  total_rubros: number
  por_nivel: Record<string, number>
  cuentas_finales: number
  cuentas_auxiliares: number
}

export interface ListarCatalogosParams {
  tipo_catalogo: TipoCatalogo
  nivel?: number
  tipo?: 'A' | 'C'
  search?: string
  page?: number
  page_size?: number
}

export interface PaginatedResponse<T> {
  count: number
  num_pages: number
  current_page: number
  results: T[]
}

// Tipo para errores de API
interface ApiError {
  response?: {
    data?: {
      error?: string
      detail?: string
    }
  }
  message?: string
}

class CatalogosMaestrosService {
  private readonly BASE_URL = '/presupuestal/superadmin'

  // ==================== CRUD CATÁLOGOS ====================

  /**
   * Listar catálogos maestros con filtros
   */
  async listar(params: ListarCatalogosParams): Promise<PaginatedResponse<CatalogoMaestro>> {
    try {
      logger.debug('📊 Obteniendo catálogos maestros:', params)
      
      // Mapear tipo_catalogo a los nombres correctos del backend
      const tipo_catalogo_backend = this.mapTipoCatalogo(params.tipo_catalogo)
      
      const response = await api.get<PaginatedResponse<CatalogoMaestro>>(
        `${this.BASE_URL}/catalogos-maestros/`,
        { 
          params: {
            ...params,
            tipo_catalogo: tipo_catalogo_backend
          } 
        }
      )
      logger.debug('✅ Catálogos maestros obtenidos:', response.data.count, 'registros')
      return response.data
    } catch (error: unknown) {
      logger.error('❌ Error obteniendo catálogos maestros:', error)
      const apiError = error as ApiError
      throw new Error(
        apiError.response?.data?.error ||
        apiError.response?.data?.detail ||
        'Error al cargar catálogos maestros'
      )
    }
  }

  /**
   * Mapear tipo de catálogo del frontend a backend
   */
  private mapTipoCatalogo(tipo: TipoCatalogo): string {
    const mapeo: Record<TipoCatalogo, string> = {
      'CCPET_INGRESOS': 'CCPET_INGRESOS_TERRITORIALES',
      'CCPET_GASTOS': 'CCPET_GASTOS_TERRITORIALES',
      'EICE_INGRESOS': 'CCPET_INGRESOS_EICE',
      'EICE_GASTOS': 'CCPET_GASTOS_EICE'
    }
    return mapeo[tipo] || tipo
  }

  /**
   * Crear nuevo rubro en catálogo maestro
   */
  async crear(data: CrearRubroRequest): Promise<CatalogoMaestro> {
    try {
      logger.debug('➕ Creando rubro maestro:', data.codigo_completo)
      
      // Mapear tipo_catalogo a formato backend
      const tipo_catalogo_backend = this.mapTipoCatalogo(data.tipo_catalogo)
      
      const response = await api.post<CatalogoMaestro>(
        `${this.BASE_URL}/catalogos-maestros/`,
        {
          ...data,
          tipo_catalogo: tipo_catalogo_backend
        }
      )
      logger.debug('✅ Rubro maestro creado exitosamente:', response.data.id)
      return response.data
    } catch (error: unknown) {
      logger.error('❌ Error creando rubro maestro:', error)
      const apiError = error as ApiError
      throw new Error(
        apiError.response?.data?.error ||
        apiError.response?.data?.detail ||
        'Error al crear rubro maestro'
      )
    }
  }

  /**
   * Actualizar rubro existente
   */
  async actualizar(
    id: number,
    tipo_catalogo: TipoCatalogo,
    data: ActualizarRubroRequest
  ): Promise<CatalogoMaestro> {
    try {
      logger.debug('✏️ Actualizando rubro maestro:', id)
      
      const tipo_catalogo_backend = this.mapTipoCatalogo(tipo_catalogo)
      
      const response = await api.put<CatalogoMaestro>(
        `${this.BASE_URL}/catalogos-maestros/${id}/`,
        data,
        { params: { tipo_catalogo: tipo_catalogo_backend } }
      )
      logger.debug('✅ Rubro maestro actualizado exitosamente')
      return response.data
    } catch (error: unknown) {
      logger.error('❌ Error actualizando rubro maestro:', error)
      const apiError = error as ApiError
      throw new Error(
        apiError.response?.data?.error ||
        apiError.response?.data?.detail ||
        'Error al actualizar rubro maestro'
      )
    }
  }

  /**
   * Eliminar rubro (soft delete)
   */
  async eliminar(id: number, tipo_catalogo: TipoCatalogo): Promise<void> {
    try {
      logger.debug('🗑️ Eliminando rubro maestro:', id)
      
      const tipo_catalogo_backend = this.mapTipoCatalogo(tipo_catalogo)
      
      await api.delete(
        `${this.BASE_URL}/catalogos-maestros/${id}/`,
        { params: { tipo_catalogo: tipo_catalogo_backend } }
      )
      logger.debug('✅ Rubro maestro eliminado exitosamente')
    } catch (error: unknown) {
      logger.error('❌ Error eliminando rubro maestro:', error)
      const apiError = error as ApiError
      throw new Error(
        apiError.response?.data?.error ||
        apiError.response?.data?.detail ||
        'Error al eliminar rubro maestro'
      )
    }
  }

  // ==================== IMPORTACIÓN ====================

  /**
   * Importar catálogo completo desde CSV
   * TODO: Implementar endpoint en backend
   */
  async importarCSV(request: ImportarCatalogosRequest): Promise<ResultadoImportacion> {
    throw new Error('Funcionalidad no implementada aún. Próximamente disponible.')
    /* try {
      logger.debug('📤 Importando catálogo desde CSV:', request.tipo_catalogo, 'modo:', request.modo)

      // Crear FormData para upload
      const formData = new FormData()
      formData.append('tipo_catalogo', request.tipo_catalogo)
      formData.append('modo', request.modo)
      formData.append('archivo_csv', request.archivo_csv)
      formData.append('validar_solo', request.validar_solo.toString())

      const response = await api.post<ResultadoImportacion>(
        `${this.BASE_URL}/catalogos-presupuestales/importar/`,
        formData,
        {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        }
      )

      logger.debug('✅ Importación completada:', response.data.mensaje)
      return response.data
    } catch (error: unknown) {
      logger.error('❌ Error en importación CSV:', error)
      const apiError = error as ApiError
      throw new Error(
        apiError.response?.data?.error ||
        apiError.response?.data?.detail ||
        'Error al importar catálogo'
      )
    } */
  }

  // ==================== ESTADÍSTICAS ====================

  /**
   * Obtener estadísticas de un catálogo maestro
   */
  async obtenerEstadisticas(tipo_catalogo: TipoCatalogo): Promise<EstadisticasCatalogo> {
    try {
      logger.debug('📈 Obteniendo estadísticas de catálogo:', tipo_catalogo)
      
      const tipo_catalogo_backend = this.mapTipoCatalogo(tipo_catalogo)
      
      const response = await api.get<EstadisticasCatalogo>(
        `${this.BASE_URL}/catalogos-maestros/estadisticas/`,
        { params: { tipo_catalogo: tipo_catalogo_backend } }
      )
      logger.debug('✅ Estadísticas obtenidas:', response.data)
      return response.data
    } catch (error: unknown) {
      logger.error('❌ Error obteniendo estadísticas:', error)
      const apiError = error as ApiError
      throw new Error(
        apiError.response?.data?.error ||
        apiError.response?.data?.detail ||
        'Error al cargar estadísticas'
      )
    }
  }

  // ==================== PLANTILLA ====================

  /**
   * Descargar plantilla CSV vacía
   * TODO: Implementar endpoint en backend
   */
  async descargarPlantillaCSV(tipo_catalogo: TipoCatalogo): Promise<void> {
    throw new Error('Funcionalidad no implementada aún. Próximamente disponible.')
    /* try {
      logger.debug('📥 Descargando plantilla CSV para:', tipo_catalogo)
      const response = await api.get(
        `${this.BASE_URL}/catalogos-presupuestales/plantilla-csv/`,
        {
          params: { tipo_catalogo },
          responseType: 'blob',
        }
      )

      // Crear blob y descargar
      const blob = new Blob([response.data], { type: 'text/csv' })
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `plantilla_${tipo_catalogo}.csv`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)

      logger.debug('✅ Plantilla CSV descargada')
    } catch (error: unknown) {
      logger.error('❌ Error descargando plantilla:', error)
      const apiError = error as ApiError
      throw new Error(
        apiError.response?.data?.error ||
        apiError.message ||
        'Error al descargar plantilla'
      )
    } */
  }

  // ==================== EXPORTACIÓN ====================

  /**
   * Exportar catálogo completo a Excel
   * TODO: Implementar endpoint en backend
   */
  async exportarExcel(tipo_catalogo: TipoCatalogo): Promise<void> {
    throw new Error('Funcionalidad no implementada aún. Próximamente disponible.')
    /* try {
      logger.debug('📥 Exportando catálogo a Excel:', tipo_catalogo)
      const response = await api.get(
        `${this.BASE_URL}/catalogos-presupuestales/exportar/`,
        {
          params: { tipo_catalogo },
          responseType: 'blob',
        }
      )

      // Crear blob y descargar
      const blob = new Blob([response.data], { 
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' 
      })
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      
      // Obtener nombre del archivo del header Content-Disposition si está disponible
      const contentDisposition = response.headers['content-disposition']
      let filename = `catalogo_presupuestal_${tipo_catalogo.toLowerCase()}.xlsx`
      if (contentDisposition) {
        const filenameMatch = contentDisposition.match(/filename="?([^"]+)"?/)
        if (filenameMatch && filenameMatch[1]) {
          filename = filenameMatch[1]
        }
      }
      
      link.download = filename
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)

      logger.debug('✅ Catálogo exportado a Excel exitosamente')
    } catch (error: unknown) {
      logger.error('❌ Error exportando catálogo:', error)
      const apiError = error as ApiError
      throw new Error(
        apiError.response?.data?.error ||
        apiError.message ||
        'Error al exportar catálogo'
      )
    } */
  }
}

// Exportar instancia singleton
export const catalogosMaestrosService = new CatalogosMaestrosService()
export default catalogosMaestrosService
