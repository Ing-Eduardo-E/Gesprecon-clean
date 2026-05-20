/**
 * Service: Gestión de Beneficiarios
 * Sistema GESPRECON - Frontend
 *
 * Maneja todas las operaciones CRUD de beneficiarios
 * Incluye proveedores, contratistas, empleados y responsables de documentos
 */

import api from '../../../services/api'
import { getTodayISO } from '../../../utils/dateUtils'
import { logger } from '@/utils/logger'
import type {
  Beneficiario,
  BeneficiarioCreate,
  BeneficiarioUpdate,
  FiltrosBeneficiarios
} from '../types/beneficiarios.types'

// ============================================================================
// RESPONSES
// ============================================================================

export interface ListarBeneficiariosResponse {
  count: number
  next: string | null
  previous: string | null
  results: Beneficiario[]
}

export interface BeneficiarioResponse {
  success: boolean
  data: Beneficiario
  message?: string
}

export interface MessageResponse {
  success: boolean
  message: string
}

// ============================================================================
// BENEFICIARIOS SERVICE
// ============================================================================

export const beneficiariosService = {
  /**
   * Lista todos los beneficiarios con filtros opcionales
   */
  async listar(filtros?: FiltrosBeneficiarios): Promise<Beneficiario[]> {
    try {
      const params = new URLSearchParams()

      if (filtros?.search) params.append('search', filtros.search)
      if (filtros?.tipo_beneficiario) params.append('tipo_beneficiario', filtros.tipo_beneficiario)
      if (filtros?.tipo_persona) params.append('tipo_persona', filtros.tipo_persona)
      if (filtros?.estado) params.append('estado', filtros.estado)
      if (filtros?.solo_responsables) params.append('solo_responsables', String(filtros.solo_responsables))

      const queryString = params.toString()
      const url = `/beneficiarios/beneficiarios/${queryString ? `?${queryString}` : ''}`

      const response = await api.get(url)



      // Manejar respuesta paginada o array directo
      if (response.data && typeof response.data === 'object') {
        // Si es respuesta paginada (tiene results)
        if ('results' in response.data && Array.isArray(response.data.results)) {
          return response.data.results
        }
        // Si es array directo
        if (Array.isArray(response.data)) {
          return response.data
        }
      }

      logger.warn('⚠️ [BeneficiariosService] Formato de respuesta inesperado:', response.data)
      return []
    } catch (error) {
      logger.error('❌ [BeneficiariosService] Error al listar beneficiarios:', error)
      throw error
    }
  },

  /**
   * Lista solo beneficiarios activos
   */
  async listarActivos(): Promise<Beneficiario[]> {
    try {
      const response = await api.get('/beneficiarios/beneficiarios/activos/')

      // Manejar respuesta paginada o array directo
      if (Array.isArray(response.data)) {
        return response.data
      }
      if (response.data?.results && Array.isArray(response.data.results)) {
        return response.data.results
      }
      return []
    } catch (error) {
      logger.error('❌ [BeneficiariosService] Error al listar activos:', error)
      throw error
    }
  },

  /**
   * Lista beneficiarios que pueden ser responsables de documentos
   * (EMPLEADO activos)
   */
  async listarResponsables(): Promise<Beneficiario[]> {
    try {
      const response = await api.get('/beneficiarios/beneficiarios/responsables/')

      // Manejar respuesta paginada o array directo
      if (Array.isArray(response.data)) {
        return response.data
      }
      if (response.data?.results && Array.isArray(response.data.results)) {
        return response.data.results
      }
      return []
    } catch (error) {
      logger.error('❌ [BeneficiariosService] Error al listar responsables:', error)
      throw error
    }
  },

  /**
   * Obtiene detalles de un beneficiario específico
   */
  async obtenerDetalle(id: number): Promise<Beneficiario> {
    const response = await api.get<Beneficiario>(`/beneficiarios/beneficiarios/${id}/`)
    return response.data
  },

  /**
   * Crea un nuevo beneficiario
   */
  async crear(datos: BeneficiarioCreate): Promise<Beneficiario> {
    const response = await api.post<Beneficiario>('/beneficiarios/beneficiarios/', datos)
    return response.data
  },

  /**
   * Actualiza un beneficiario existente
   */
  async actualizar(id: number, datos: BeneficiarioUpdate): Promise<Beneficiario> {
    const response = await api.put<Beneficiario>(`/beneficiarios/beneficiarios/${id}/`, datos)
    return response.data
  },

  /**
   * Actualización parcial de un beneficiario
   */
  async actualizarParcial(id: number, datos: Partial<BeneficiarioUpdate>): Promise<Beneficiario> {
    const response = await api.patch<Beneficiario>(`/beneficiarios/beneficiarios/${id}/`, datos)
    return response.data
  },

  /**
   * Elimina un beneficiario (soft delete)
   */
  async eliminar(id: number): Promise<void> {
    await api.delete(`/beneficiarios/beneficiarios/${id}/`)
  },

  /**
   * Activa un beneficiario inactivo
   */
  async activar(id: number): Promise<Beneficiario> {
    const response = await api.post<Beneficiario>(`/beneficiarios/beneficiarios/${id}/activar/`, {})
    return response.data
  },

  /**
   * Inactiva un beneficiario
   */
  async inactivar(id: number): Promise<Beneficiario> {
    const response = await api.post<Beneficiario>(`/beneficiarios/beneficiarios/${id}/inactivar/`, {})
    return response.data
  },

  /**
   * Descarga plantilla Excel para importación masiva
   */
  async descargarPlantilla(): Promise<Blob> {
    const response = await api.get('/beneficiarios/beneficiarios/descargar_plantilla/', {
      responseType: 'blob'
    })
    return response.data
  },

  /**
   * Importa beneficiarios desde archivo Excel
   */
  async importarExcel(file: File): Promise<ImportacionResult> {
    const formData = new FormData()
    formData.append('file', file)

    const response = await api.post<ImportacionResult>(
      '/beneficiarios/beneficiarios/importar_excel/',
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        }
      }
    )
    return response.data
  },

  /**
   * Exporta beneficiarios a archivo Excel
   */
  async exportarAExcel(filtros?: FiltrosBeneficiarios): Promise<void> {
    const XLSX = await import('xlsx')

    // Obtener todos los beneficiarios con los filtros aplicados
    const beneficiarios = await this.listar(filtros)

    // Mapear los datos para exportación con columnas legibles
    const datosExportar = beneficiarios.map(b => ({
      'ID': b.id,
      'Tipo Beneficiario': b.tipo_beneficiario,
      'Tipo Persona': b.tipo_persona,
      'Tipo Identificación': b.tipo_identificacion,
      'Número Identificación': b.numero_identificacion,
      'Primer Nombre': b.primer_nombre || '',
      'Segundo Nombre': b.segundo_nombre || '',
      'Primer Apellido': b.primer_apellido || '',
      'Segundo Apellido': b.segundo_apellido || '',
      'Razón Social': b.razon_social || '',
      'Nombre Completo': b.nombre_completo || '',
      'Dirección': b.direccion,
      'Ciudad': b.ciudad || '',
      'Departamento': b.departamento || '',
      'Teléfono': b.telefono || '',
      'Email': b.email || '',
      'Cargo': b.cargo || '',
      'Estado': b.estado,
      'Puede ser Responsable': b.puede_ser_responsable ? 'Sí' : 'No',
      'Fecha Creación': new Date(b.created_at).toLocaleString('es-CO'),
      'Creado Por': b.created_by,
      'Fecha Actualización': b.updated_at ? new Date(b.updated_at).toLocaleString('es-CO') : '',
      'Actualizado Por': b.updated_by || ''
    }))

    // Crear hoja de cálculo
    const worksheet = XLSX.utils.json_to_sheet(datosExportar)

    // Ajustar ancho de columnas
    const columnWidths = [
      { wch: 6 },  // ID
      { wch: 20 }, // Tipo Beneficiario
      { wch: 15 }, // Tipo Persona
      { wch: 18 }, // Tipo Identificación
      { wch: 18 }, // Número Identificación
      { wch: 15 }, // Primer Nombre
      { wch: 15 }, // Segundo Nombre
      { wch: 15 }, // Primer Apellido
      { wch: 15 }, // Segundo Apellido
      { wch: 30 }, // Razón Social
      { wch: 30 }, // Nombre Completo
      { wch: 30 }, // Dirección
      { wch: 20 }, // Ciudad
      { wch: 20 }, // Departamento
      { wch: 15 }, // Teléfono
      { wch: 25 }, // Email
      { wch: 20 }, // Cargo
      { wch: 10 }, // Estado
      { wch: 20 }, // Puede ser Responsable
      { wch: 20 }, // Fecha Creación
      { wch: 20 }, // Creado Por
      { wch: 20 }, // Fecha Actualización
      { wch: 20 }  // Actualizado Por
    ]
    worksheet['!cols'] = columnWidths

    // Crear libro de trabajo
    const workbook = XLSX.utils.book_new()
    XLSX.utils.book_append_sheet(workbook, worksheet, 'Beneficiarios')

    // Generar nombre de archivo con fecha y hora
    const fecha = getTodayISO()
    const hora = new Date().toTimeString().split(' ')[0].replace(/:/g, '-')
    const nombreArchivo = `beneficiarios_${fecha}_${hora}.xlsx`

    // Descargar archivo
    XLSX.writeFile(workbook, nombreArchivo)
  }
}

/**
 * Resultado de importación masiva
 */
export interface ImportacionResult {
  total: number
  exitosos: number
  errores: number
  detalles: Array<{
    fila: number
    identificacion: string
    status: 'creado' | 'omitido' | 'error'
    mensaje: string
  }>
}

