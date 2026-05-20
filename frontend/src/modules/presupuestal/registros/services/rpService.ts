/**
 * Servicio para gestión de Registros Presupuestales (RP)
 * Conecta con la API REST de RPs del backend
 */

import api from '@/services/api'
import { downloadPdfDocument } from '../../shared/utils'
import type { PaginatedResponse } from '@/types'
import type {
import { logger } from '@/utils/logger'
  CrearRPData,
  RP,
  ActualizarRPData,
  FiltrosRP,
  EstadisticasRP
} from '../types/rp.types'

// Interfaz para rubros de un CDP
export type RubroCDP = {
  id: number
  rubro_id: number
  rubro_codigo: string
  rubro_codigo_completo: string
  rubro_nombre: string
  valor_asignado: number
  porcentaje: number
}

// Interfaz para CDPs disponibles para RPs
export type CDPDisponible = {
  id: number
  numero_cdp: string
  fecha_elaboracion: string
  fecha_expedicion?: string
  vigencia_fiscal: number
  estado: string
  valor_total: number  // Valor total del CDP
  valor_solicitado: number  // Mismo que valor_total (para compatibilidad)
  objeto_gasto: string
  beneficiario_nombre?: string
  // Campos opcionales de rubro (del primer detalle del CDP - para compatibilidad)
  rubro_presupuestal_codigo?: string
  rubro_presupuestal_nombre?: string
  rubro_codigo_completo?: string
  // NUEVO: Lista completa de rubros del CDP
  rubros?: RubroCDP[]
  total_rubros?: number
  // Campos de clasificación oficial
  tipo_operacion?: string  // Código de tipo de operación (C1-C12, TP1-TP5)
  fuente_financiacion?: string  // Código de fuente de financiación
  
  // 🆕 CAMPOS PARA AUTO-CONFIGURACIÓN DE RP
  es_contractual?: boolean  // true si tipo_operacion es C1-C12, false si es TP1-TP5
  tipo_compromiso?: string  // 'CONTRACTUAL' o 'NO_CONTRACTUAL' sugerido
  tipo_contrato_sugerido?: string  // Tipo de contrato sugerido según tipo_operacion
  puede_heredar_fecha?: boolean  // true si puede heredar fecha_expedicion del CDP
  
  // Información adicional del CDP para contexto
  dependencia_solicitante?: string
  situacion_fondos?: string
  requiere_vigencias_futuras?: boolean
  observaciones_cdp?: string
}

// Tipos adicionales para respuestas de API
export type LiberacionDiferencias = {
  mensaje: string
  valor_total_liberado: number
  liberaciones: Array<{
    cdp_id: number
    cdp_numero: string
    valor_liberado: number
  }>
}

export type DiferenciaPendiente = {
  rp_id: number
  rp_numero: string
  valor_diferencia: number
  cdps: Array<{
    cdp_id: number
    cdp_numero: string
    valor_liberado: number
  }>
}

export type CuotaPago = {
  id: number
  numero_cuota: number
  fecha_pago: string
  valor_cuota: number
  estado: string
  descripcion?: string
}

export type PlantillaCuota = {
  numero_cuota: number
  fecha_pago: string
  valor_cuota: number
  descripcion: string
}

export type Beneficiario = {
  id: number
  nombre_completo: string
  numero_identificacion: string
  tipo_identificacion: string
  email?: string
}

export type ObligacionPresupuestal = {
  id: number
  numero_op: string
  estado: string
  valor: number
  fecha_elaboracion: string
}

class RPService {
  private baseURL = '/presupuestal/registros-presupuestales'

