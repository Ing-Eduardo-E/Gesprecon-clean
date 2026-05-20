/**
 * Servicio de Integración del Módulo de Nómina
 *
 * Este servicio maneja la integración con otros módulos del sistema:
 * - Beneficiarios: Conversión y sincronización
 * - Presupuestal: Validación y generación de documentos
 * - Contabilidad: Generación de asientos contables
 *
 * NOTA: Las URLs usan /nomina/ (api.ts ya incluye /api/ en el baseURL)
 */

import api from '@/services/api'
import type {
import { logger } from '@/utils/logger'
  BeneficiarioToEmpleadoData,
  SincronizacionBeneficiarioEmpleado,
  FiltrosBeneficiariosParaEmpleados,
  CrearRPNominaData,
  ValidacionDisponibilidadNomina,
  CrearOPNominaData,
  GenerarAsientoNominaData,
  PlantillaContableNomina,
  ConciliacionNominaContable,
  FlujoLiquidacionNomina,
  ConfiguracionIntegracionNomina,
  ResultadoIntegracion,
  EventoIntegracion
} from '../types/integration.types'

// El api de '@/services/api' ya tiene el baseURL configurado
const API_BASE = '/nomina'

// ============================================================================
// SISTEMA DE CACHÉ
// ============================================================================

interface CacheItem<T> {
  data: T
  timestamp: number
  ttl: number // Time to live in milliseconds
}

class CacheService {
  private cache = new Map<string, CacheItem<unknown>>()

  set<T>(key: string, data: T, ttl: number = 300000): void { // Default TTL: 5 minutes
    this.cache.set(key, {
      data,
      timestamp: Date.now(),
      ttl
    })
  }

  get<T>(key: string): T | null {
    const item = this.cache.get(key)
    if (!item) return null

    if (Date.now() - item.timestamp > item.ttl) {
      this.cache.delete(key)
      return null
    }

    return item.data as T
  }

  clear(): void {
    this.cache.clear()
  }

  delete(key: string): void {
    this.cache.delete(key)
  }

  // Limpiar elementos expirados
  cleanup(): void {
    const now = Date.now()
    for (const [key, item] of this.cache.entries()) {
      if (now - item.timestamp > item.ttl) {
        this.cache.delete(key)
      }
    }
  }
}

const cacheService = new CacheService()

// Limpiar caché cada 10 minutos
setInterval(() => cacheService.cleanup(), 600000)

// ============================================================================
// MANEJO DE CONCURRENCIA
// ============================================================================

class RequestManager {
  private pendingRequests = new Map<string, Promise<unknown>>()

  async execute<T>(key: string, requestFn: () => Promise<T>): Promise<T> {
    // Si ya hay una petición en curso con la misma clave, esperarla
    if (this.pendingRequests.has(key)) {
      return this.pendingRequests.get(key) as Promise<T>
    }

    // Crear nueva petición
    const promise = requestFn().finally(() => {
      // Limpiar la petición pendiente cuando termine
      this.pendingRequests.delete(key)
    })

    // Guardar la petición pendiente
    this.pendingRequests.set(key, promise)

    return promise
  }
}

const requestManager = new RequestManager()

// ============================================================================
// UTILIDADES DE PETICIONES
// ============================================================================

/**
 * Crea una clave de caché basada en la URL y los parámetros
 */
const createCacheKey = (url: string, params?: Record<string, unknown>): string => {
  const paramsStr = params ? JSON.stringify(params) : ''
  return `${url}:${paramsStr}`
}

/**
 * Maneja errores de petición de forma estandarizada
 */
const handleRequestError = (error: unknown, defaultMessage: string = 'Error en la petición') => {
  logger.error(defaultMessage, error)

  const axiosError = error as { response?: { status?: number } }
  if (axiosError?.response?.status === 401) {
    // Token expirado o inválido, limpiar storage
    localStorage.removeItem('accessToken')
    sessionStorage.removeItem('accessToken')
    // Redirigir a login si es necesario
    // window.location.href = '/login'
  }

  throw error
}

