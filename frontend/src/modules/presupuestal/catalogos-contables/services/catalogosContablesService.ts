/**
 * Servicio API para Catálogos Contables SuperAdmin
 */
import api from '@/services/api'
import { logger } from '@/utils/logger'
import type {
  TipoEntidadContable,
  CatalogoContable,
  EstadisticasContable,
  ResultadoImportacionContable,
  ImportarContablesParams,
  EliminarCatalogoParams,
  AutocompletadoParams,
  OpcionAutocompletado,
} from '../types/catalogoContable.types'

const BASE_URL = '/presupuestal/superadmin/catalogos-contables'

export const catalogosContablesService = {
  /**
   * Listar cuentas contables con paginación y filtros
   */
  async listarCuentas(params: {
    tipo_entidad: TipoEntidadContable
    page?: number
    page_size?: number
    search?: string
    clase?: string
    naturaleza?: string
  }): Promise<{
    results: CatalogoContable[]
    total: number
    page: number
    page_size: number
    total_pages: number
  }> {
    const response = await api.get(`${BASE_URL}/`, {
      params: {
        tipo_entidad: params.tipo_entidad,
        page: params.page || 1,
        page_size: params.page_size || 50,
        search: params.search || '',
        clase: params.clase || '',
        naturaleza: params.naturaleza || '',
      },
    })

    return response.data
  },

  /**
   * Obtener detalle de una cuenta contable
   */
  async obtenerCuenta(id: number): Promise<CatalogoContable> {
    const response = await api.get<CatalogoContable>(`${BASE_URL}/${id}/`)
    return response.data
  },

  /**
   * Crear cuenta contable individual
   */
  async crearCuenta(data: {
    tipo_entidad: TipoEntidadContable
    codigo: string
    denominacion: string
  }): Promise<CatalogoContable> {
    const response = await api.post<CatalogoContable>(`${BASE_URL}/`, data)
    return response.data
  },

  /**
   * Actualizar cuenta contable
   */
  async actualizarCuenta(
    id: number,
    data: {
      codigo?: string
      denominacion?: string
    }
  ): Promise<CatalogoContable> {
    const response = await api.put<CatalogoContable>(`${BASE_URL}/${id}/`, data)
    return response.data
  },

  /**
   * Eliminar cuenta contable individual
   */
  async eliminarCuenta(id: number): Promise<{ mensaje: string }> {
    const response = await api.delete(`${BASE_URL}/${id}/`)
    return response.data
  },

  /**
   * Importar catálogo contable desde CSV
   */
  async importar(params: ImportarContablesParams): Promise<ResultadoImportacionContable> {
    const formData = new FormData()
    formData.append('tipo_entidad', params.tipo_entidad)
    formData.append('modo', params.modo)
    formData.append('archivo_csv', params.archivo_csv)
    formData.append('validar_solo', params.validar_solo ? 'true' : 'false')

    const response = await api.post<ResultadoImportacionContable>(
      `${BASE_URL}/importar/`,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    )

    return response.data
  },

  /**
   * Obtener estadísticas de un catálogo contable
   */
  async obtenerEstadisticas(tipoEntidad: TipoEntidadContable): Promise<EstadisticasContable> {
    const response = await api.get<EstadisticasContable>(
      `${BASE_URL}/estadisticas/`,
      {
        params: { tipo_entidad: tipoEntidad },
      }
    )

    return response.data
  },

  /**
   * Eliminar catálogo contable completo (ADVERTENCIA: NO reversible)
   */
  async eliminarCatalogo(params: EliminarCatalogoParams): Promise<{
    tipo_entidad: string
    cuentas_eliminadas: number
    mensaje: string
  }> {
    const response = await api.delete(
      `${BASE_URL}/eliminar-catalogo/`,
      {
        data: params,
      }
    )

    return response.data
  },

  /**
   * Exportar catálogo contable completo a Excel
   */
  async exportarExcel(tipoEntidad: TipoEntidadContable): Promise<void> {
    try {
      logger.debug('📥 Exportando catálogo contable a Excel:', tipoEntidad)
      const response = await api.get(
        `${BASE_URL}/exportar/`,
        {
          params: { tipo_entidad: tipoEntidad },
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
      let filename = `catalogo_contable_${tipoEntidad.toLowerCase()}.xlsx`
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

      logger.debug('✅ Catálogo contable exportado a Excel exitosamente')
    } catch (error) {
      logger.error('❌ Error exportando catálogo contable:', error)
      throw new Error('Error al exportar catálogo contable')
    }
  },

  /**
   * Obtener autocompletado de cuentas contables para campos contabilidad_1 y contabilidad_2
   */
  async obtenerAutocompletado(params: AutocompletadoParams): Promise<OpcionAutocompletado[]> {
    const response = await api.get<OpcionAutocompletado[]>(
      '/presupuestal/catalogos/catalogos-contables/autocompletado/',
      {
        params: {
          tipo_presupuesto: params.tipo_presupuesto,
          campo: params.campo,
          busqueda: params.busqueda || '',
        },
      }
    )

    return response.data
  },

  /**
   * Obtener prefijos de contraloría para autocompletado
   */
  async obtenerPrefijosContraloria(params: {
    tipo_presupuesto: 'INGRESO' | 'GASTO'
    busqueda?: string
  }): Promise<OpcionAutocompletado[]> {
    const response = await api.get<OpcionAutocompletado[]>(
      '/presupuestal/catalogos/catalogos-contraloria/autocompletado/',
      {
        params: {
          tipo_presupuesto: params.tipo_presupuesto,
          busqueda: params.busqueda || '',
        },
      }
    )

    return response.data
  },
}