  /**
   * Obtiene una lista paginada de RPs
   */
  async obtenerRPs(filtros?: FiltrosRP, page: number = 1, pageSize: number = 10): Promise<PaginatedResponse<RP>> {
    const params = new URLSearchParams()

    if (filtros) {
      Object.entries(filtros).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== '') {
          params.append(key, value.toString())
        }
      })
    }

    if (page) params.append('page', page.toString())
    if (pageSize) params.append('page_size', pageSize.toString())

    // Ordenar por número de RP descendente (últimos primero)
    // El signo '-' indica orden descendente
    params.append('ordering', '-numero_rp')
    
    const finalUrl = `${this.baseURL}/?${params.toString()}`
    logger.debug('🔗 RPService.obtenerRPs - URL:', finalUrl)
    logger.debug('📤 RPService.obtenerRPs - Parámetros:', Object.fromEntries(params))

    try {
      logger.debug('📡 RPService.obtenerRPs - Enviando request...')
      const response = await api.get(finalUrl)
      
      logger.debug('✅ RPService.obtenerRPs - Response exitoso:', {
        status: response.status,
        statusText: response.statusText,
        dataType: Array.isArray(response.data) ? 'array' : 'object',
        dataKeys: Object.keys(response.data),
        count: response.data?.count,
        resultsLength: response.data?.results?.length,
        fullData: response.data // Log completo de la respuesta
      })
      
      if (response.data?.results) {
        logger.debug('📋 RPService.obtenerRPs - Primeros RPs:', 
          response.data.results.slice(0, 3).map((rp: RP) => ({
            id: rp.id,
            numero_rp: rp.numero_rp,
            anulado: rp.anulado,
            vigencia_fiscal: rp.vigencia_fiscal,
            beneficiario: rp.beneficiario,
            beneficiario_nombre: rp.beneficiario_nombre,
            beneficiario_documento: rp.beneficiario_documento
          }))
        )
      }

      return response.data
    } catch (error) {
      const err = error as { message?: string; response?: { status?: number; statusText?: string; data?: unknown } }
      logger.error('❌ RPService.obtenerRPs - Error:', {
        message: err.message,
        status: err.response?.status,
        statusText: err.response?.statusText,
        responseData: err.response?.data,
        url: finalUrl
      })
      throw error
    }
  }

  /**
   * Obtener RP por ID
   */
  async obtenerRP(id: number): Promise<RP> {
    const response = await api.get(`${this.baseURL}/${id}/`)
    return response.data
  }

  /**
   * Crear un nuevo RP
   */
  async crearRP(data: CrearRPData): Promise<RP> {
    logger.debug('🌐 Enviando datos al backend:', {
      url: `${this.baseURL}/`,
      data: data,
      dataKeys: Object.keys(data),
      dataSize: JSON.stringify(data).length
    })
    
    try {
      const response = await api.post(`${this.baseURL}/`, data)
      logger.debug('✅ Respuesta exitosa del backend:', response.data)
      return response.data
    } catch (error) {
      const err = error as { response?: { status?: number; statusText?: string; data?: unknown; headers?: unknown }; config?: unknown }
      logger.error('❌ Error del backend:', {
        status: err.response?.status,
        statusText: err.response?.statusText,
        data: err.response?.data,
        headers: err.response?.headers,
        config: err.config
      })
      
      // 🔍 Logging detallado del error para debugging
      logger.group('🚨 Análisis detallado del error 400')
      logger.debug('📊 Status:', err.response?.status)
      logger.debug('📝 Status Text:', err.response?.statusText)
      logger.debug('📦 Response Data:', err.response?.data)
      
      if (err.response?.data) {
        logger.debug('🔍 Tipo de error data:', typeof err.response.data)
        logger.debug('🗺 Claves del error:', Object.keys(err.response.data as object))
        
        // Si es un objeto, mostrar cada campo con error
        if (typeof err.response.data === 'object' && err.response.data !== null) {
          Object.entries(err.response.data).forEach(([key, value]) => {
            logger.debug(`  • ${key}:`, value)
          })
        }
      }
      
      logger.debug('📤 Request Data (primeros 500 caracteres):', JSON.stringify(data).substring(0, 500))
      logger.groupEnd()
      
      throw error
    }
  }

  /**
   * Actualizar un RP existente
   */
  async actualizarRP(id: number, data: ActualizarRPData): Promise<RP> {
    logger.debug('🔧 RPService.actualizarRP - Datos a enviar:', {
      id,
      dataKeys: Object.keys(data),
      data: data
    })
    
    try {
      const response = await api.patch(`${this.baseURL}/${id}/`, data)
      logger.debug('✅ RPService.actualizarRP - Response exitoso:', response.data)
      return response.data
    } catch (error: unknown) {
      logger.group('❌ RPService.actualizarRP - Error Detallado')
      logger.error('Status:', error.response?.status)
      logger.error('Status Text:', error.response?.statusText)
      logger.error('Error del Backend:', error.response?.data)
      
      // Si es un objeto, mostrar cada campo con error
      if (error.response?.data && typeof error.response.data === 'object') {
        logger.error('Errores por campo:')
        Object.entries(error.response.data).forEach(([key, value]) => {
          logger.error(`  • ${key}:`, value)
        })
      }
      
      logger.error('Datos que se enviaron:', data)
      logger.groupEnd()
      
      throw error
    }
  }

  /**
   * Eliminar/Anular un RP
   */
  async eliminarRP(id: number): Promise<void> {
    await api.delete(`${this.baseURL}/${id}/`)
  }

  /**
   * Expedir un RP (cambiar estado de BORRADOR a EXPEDIDO)
   */
  async expedirRP(id: number): Promise<RP> {
    const response = await api.post(`${this.baseURL}/${id}/expedir/`)
    return response.data
  }

  /**
   * Anular un RP con motivo
   */
  async anularRP(id: number, motivo: string): Promise<RP> {
    const response = await api.post(`${this.baseURL}/${id}/anular/`, {
      motivo_anulacion: motivo
    })
    return response.data
  }

  /**
   * Obtener estadísticas de RPs por vigencia
   */
  async obtenerEstadisticas(vigencia?: number): Promise<EstadisticasRP> {
    const params = vigencia ? `?vigencia_fiscal=${vigencia}` : ''
    const finalUrl = `${this.baseURL}/estadisticas/${params}`
    
    logger.debug('🔗 RPService.obtenerEstadisticas - URL:', finalUrl)

    try {
      logger.debug('📡 RPService.obtenerEstadisticas - Enviando request...')
      const response = await api.get(finalUrl)
      
      logger.debug('✅ RPService.obtenerEstadisticas - Response exitoso:', {
        status: response.status,
        statusText: response.statusText,
        dataKeys: Object.keys(response.data),
        fullData: response.data
      })

      return response.data
    } catch (error) {
      const err = error as { message?: string; response?: { status?: number; statusText?: string; data?: unknown } }
      logger.error('❌ RPService.obtenerEstadisticas - Error:', {
        message: err.message,
        status: err.response?.status,
        statusText: err.response?.statusText,
        responseData: err.response?.data,
        url: finalUrl
      })
      throw error
    }
  }

  /**
   * Obtener CDPs elaborados disponibles para crear RPs
   * Usa el endpoint del ViewSet de RPs para CDPs disponibles
   */
  async obtenerCDPsDisponibles(vigencia?: number): Promise<{count: number, results: CDPDisponible[], vigencia?: number, empresa_id?: number, empresa_nombre?: string, message?: string}> {
    const params = vigencia ? `?vigencia=${vigencia}` : ''
    const response = await api.get(`${this.baseURL}/obtener_cdps_disponibles/${params}`)
    return response.data
  }

  /**
   * Simular liberación de diferencias CDP vs Contrato
   */
  async simularLiberacion(id: number): Promise<LiberacionDiferencias> {
    const response = await api.get(`${this.baseURL}/${id}/simular_liberacion/`)
    return response.data
  }

  /**
   * Liberar diferencias CDP vs Contrato
   */
  async liberarDiferencias(id: number): Promise<LiberacionDiferencias> {
    logger.debug('🔓 RPService.liberarDiferencias - Intentando liberar diferencias:', { id })
    
    try {
      const response = await api.post(`${this.baseURL}/${id}/liberar_diferencias/`)
      logger.debug('✅ RPService.liberarDiferencias - Éxito:', response.data)
      return response.data
    } catch (error: unknown) {
      logger.group('❌ RPService.liberarDiferencias - Error Detallado')
      logger.error('Status:', error.response?.status)
      logger.error('Status Text:', error.response?.statusText)
      logger.error('Error del Backend:', error.response?.data)
      
      // Si es un objeto, mostrar cada campo con error
      if (error.response?.data && typeof error.response.data === 'object') {
        logger.error('Errores por campo:')
        Object.entries(error.response.data).forEach(([key, value]) => {
          logger.error(`  • ${key}:`, value)
        })
      }
      
      logger.error('ID del RP:', id)
      logger.groupEnd()
      
      throw error
    }
  }

  /**
   * Obtener diferencias pendientes de liberación
   */
  async obtenerDiferenciasPendientes(): Promise<DiferenciaPendiente[]> {
    const response = await api.get(`${this.baseURL}/diferencias_pendientes/`)
    return response.data
  }

  /**
   * Liberar diferencias de múltiples RPs
   */
  async liberarDiferenciasMasivo(rpIds: number[]): Promise<LiberacionDiferencias> {
    const response = await api.post(`${this.baseURL}/liberar_diferencias_masivo/`, {
      rp_ids: rpIds
    })
    return response.data
  }

  /**
   * Obtener cronograma de pagos de un RP
   */
  async obtenerCronogramaPagos(rpId: number): Promise<CuotaPago[]> {
    const response = await api.get(`rp-cuotas/?rp_id=${rpId}`)
    return response.data
  }

  /**
   * Generar obligación presupuestal desde una cuota del cronograma
   */
  async generarObligacionDesdeCuota(cuotaId: number): Promise<ObligacionPresupuestal> {
    const response = await api.post(`rp-cuotas/${cuotaId}/generar_obligacion/`)
    return response.data
  }

  /**
   * Validar disponibilidad presupuestal antes de crear RP
   */
  async validarDisponibilidad(cdpIds: string[], valorContrato: number): Promise<boolean> {
    try {
      const response = await api.post(`${this.baseURL}/validar_disponibilidad/`, {
        cdp_ids: cdpIds,
        valor_contrato: valorContrato
      })
      return response.data.disponible
    } catch (error) {
      logger.error('Error validando disponibilidad:', error)
      return false
    }
  }

  /**
   * Obtener plantilla de cronograma según modalidad de pago
   */
  async obtenerPlantillaCronograma(
    modalidadPago: string,
    valorContrato: number,
    duracionMeses: number,
    tieneAnticipo: boolean = false,
    valorAnticipo: number = 0
  ): Promise<PlantillaCuota[]> {
    try {
      const response = await api.post(`${this.baseURL}/plantilla_cronograma/`, {
        modalidad_pago: modalidadPago,
        valor_contrato: valorContrato,
        duracion_meses: duracionMeses,
        tiene_anticipo: tieneAnticipo,
        valor_anticipo: valorAnticipo
      })
      return response.data
    } catch (error) {
      logger.error('Error obteniendo plantilla cronograma:', error)
      return []
    }
  }

  /**
   * Buscar beneficiarios disponibles
   */
  async buscarBeneficiarios(termino: string): Promise<Beneficiario[]> {
    try {
      const response = await api.get(`beneficiarios/buscar/?q=${encodeURIComponent(termino)}`)
      return response.data
    } catch (error) {
      logger.error('Error buscando beneficiarios:', error)
      return []
    }
  }

  /**
   * Validar reglas de negocio antes de comprometer RP
   */
  async validarReglas(rpData: CrearRPData): Promise<{valido: boolean, errores: string[]}> {
    try {
      const response = await api.post(`${this.baseURL}/validar_reglas/`, rpData)
      return response.data
    } catch (error) {
      logger.error('Error validando reglas:', error)
      return { valido: false, errores: ['Error al validar reglas de negocio'] }
    }
  }

  /**
   * Obtener el próximo número de RP disponible para la empresa
   */
  async obtenerProximoNumeroRP(): Promise<{
    numero_rp: string
    secuencia: number
    empresa: string
    vigencia: number
  }> {
    logger.debug('🌐 RPService.obtenerProximoNumeroRP - Iniciando solicitud')
    
    try {
      const response = await api.get(`${this.baseURL}/proximo_numero/`)
      
      logger.debug('✅ RPService.obtenerProximoNumeroRP - Número obtenido:', {
        numero_rp: response.data.numero_rp,
        secuencia: response.data.secuencia,
        vigencia: response.data.vigencia
      })
      
      return response.data
    } catch (error) {
      const err = error as { message?: string; response?: { status?: number; statusText?: string; data?: unknown } }
      logger.error('❌ RPService.obtenerProximoNumeroRP - Error:', {
        message: err.message,
        status: err.response?.status,
        statusText: err.response?.statusText,
        responseData: err.response?.data
      })
      throw error
    }
  }

  /**
   * Obtener cuotas disponibles del cronograma para generar OP
   * @param rpId ID del Registro Presupuestal
   * @returns Lista de cuotas pendientes (sin OP asociada)
   */
  async obtenerCuotasDisponibles(rpId: number): Promise<{
    success: boolean
    count: number
    cuotas_disponibles: Array<{
      id: number
      numero_cuota: number
      descripcion: string
      valor_cuota: number
      porcentaje_cuota: number
      fecha_pago_programada: string
      fecha_sugerida: string
      estado: string
      esta_vencida: boolean
      dias_vencimiento: number
    }>
    rp_numero: string
    rp_valor: number
  }> {
    logger.debug('🌐 RPService.obtenerCuotasDisponibles - Iniciando solicitud', { rpId })
    
    try {
      const response = await api.get(`${this.baseURL}/${rpId}/cuotas-disponibles/`)
      
      logger.debug('✅ RPService.obtenerCuotasDisponibles - Cuotas obtenidas:', {
        count: response.data.count,
        rp_numero: response.data.rp_numero,
        cuotas: response.data.cuotas_disponibles?.length || 0
      })
      
      return response.data
    } catch (error) {
      const err = error as { message?: string; response?: { status?: number; statusText?: string; data?: unknown } }
      logger.error('❌ RPService.obtenerCuotasDisponibles - Error:', {
        message: err.message,
        status: err.response?.status,
        statusText: err.response?.statusText,
        responseData: err.response?.data
      })
      throw error
    }
  }

  /**
   * Descargar PDF oficial de un RP
   */
  async descargarPDF(id: number): Promise<void> {
    await downloadPdfDocument(
      `presupuestal/reportes/documentos/rp/${id}/pdf/`,
      `RP_${id}.pdf`,
    )
  }

}

// Exportar una instancia del servicio
const rpService = new RPService()
export default rpService