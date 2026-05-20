/**
 * Servicio para gestión de rubros presupuestales
 * Operaciones CRUD para rubros de empresa basados en catálogos oficiales
 */

import api from '@/services/api'
import type {
import { logger } from '@/utils/logger'
  BusquedaCatalogoResponse,
  CrearRubroData,
  RubroPresupuestal,
  TipoPresupuesto
} from '../../shared/types/presupuestal.types'

export const rubrosService = {
  /**
   * Obtener todos los rubros presupuestales de una empresa
   * @param tipoPresupuesto - Filtro por tipo de presupuesto
   * @param vigencia - Filtro por vigencia (opcional, por defecto usa 2025)
   * @returns Lista completa de rubros sin límite de paginación
   */
  async obtenerRubros(tipoPresupuesto?: TipoPresupuesto, vigencia?: number): Promise<RubroPresupuestal[]> {
    const params: Record<string, number | string> = {
      _t: Date.now(), // Cache buster para forzar datos frescos
      page_size: 10000, // ✅ SOLICITAR TODOS LOS RUBROS SIN LÍMITE DE PAGINACIÓN
      vigencia: vigencia || 2025 // ✅ ESPECIFICAR VIGENCIA EXPLÍCITAMENTE
    }
    if (tipoPresupuesto) {
      params.tipo_presupuesto = tipoPresupuesto
    }

    const response = await api.get('presupuestal/rubros/', { params })

    // Si hay paginación y más datos, advertir
    if (response.data.next) {
      logger.warn('⚠️ ADVERTENCIA: Hay más datos paginados disponibles que no se están cargando')
      logger.warn('🔗 Siguiente página:', response.data.next)
    }

    return response.data.results || response.data
  },

  /**
   * Obtener SOLO las cuentas finales (tipo 'C') para tablas de árbol presupuestal
   * @param tipoPresupuesto - Filtro por tipo de presupuesto
   * @param vigencia - Filtro por vigencia (opcional, por defecto usa 2025)
   * @returns Lista de rubros tipo 'C' únicamente
   */
  async obtenerCuentasFinales(tipoPresupuesto?: TipoPresupuesto, vigencia?: number): Promise<RubroPresupuestal[]> {
    const params: Record<string, number | string> = {
      _t: Date.now(), // Cache buster para forzar datos frescos
      page_size: 10000, // ✅ SOLICITAR TODOS LOS RUBROS SIN LÍMITE DE PAGINACIÓN
      vigencia: vigencia || 2025 // ✅ ESPECIFICAR VIGENCIA EXPLÍCITAMENTE
    }
    if (tipoPresupuesto) {
      params.tipo_presupuesto = tipoPresupuesto
    }

    const response = await api.get('presupuestal/rubros/cuentas-finales/', { params })

    return response.data.results || response.data
  },

  /**
   * Busca información de un catálogo oficial por código
   */
  async buscarCatalogoPorCodigo(
    codigo: string,
    tipoPresupuesto: TipoPresupuesto
  ): Promise<BusquedaCatalogoResponse> {
    const response = await api.get('presupuestal/rubros/buscar-catalogo/', {
      params: {
        codigo: codigo.trim(),
        tipo_presupuesto: tipoPresupuesto
      }
    })
    return response.data
  },

  /**
   * Crea un rubro individual basado en un catálogo oficial
   */
  async crearRubroIndividual(data: CrearRubroData): Promise<{
    message: string
    rubro: RubroPresupuestal
    catalogo_origen: {
      tipo_entidad: string
      tipo_presupuesto: string
      tabla: string
    }
  }> {
    const response = await api.post('presupuestal/rubros/crear-individual/', {
      codigo: data.codigo.trim(),
      tipo_presupuesto: data.tipo_presupuesto
    })
    return response.data
  },

  /**
   * Crea un rubro y automáticamente genera los rubros padre si no existen
   * Ideal para códigos complejos como 1.1.02.06.005.07
   */
  async crearRubroConPadres(data: CrearRubroData & {
    presupuesto_inicial?: number
  }): Promise<{
    message: string
    rubros_creados: RubroPresupuestal[]
    jerarquia_completa: boolean
  }> {
    const payload: Record<string, unknown> = {
      codigo: data.codigo.trim(),
      tipoRubro: data.tipo_presupuesto
    }

    // Incluir presupuesto inicial si se proporciona
    if (data.presupuesto_inicial !== undefined) {
      payload.presupuesto_inicial = data.presupuesto_inicial
    }

    const response = await api.post('presupuestal/rubros/crear-con-padres/', payload)
    return response.data
  },

  /**
   * Crea un rubro personalizado con campos completamente editables
   * Útil para subcuentas específicas como servicios públicos
   */
  async crearRubroPersonalizado(data: Record<string, unknown>): Promise<{
    success: boolean
    rubro: RubroPresupuestal
    conversion_padre: boolean
    codigo_padre?: string
  }> {
    // Validar que el código exista y sea string antes de hacer trim()
    // Aceptar tanto 'codigo' como 'codigo_completo' para compatibilidad
    const codigoRaw = data.codigo_completo || data.codigo
    const codigoLimpio = (codigoRaw && typeof codigoRaw === 'string') ? codigoRaw.trim() : ''

    if (!codigoLimpio) {
      throw new Error('El código del rubro es requerido')
    }

    // ✅ DATOS PRINCIPALES DEL RUBRO
    const payload: Record<string, unknown> = {
      codigo_completo: codigoLimpio,
      nombre_cuenta: data.descripcion || data.nombre_cuenta || '',
      tipo_presupuesto: data.tipo_presupuesto,
      tipo: data.tipo || 'C',
      presupuesto_inicial: data.presupuesto_inicial || 0,
      definicion: data.definicion || '',
      soporte_legal: data.soporte_legal || '',
      crear_padres: data.crear_padres || false,

      // ✅ CAMPOS REQUERIDOS POR EL BACKEND
      vigencia: data.vigencia,  // Backend requiere vigencia para validar y crear rubro
      nivel: data.nivel,        // Backend requiere nivel del árbol presupuestal
      codigo_cuipo: data.codigo_cuipo,  // Código sin puntos (calculado automáticamente)

      // ✅ CAMPOS DE ESTADO DE APROBACIÓN - CRÍTICOS PARA VALIDACIÓN
      presupuesto_aprobado: data.presupuesto_aprobado || false,
      creado_post_aprobacion: data.creado_post_aprobacion || false,

      // ✨ INCLUIR CENTRO DE COSTOS PARA EICE
      ...(data.centro_costos !== undefined && data.centro_costos !== null && { centro_costos: data.centro_costos }),

      // 🆕 CAMPOS CONTABLES - Incluir contabilidad_1, contabilidad_2 y contraloria
      ...(data.contabilidad_1 !== undefined && data.contabilidad_1 !== null && { contabilidad_1: data.contabilidad_1 }),
      ...(data.contabilidad_2 !== undefined && data.contabilidad_2 !== null && { contabilidad_2: data.contabilidad_2 }),
      ...(data.contraloria !== undefined && data.contraloria !== null && { contraloria: data.contraloria }),
      ...(data.cuipo !== undefined && data.cuipo !== null && { cuipo: data.cuipo })
    }

    const response = await api.post('presupuestal/rubros/', payload)
    return response.data
  },

  /**
   * Crea una estructura completa de rubros con datos del catálogo
   */
  async crearEstructuraCompleta(data: { rubros: RubroPresupuestal[] }): Promise<{
    success: boolean
    rubros_creados: RubroPresupuestal[]
    message: string
  }> {
    const response = await api.post('presupuestal/rubros/crear-estructura-completa/', data)
    return response.data
  },

  /**
   * Edita un rubro existente
   */
  async editarRubro(rubroId: string, data: Partial<{
    nombre_cuenta: string
    definicion: string
    soporte_legal: string
    presupuesto_inicial: number
  }>): Promise<{
    message: string
    rubro: RubroPresupuestal
  }> {
    const response = await api.put(`/presupuestal/rubros/${rubroId}/editar/`, data)
    return response.data
  },

  /**
   * Actualiza el tipo y valor de un rubro (específico para cuentas tipo C)
   */
  async actualizarRubro(rubroId: string | number, data: {
    tipo: 'A' | 'C'
    presupuesto_inicial: number
    centro_costos?: string
    contabilidad_1?: string
    contabilidad_2?: string
    contraloria?: string
  }, tipoPresupuesto?: TipoPresupuesto): Promise<{
    message: string
    rubro: RubroPresupuestal
  }> {
    const response = await api.patch(`/presupuestal/rubros/${rubroId}/`, {
      tipo: data.tipo,
      presupuesto_inicial: data.presupuesto_inicial,
      ...(data.centro_costos !== undefined && { centro_costos: data.centro_costos }),
      ...(data.contabilidad_1 !== undefined && { contabilidad_1: data.contabilidad_1 }),
      ...(data.contabilidad_2 !== undefined && { contabilidad_2: data.contabilidad_2 }),
      ...(data.contraloria !== undefined && { contraloria: data.contraloria }),
      ...(tipoPresupuesto && { tipo_presupuesto: tipoPresupuesto })
    })
    return response.data
  },

  /**
   * Obtiene la lista de rubros de la empresa
   * ✅ SIN PAGINACIÓN - Obtiene TODOS los rubros
   */
  async obtenerRubrosEmpresa(tipoPresupuesto?: TipoPresupuesto): Promise<RubroPresupuestal[]> {
    const params: Record<string, number | string> = {
      page_size: 10000 // ✅ SOLICITAR TODOS LOS RUBROS SIN LÍMITE DE PAGINACIÓN
    }
    if (tipoPresupuesto) {
      params.tipo_presupuesto = tipoPresupuesto
    }

    const response = await api.get('presupuestal/rubros/', {
      params
    })

    // Si hay paginación y más datos, advertir
    if (response.data.next) {
      logger.warn('⚠️ obtenerRubrosEmpresa: Hay más datos paginados disponibles')
    }

    return response.data.results || response.data
  },

  /**
   * Obtiene resumen presupuestal de la empresa
   * @param vigencia - Vigencia fiscal (requerida por el backend)
   */
  async obtenerResumenPresupuestal(vigencia?: number): Promise<{
    empresa: {
      id: string
      nombre: string
      tipo: string
    }
    ingresos: {
      total: number
      actual: number
      ejecutado: number
      disponible: number
      cantidad: number
    }
    gastos: {
      total: number
      actual: number
      ejecutado: number
      disponible: number
      cantidad: number
    }
    balance: {
      inicial: number
      actual: number
      disponible: number
    }
    equilibrio: {
      total_ingresos: number
      total_gastos: number
      diferencia: number
      estado_equilibrio: 'equilibrado' | 'superavit' | 'deficit'
      porcentaje_diferencia: number
    }
  }> {
    const params: Record<string, number> = {
      // Usa la vigencia provista; si falta, el backend aplica la vigencia activa de la empresa
      ...(vigencia ? { vigencia } : {}),
    }

    const response = await api.get('presupuestal/rubros/resumen/', { params })
    const data = response.data

    // Mapear la respuesta del backend al formato esperado
    return {
      empresa: {
        id: '', // El backend no devuelve ID en este endpoint
        nombre: data.resumen_general?.empresa?.nombre || '',
        tipo: data.resumen_general?.empresa?.tipo || ''
      },
      ingresos: {
        total: data.por_tipo_presupuesto?.ingresos?.presupuesto || 0,
        actual: data.por_tipo_presupuesto?.ingresos?.presupuesto || 0,
        ejecutado: data.por_tipo_presupuesto?.ingresos?.ejecutado || 0,
        disponible: data.por_tipo_presupuesto?.ingresos?.disponible ?? ((data.por_tipo_presupuesto?.ingresos?.presupuesto || 0) - (data.por_tipo_presupuesto?.ingresos?.ejecutado || 0)),
        cantidad: data.por_tipo_presupuesto?.ingresos?.rubros || 0
      },
      gastos: {
        total: data.por_tipo_presupuesto?.gastos?.presupuesto || 0,
        actual: data.por_tipo_presupuesto?.gastos?.presupuesto || 0,
        ejecutado: data.por_tipo_presupuesto?.gastos?.ejecutado || 0,
        disponible: data.por_tipo_presupuesto?.gastos?.disponible ?? ((data.por_tipo_presupuesto?.gastos?.presupuesto || 0) - (data.por_tipo_presupuesto?.gastos?.ejecutado || 0)),
        cantidad: data.por_tipo_presupuesto?.gastos?.rubros || 0
      },
      balance: {
        inicial: data.resumen_financiero?.presupuesto_inicial || 0,
        actual: data.resumen_financiero?.presupuesto_actual || 0,
        disponible: data.resumen_financiero?.disponible || 0
      },
      equilibrio: {
        total_ingresos: data.equilibrio_presupuestal?.total_ingresos || 0,
        total_gastos: data.equilibrio_presupuestal?.total_gastos || 0,
        diferencia: data.equilibrio_presupuestal?.diferencia || 0,
        estado_equilibrio: data.equilibrio_presupuestal?.estado_equilibrio || 'equilibrado',
        porcentaje_diferencia: data.equilibrio_presupuestal?.porcentaje_diferencia || 0
      }
    }
  },

  /**
   * Obtiene la estructura en árbol de rubros
   */
  async obtenerArbolRubros(tipoPresupuesto?: TipoPresupuesto): Promise<{
    rubros: RubroPresupuestal[]
    total: number
    tipo_presupuesto?: string
    empresa: {
      id: string
      nombre: string
      tipo: string
    }
  }> {
    const params: Record<string, string> = {}
    if (tipoPresupuesto) {
      params.tipo_presupuesto = tipoPresupuesto
    }

    const response = await api.get('presupuestal/rubros/arbol/', {
      params
    })
    return response.data
  },

  /**
   * Actualiza múltiples rubros por código con datos del catálogo
   * Usado para asignar nombres reales del catálogo a rubros padre
   */
  async actualizarRubrosPorCodigo(actualizaciones: Array<{
    codigo: string
    tipoPresupuesto: TipoPresupuesto
    datosActualizacion: Record<string, unknown>
  }>): Promise<{
    success: boolean
    rubros_actualizados: number
    errores?: string[]
  }> {
    const response = await api.post('presupuestal/rubros/actualizar-por-codigo/', {
      actualizaciones
    })
    return response.data
  },

  /**
   * Inicializa los rubros base (1. Ingresos, 2. Gastos) para la empresa
   */
  async inicializarRubrosBase(): Promise<{
    message: string
    rubros_base: RubroPresupuestal[]
    empresa: Record<string, unknown>
    nuevos_rubros_creados: number
  }> {
    const response = await api.post('presupuestal/rubros/inicializar-base/')
    return response.data
  },

  /**
   * Elimina un rubro específico del presupuesto
   */
  async eliminarRubro(rubroId: string | number, tipoPresupuesto?: TipoPresupuesto): Promise<{
    message: string
    rubro_eliminado: RubroPresupuestal
  }> {
    const response = await api.delete(`/presupuestal/rubros/${rubroId}/`, {
      params: tipoPresupuesto ? { tipo_presupuesto: tipoPresupuesto } : {}
    })
    return response.data
  },

  /**
   * Exporta rubros a Excel con formato de plantilla de importación
   * Descarga un archivo CSV que puede ser modificado y reimportado
   */
  async exportarRubrosExcel(tipoPresupuesto: TipoPresupuesto, vigencia: number): Promise<void> {
    logger.debug('🚀 Iniciando exportación de rubros...')
    logger.debug('📋 Parámetros:', { tipoPresupuesto, vigencia })

    try {
      const response = await api.get('presupuestal/rubros/exportar-excel/', {
        params: {
          tipo_presupuesto: tipoPresupuesto,
          vigencia
        },
        responseType: 'blob' // Importante para descargar archivos
      })

      logger.debug('✅ Respuesta recibida:', {
        status: response.status,
        contentType: response.headers['content-type'],
        size: response.data.size
      })

      // Crear un enlace temporal para descargar el archivo
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `rubros_${tipoPresupuesto.toLowerCase()}_${vigencia}.csv`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      logger.debug('✅ Archivo descargado exitosamente')
    } catch (error) {
      logger.error('❌ Error en exportación:', error)
      throw error
    }
  },

  async exportarPresupuestoExcel(vigencia: number): Promise<void> {
    const response = await api.get('presupuestal/rubros/exportar-presupuesto-excel/', {
      params: { vigencia },
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(new Blob([response.data],
      { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }))
    const link = document.createElement('a')
    link.href = url
    const filename = response.headers['content-disposition']?.match(/filename="([^"]+)"/)?.[1]
      ?? `presupuesto_${vigencia}.xlsx`
    link.setAttribute('download', filename)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },

  async generarResolucionPDF(params: {
    vigencia: number
    numero_resolucion: string
    fecha: string
    acuerdo_referencia?: string
    firmante_nombre?: string
    firmante_cargo?: string
  }): Promise<void> {
    const response = await api.get('presupuestal/rubros/generar-resolucion/', {
      params,
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }))
    const link = document.createElement('a')
    link.href = url
    const tipo = response.headers['content-disposition']?.match(/filename="([^"]+)"/)?.[1]
      ?? `resolucion_${params.numero_resolucion}_${params.vigencia}.pdf`
    link.setAttribute('download', tipo)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },

  /**
   * Recalcula los campos presupuesto_actual y disponible basándose en modificaciones ejecutadas
   * Útil para corregir discrepancias en los saldos presupuestales
   * @param params - Parámetros opcionales para filtrar rubros a recalcular
   * @returns Información del recálculo realizado
   */
  async recalcularSaldos(params?: {
    empresaId?: number
    vigencia?: number
    rubroId?: number
    tipoPresupuesto?: TipoPresupuesto
  }): Promise<{
    success: boolean
    mensaje: string
    data: {
      rubros_procesados: number
      rubros_corregidos: number
      rubros_sin_cambios: number
      total_diferencia_actual: number
      total_diferencia_disponible: number
      rubros_detalle: Array<{
        rubro_id: number
        codigo: string
        nombre: string
        presupuesto_actual_anterior: number
        presupuesto_actual_nuevo: number
        disponible_anterior: number
        disponible_nuevo: number
        diferencia_actual: number
        diferencia_disponible: number
      }>
    }
  }> {
    const payload: Record<string, number | string> = {}

    if (params?.empresaId) payload.empresa_id = params.empresaId
    if (params?.vigencia) payload.vigencia = params.vigencia
    if (params?.rubroId) payload.rubro_id = params.rubroId
    if (params?.tipoPresupuesto) payload.tipo_presupuesto = params.tipoPresupuesto

    const response = await api.post('presupuestal/rubros/recalcular-saldos/', payload)
    return response.data
  },

  /**
   * Obtiene el saldo disponible de un rubro específico
   * @param rubroId - ID del rubro
   * @param vigencia - Año fiscal
   * @returns Información detallada del saldo del rubro
   */
  async obtenerSaldoRubro(rubroId: number, vigencia: number): Promise<{
    rubro_id: number
    codigo_completo: string
    nombre_cuenta: string
    saldo_disponible: number
    monto_aplazado_vigente: number
    saldo_disponible_real: number
    presupuesto_actual: number
    ejecutado: number
    saldo_comprometido?: number
    saldo_ejecutado?: number
    vigencia_fiscal: number
  }> {
    const response = await api.get(`presupuestal/rubros/${rubroId}/saldo/`, {
      params: { vigencia }
    })
    return response.data
  },

  /**
   * Obtiene la jerarquía completa de nombres para una lista de códigos
   * Consulta el catálogo oficial para obtener todos los nombres de padres
   * @param codigos - Lista de códigos presupuestales
   * @param tipoPresupuesto - Tipo de presupuesto (INGRESO o GASTO)
   * @returns Mapa de código -> nombre_cuenta
   */
  async obtenerJerarquiaCatalogo(
    codigos: string[],
    tipoPresupuesto: 'INGRESO' | 'GASTO' = 'GASTO'
  ): Promise<Record<string, string>> {
    try {
      const response = await api.post('presupuestal/rubros/obtener-jerarquia/', {
        codigos,
        tipo_presupuesto: tipoPresupuesto
      })
      return response.data.jerarquia || {}
    } catch (error) {
      logger.error('Error al obtener jerarquía del catálogo:', error)
      return {}
    }
  },

  /**
   * Actualiza en lote las homologaciones contables de los rubros.
   * @param mapeos - Lista de mapeos con rubro_id y códigos contables
   */
  async homologarLote(mapeos: Array<{
    rubro_id: number
    contabilidad_1?: string
    contabilidad_2?: string
    contraloria?: string
  }>): Promise<{
    success: boolean
    message: string
    detalles: {
      actualizados: number
      errores: string[]
    }
  }> {
    const response = await api.post('presupuestal/rubros/homologar-lote/', { mapeos })
    return response.data
  }
}

export default rubrosService
