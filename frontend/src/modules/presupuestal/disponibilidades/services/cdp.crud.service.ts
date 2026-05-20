/**
 * Servicio CRUD para operaciones básicas de CDPs
 */

import api from '@/services/api'
import { toISODateString } from '@/utils/dateUtils'
import { downloadPdfDocument } from '../../shared/utils'
import type { DisponibilidadPresupuestal, CambiarEstadoCDP, CDPFormData } from '../types/cdp.types'
import type {
import { logger } from '@/utils/logger'
  PaginatedResponse,
  ListarCDPsParams
} from './cdp.types.service'

/**
 * Servicio CRUD para CDPs
 */
export const cdpCrudService = {
  /**
   * Obtener lista paginada de CDPs con filtros opcionales
   */
  async listarCDPs(params: ListarCDPsParams = {}): Promise<PaginatedResponse<DisponibilidadPresupuestal>> {
    const searchParams = new URLSearchParams()

    // Inyectar vigencia desde sessionStorage si no viene explícita
    if (params.vigencia === undefined) {
      try {
        const v = sessionStorage.getItem('vigenciaActual')
        if (v) params.vigencia = parseInt(v, 10)
      } catch {/* ignore */ }
    }

    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        searchParams.append(key, String(value))
      }
    })

    const response = await api.get('presupuestal/disponibilidades/', { params: Object.fromEntries(searchParams) })
    const data: PaginatedResponse<DisponibilidadPresupuestal> | DisponibilidadPresupuestal[] = response.data

    // Manejo defensivo si backend no tiene paginación y retorna lista simple
    if (Array.isArray(data)) {
      return { count: data.length, results: data } as PaginatedResponse<DisponibilidadPresupuestal>
    }

    // Asegurar shape mínima
    if (!('results' in data) && 'length' in (data as unknown[])) {
      return { count: (data as unknown[]).length, results: data as DisponibilidadPresupuestal[] } as PaginatedResponse<DisponibilidadPresupuestal>
    }

    return data
  },

  /**
   * Obtener un CDP específico por ID
   */
  async obtenerCDP(id: number): Promise<DisponibilidadPresupuestal> {
    const response = await api.get(`presupuestal/disponibilidades/${id}/`)
    return response.data
  },

  /**
   * Crear un nuevo CDP
   */
  async crearCDP(data: CDPFormData): Promise<DisponibilidadPresupuestal> {
    try {
      logger.debug('📤 [CDP Service] Datos recibidos del formulario:', data)

      // Filtrar detalles válidos (valor > 0 y rubro_id válido)
      const detallesValidos = (data.detalles || []).filter(det =>
        det.rubro_id &&
        det.rubro_id > 0 &&
        Number(det.valor) > 0
      )

      if (detallesValidos.length === 0) {
        throw new Error('Debe agregar al menos un rubro con valor mayor a cero')
      }

      logger.debug('📋 [CDP Service] Detalles válidos filtrados:', detallesValidos)

      // Mapear detalles con todos los campos requeridos
      const detallesMapeados = detallesValidos.map(det => {
        // Convertir valor a número y redondear a 2 decimales
        const valorNumerico = Number(Number(det.valor).toFixed(2))

        return {
          rubro_id: det.rubro_id,  // Backend espera 'rubro_id', no 'rubro_presupuestal'
          valor: valorNumerico,  // Asegurar que sea número con máximo 2 decimales
          descripcion: det.descripcion || '',  // Campo opcional pero esperado
          fuente_financiacion: det.fuente_financiacion || 'FF1',  // Campo específico por rubro (default FF1)
          centro_costos: det.centro_costos || null  // Campo específico por rubro (puede ser null)
        }
      })

      // Calcular valor_total como suma de detalles (redondear a 2 decimales)
      const valorTotal = Number(
        detallesMapeados.reduce((sum, det) => sum + det.valor, 0).toFixed(2)
      )

      logger.debug('💰 [CDP Service] Valor total calculado:', valorTotal)
      logger.debug('📋 [CDP Service] Detalles mapeados:', detallesMapeados)

      // Validar que fecha_expedicion esté presente
      if (!data.fecha_expedicion) {
        throw new Error('La fecha de expedición es obligatoria')
      }

      // Construir payload según CrearCDPSerializer del backend
      const payload: Record<string, unknown> = {
        objeto_gasto: data.objeto_gasto || '',  // Asegurar que no sea undefined
        valor_total: valorTotal,  // Backend espera 'valor_total' (suma de detalles)
        detalles: detallesMapeados,
        observaciones: data.observaciones ?? '',  // Convertir null/undefined a string vacío
        fecha_expedicion: toISODateString(data.fecha_expedicion)  // Convertir a ISO sin timezone
      }

      // Campos opcionales según el serializer
      if (data.fecha_vencimiento) {
        payload.fecha_vencimiento = toISODateString(data.fecha_vencimiento)  // Convertir a ISO sin timezone
      }

      // Campos presupuestales adicionales
      if (data.tipo_operacion) {
        payload.tipo_operacion = data.tipo_operacion
      }
      if (data.dependencia_solicitante) {
        payload.dependencia_solicitante = data.dependencia_solicitante
      }
      if (data.situacion_fondos) {
        payload.situacion_fondos = data.situacion_fondos
      }
      if (data.dias_vigencia_cdp) {
        payload.dias_vigencia_cdp = data.dias_vigencia_cdp
      }
      if (data.requiere_vigencias_futuras !== undefined) {
        payload.requiere_vigencias_futuras = data.requiere_vigencias_futuras
      }

      // Campos BPIN (Banco de Proyectos de Inversión Nacional)
      if (data.codigo_bpin) {
        payload.codigo_bpin = data.codigo_bpin
      }
      if (data.nombre_bpin) {
        payload.nombre_bpin = data.nombre_bpin
      }

      logger.debug('🚀 [CDP Service] Payload final a enviar al backend:', payload)
      logger.debug('📊 [CDP Service] Validación de suma:')
      logger.debug('  - Valor total:', valorTotal)
      logger.debug('  - Suma detalles:', detallesMapeados.reduce((sum, d) => sum + Number(d.valor), 0))

      const response = await api.post('presupuestal/disponibilidades/', payload)
      logger.debug('✅ [CDP Service] Respuesta del backend:', response.data)
      return response.data

    } catch (error: unknown) {
      const err = error as { response?: { data?: unknown }; message?: string }
      logger.error('❌ Error al crear CDP:', err?.response?.data || err.message)
      throw error
    }
  },

  /**
   * Actualizar un CDP existente
   */
  async actualizarCDP(id: number, data: Partial<CDPFormData>): Promise<DisponibilidadPresupuestal> {
    try {
      // Construir payload para actualización
      const payload: Record<string, unknown> = {}

      // Mapear campos básicos
      if (data.objeto_gasto !== undefined) payload.objeto_gasto = data.objeto_gasto
      if (data.observaciones !== undefined) payload.observaciones = data.observaciones ?? ''  // Convertir null a string vacío
      if (data.situacion_fondos !== undefined) payload.situacion_fondos = data.situacion_fondos
      if (data.dias_vigencia_cdp !== undefined) payload.dias_vigencia_cdp = data.dias_vigencia_cdp
      if (data.fecha_expedicion !== undefined) payload.fecha_expedicion = toISODateString(data.fecha_expedicion)  // Convertir a ISO sin timezone
      if (data.fecha_vencimiento !== undefined) payload.fecha_vencimiento = toISODateString(data.fecha_vencimiento)  // Convertir a ISO sin timezone
      if (data.requiere_vigencias_futuras !== undefined) payload.requiere_vigencias_futuras = data.requiere_vigencias_futuras

      // Campos presupuestales adicionales
      if (data.tipo_operacion !== undefined) payload.tipo_operacion = data.tipo_operacion
      if (data.dependencia_solicitante !== undefined) payload.dependencia_solicitante = data.dependencia_solicitante

      // Campos BPIN (Banco de Proyectos de Inversión Nacional)
      if (data.codigo_bpin !== undefined) payload.codigo_bpin = data.codigo_bpin
      if (data.nombre_bpin !== undefined) payload.nombre_bpin = data.nombre_bpin

      // Si se actualiza valor_total, calcularlo desde valor_solicitado
      // Redondear a 2 decimales para evitar errores de precisión (backend solo acepta 2 decimales)
      if (data.valor_solicitado !== undefined) {
        payload.valor_total = Number((Number(data.valor_solicitado) || 0).toFixed(2))
      }

      // Si hay detalles, mapearlos igual que en crearCDP
      if (data.detalles && data.detalles.length > 0) {
        const valorTotal = Number((Number(data.valor_solicitado) || 0).toFixed(2))

        payload.detalles = data.detalles.map(det => {
          const valorNumerico = Number(det.valor)  // Convertir a número (puede venir como string del backend)

          return {
            rubro_id: det.rubro_id,
            valor: valorNumerico,  // Asegurar que sea número
            // porcentaje: ELIMINADO - el backend lo calcula automáticamente
            descripcion: '',
            fuente_financiacion: det.fuente_financiacion,  // Campo específico por rubro
            centro_costos: det.centro_costos               // Campo específico por rubro
          }
        })
      }

      const response = await api.patch(`presupuestal/disponibilidades/${id}/`, payload)
      return response.data

    } catch (error: unknown) {
      const err = error as { response?: { data?: unknown }; message?: string }
      logger.error('❌ Error al actualizar CDP:', err?.response?.data || err.message)
      throw error
    }
  },

  /**
   * Eliminar un CDP (usa anulación lógica para preservar trazabilidad)
   * @deprecated Use anularCDP() instead para claridad semántica
   */
  async eliminarCDP(id: number, motivo: string = 'Anulado desde interfaz de usuario'): Promise<DisponibilidadPresupuestal> {
    logger.warn('eliminarCDP() está deprecado. Use anularCDP() para mayor claridad.')
    return this.anularCDP(id, motivo)
  },

  /**
   * Anular un CDP
   */
  async anularCDP(id: number, motivo: string): Promise<DisponibilidadPresupuestal> {
    // Usar endpoint consistente con la arquitectura actual
    try {
      const response = await api.post(`presupuestal/disponibilidades/${id}/anular/`, {
        motivo_anulacion: motivo
      })
      return response.data
    } catch (error: unknown) {
      const err = error as { response?: { status?: number } }
      // Fallback para compatibilidad con rutas legacy
      if (err.response?.status === 404) {
        const response = await api.post(`presupuestal/cdp/${id}/anular/`, {
          motivo_anulacion: motivo
        })
        return response.data
      }
      throw error
    }
  },

  /**
   * Cambiar estado de un CDP
   */
  async cambiarEstado(id: number, data: CambiarEstadoCDP): Promise<DisponibilidadPresupuestal> {
    // Usar endpoint consistente con la arquitectura actual
    try {
      const response = await api.post(`presupuestal/disponibilidades/${id}/cambiar-estado/`, data)
      return response.data
    } catch (error: unknown) {
      const err = error as { response?: { status?: number; data?: { error?: string; detail?: string } } }
      // Fallback con guión bajo para compatibilidad
      if (err.response?.status === 404) {
        const response = await api.post(`presupuestal/disponibilidades/${id}/cambiar_estado/`, data)
        return response.data
      }
      // Extraer mensaje de error del backend
      const errorMessage = err.response?.data?.error || err.response?.data?.detail || 'Error al cambiar estado del CDP'
      throw new Error(errorMessage)
    }
  },

  /**
   * Duplicar un CDP existente
   */
  async duplicarCDP(id: number): Promise<DisponibilidadPresupuestal> {
    const response = await api.post(`presupuestal/disponibilidades/${id}/duplicar/`)
    return response.data
  },

  /**
   * Importar CDPs desde archivo CSV o Excel
   */
  async importarCDPs(formData: FormData): Promise<{ mensaje: string; detalles?: string[] }> {
    const response = await api.post('presupuestal/disponibilidades/importar-csv/', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    return response.data
  },

  /**
   * Descargar plantilla Excel para importación de CDPs
   */
  async descargarPlantillaImportacion(): Promise<ArrayBuffer> {
    const response = await api.get('presupuestal/disponibilidades/plantilla-importacion/', {
      responseType: 'arraybuffer',
    })
    return response.data
  },

  /**
   * Descargar PDF oficial de un CDP
   */
  async descargarPDF(id: number): Promise<void> {
    await downloadPdfDocument(
      `presupuestal/reportes/documentos/cdp/${id}/pdf/`,
      `CDP_${id}.pdf`,
    )
  }
}