/**
 * Ejecuta una petición con caché y manejo de concurrencia
 */
/**
 * Ejecuta una petición con caché y manejo de concurrencia
 */
const executeWithCache = async <T>(
  cacheKey: string,
  requestFn: () => Promise<T>,
  ttl: number = 300000
): Promise<T> => {
  // Verificar caché primero
  const cachedData = cacheService.get<T>(cacheKey)
  if (cachedData) {
    return cachedData
  }

  // Ejecutar petición con manejo de concurrencia
  return requestManager.execute(cacheKey, async () => {
    try {
      const data = await requestFn()
      cacheService.set(cacheKey, data, ttl)
      return data
    } catch (error) {
      handleRequestError(error)
      throw error
    }
  })
}

// ============================================================================
// INTEGRACIÓN CON BENEFICIARIOS
// ============================================================================

/**
 * Servicio para integración con beneficiarios
 */
export const beneficiariosIntegrationService = {
  /**
   * Convierte un beneficiario existente en empleado
   */
  async convertirBeneficiarioAEmpleado(
    datos: BeneficiarioToEmpleadoData
  ): Promise<ResultadoIntegracion> {
    const cacheKey = createCacheKey('convertirBeneficiarioAEmpleado', datos as unknown as Record<string, unknown>)

    return executeWithCache(cacheKey, async () => {
      const response = await api.post(
        `${API_BASE}/integracion/beneficiario-a-empleado/`,
        datos
      )
      return response.data
    }, 60000) // 1 minuto de caché
  },

  /**
   * Sincroniza datos entre beneficiario y empleado
   */
  async sincronizarBeneficiarioEmpleado(
    sincronizacion: SincronizacionBeneficiarioEmpleado
  ): Promise<ResultadoIntegracion> {
    try {
      const response = await api.post(
        `${API_BASE}/integracion/sincronizar-beneficiario-empleado/`,
        sincronizacion
      )
      return response.data
    } catch (error) {
      logger.error('Error al sincronizar beneficiario con empleado:', error)
      throw error
    }
  },

  /**
   * Busca beneficiarios que pueden convertirse en empleados
   */
  async buscarBeneficiariosParaEmpleados(
    filtros?: FiltrosBeneficiariosParaEmpleados
  ): Promise<unknown[]> {
    const cacheKey = createCacheKey('buscarBeneficiariosParaEmpleados', filtros as Record<string, unknown>)

    return executeWithCache(cacheKey, async () => {
      const params = new URLSearchParams()

      if (filtros) {
        Object.entries(filtros).forEach(([key, value]) => {
          if (value !== undefined && value !== null) {
            if (Array.isArray(value)) {
              value.forEach(v => params.append(key, String(v)))
            } else {
              params.append(key, String(value))
            }
          }
        })
      }

      const queryString = params.toString()
      const url = `${API_BASE}/integracion/beneficiarios-para-empleados/${queryString ? `?${queryString}` : ''}`

      const response = await api.get(url)

      return response.data
    }, 300000) // 5 minutos de caché
  },
}

// ============================================================================
// INTEGRACIÓN CON PRESUPUESTAL
// ============================================================================

/**
 * Servicio para integración con módulo presupuestal
 */
export const presupuestalIntegrationService = {
  /**
   * Valida disponibilidad presupuestal para nómina
   */
  async validarDisponibilidadNomina(
    validacion: ValidacionDisponibilidadNomina
  ): Promise<ResultadoIntegracion> {
    const cacheKey = createCacheKey('validarDisponibilidadNomina', validacion as unknown as Record<string, unknown>)

    return executeWithCache(cacheKey, async () => {
      const response = await api.post(
        `${API_BASE}/integracion/validar-disponibilidad/`,
        validacion
      )
      return response.data
    }, 180000) // 3 minutos de caché
  },

  /**
   * Genera RP (Registro Presupuestal) para nómina
   */
  async generarRPNomina(
    datos: CrearRPNominaData
  ): Promise<ResultadoIntegracion> {
    try {
      const response = await api.post(
        `${API_BASE}/integracion/generar-rp-nomina/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al generar RP de nómina:', error)
      throw error
    }
  },

  /**
   * Genera OP (Obligación Presupuestal) para nómina
   */
  async generarOPNomina(
    datos: CrearOPNominaData
  ): Promise<ResultadoIntegracion> {
    try {
      const response = await api.post(
        `${API_BASE}/integracion/generar-op-nomina/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al generar OP de nómina:', error)
      throw error
    }
  }
}

// ============================================================================
// INTEGRACIÓN CONTABLE
// ============================================================================

/**
 * Servicio para integración con módulo contable
 */
export const contabilidadIntegrationService = {
  /**
   * Genera asiento contable de nómina
   * 
   * @deprecated Este método está obsoleto. La generación de asientos contables
   * ahora se realiza automáticamente en el backend al aprobar el periodo de nómina.
   * El endpoint `/nomina/integracion/generar-asiento-contable/` ya no existe.
   * 
   * NOTA: Conservado solo para referencia histórica.
   */
  async generarAsientoNomina(
    datos: GenerarAsientoNominaData
  ): Promise<ResultadoIntegracion> {
    // OPERACIÓN AUTOMÁTICA: Este proceso ahora se ejecuta automáticamente
    // en el backend al aprobar el periodo de nómina.
    logger.warn('generarAsientoNomina está deprecado. La generación es automática al aprobar.');
    try {
      const response = await api.post(
        `${API_BASE}/integracion/generar-asiento-contable/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al generar asiento contable de nómina:', error)
      throw error
    }
  },

  /**
   * Obtiene plantillas contables de nómina
   */
  async obtenerPlantillasContables(): Promise<PlantillaContableNomina[]> {
    const cacheKey = 'obtenerPlantillasContables'

    return executeWithCache(cacheKey, async () => {
      const response = await api.get(
        `${API_BASE}/integracion/plantillas-contables/`
      )
      return response.data
    }, 600000) // 10 minutos de caché
  },

  /**
   * Realiza conciliación entre nómina y contabilidad
   * 
   * @deprecated Este método está obsoleto. La conciliación entre nómina y contabilidad
   * ahora se realiza automáticamente en el backend al aprobar el periodo de nómina.
   * El endpoint `/nomina/integracion/conciliar-nomina-contable/` ya no existe.
   * 
   * NOTA: Conservado solo para referencia histórica.
   */
  async conciliarNominaContable(
    conciliacion: ConciliacionNominaContable
  ): Promise<ResultadoIntegracion> {
    // OPERACIÓN AUTOMÁTICA: Este proceso ahora se ejecuta automáticamente
    // en el backend al aprobar el periodo de nómina.
    logger.warn('conciliarNominaContable está deprecado. La conciliación es automática al aprobar.');
    try {
      const response = await api.post(
        `${API_BASE}/integracion/conciliar-nomina-contable/`,
        conciliacion
      )
      return response.data
    } catch (error) {
      logger.error('Error al conciliar nómina con contabilidad:', error)
      throw error
    }
  }
}

// ============================================================================
// INTEGRACIÓN COMPLETA - FLUJO DE LIQUIDACIÓN
// ============================================================================

/**
 * Servicio para el flujo completo de liquidación de nómina
 */
export const liquidacionNominaService = {
  /**
   * Inicia el proceso de liquidación de nómina
   */
  async iniciarLiquidacion(
    datos: Partial<FlujoLiquidacionNomina>
  ): Promise<ResultadoIntegracion> {
    try {
      const response = await api.post(
        `${API_BASE}/integracion/iniciar-liquidacion/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al iniciar liquidación de nómina:', error)
      throw error
    }
  },

  /**
   * Procesa un paso específico de la liquidación
   */
  async procesarPasoLiquidacion(
    liquidacionId: string,
    paso: string,
    datos?: Record<string, unknown>
  ): Promise<ResultadoIntegracion> {
    try {
      const response = await api.post(
        `${API_BASE}/integracion/procesar-paso-liquidacion/${liquidacionId}/`,
        { paso, datos }
      )
      return response.data
    } catch (error) {
      logger.error('Error al procesar paso de liquidación:', error)
      throw error
    }
  },

  /**
   * Completa el proceso de liquidación
   */
  async completarLiquidacion(
    liquidacionId: string
  ): Promise<ResultadoIntegracion> {
    try {
      const response = await api.post(
        `${API_BASE}/integracion/completar-liquidacion/${liquidacionId}/`,
        {}
      )
      return response.data
    } catch (error) {
      logger.error('Error al completar liquidación de nómina:', error)
      throw error
    }
  },

  /**
   * Obtiene estado de una liquidación
   */
  async obtenerEstadoLiquidacion(
    liquidacionId: string
  ): Promise<FlujoLiquidacionNomina> {
    try {
      const response = await api.get(
        `${API_BASE}/integracion/estado-liquidacion/${liquidacionId}/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener estado de liquidación:', error)
      throw error
    }
  }
}

// ============================================================================
// CONFIGURACIÓN Y AUDITORÍA
// ============================================================================

/**
 * Servicio para configuración y auditoría de integración
 */
export const configuracionIntegrationService = {
  /**
   * Obtiene configuración de integración
   */
  async obtenerConfiguracion(): Promise<ConfiguracionIntegracionNomina> {
    const cacheKey = 'obtenerConfiguracion'

    return executeWithCache(cacheKey, async () => {
      const response = await api.get(
        `${API_BASE}/integracion/configuracion/`
      )
      return response.data
    }, 300000) // 5 minutos de caché
  },

  /**
   * Actualiza configuración de integración
   */
  async actualizarConfiguracion(
    configuracion: Partial<ConfiguracionIntegracionNomina>
  ): Promise<ResultadoIntegracion> {
    try {
      const response = await api.put(
        `${API_BASE}/integracion/configuracion/`,
        configuracion
      )
      return response.data
    } catch (error) {
      logger.error('Error al actualizar configuración de integración:', error)
      throw error
    }
  },

  /**
   * Registra evento de auditoría
   */
  async registrarEventoAuditoria(
    evento: Omit<EventoIntegracion, 'id' | 'fecha' | 'ip_registro'>
  ): Promise<EventoIntegracion> {
    try {
      const response = await api.post(
        `${API_BASE}/integracion/registrar-evento/`,
        evento
      )
      return response.data
    } catch (error) {
      logger.error('Error al registrar evento de auditoría:', error)
      throw error
    }
  },

  /**
   * Obtiene historial de eventos de auditoría
   */
  async obtenerHistorialEventos(
    filtros?: {
      tipo_evento?: string
      fecha_inicio?: string
      fecha_fin?: string
      usuario?: string
      page?: number
      page_size?: number
    }
  ): Promise<{ eventos: EventoIntegracion[], total: number }> {
    try {
      const params = new URLSearchParams()

      if (filtros) {
        Object.entries(filtros).forEach(([key, value]) => {
          if (value !== undefined && value !== null) {
            params.append(key, String(value))
          }
        })
      }

      const queryString = params.toString()
      const url = `${API_BASE}/integracion/historial-eventos/${queryString ? `?${queryString}` : ''}`

      const response = await api.get(url)

      return response.data
    } catch (error) {
      logger.error('Error al obtener historial de eventos:', error)
      throw error
    }
  }
}

// ============================================================================
// EXPORTACIÓN UNIFICADA
// ============================================================================

/**
 * Exportación unificada del servicio de integración
 */
export const integrationService = {
  // Beneficiarios
  ...beneficiariosIntegrationService,

  // Presupuestal
  ...presupuestalIntegrationService,

  // Contabilidad
  ...contabilidadIntegrationService,

  // Liquidación
  ...liquidacionNominaService,

  // Configuración
  ...configuracionIntegrationService
}

export default integrationService