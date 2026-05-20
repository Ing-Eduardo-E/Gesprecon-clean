/**
 * Servicio para gestión de rubros presupuestales de gastos
 * Se conecta directamente con la tabla de rubros presupuestales de la entidad
 */

import api from '@/services/api'
import type { RubroPresupuestal } from '../types/cdp.types'
import { logger } from '@/utils/logger'

export interface RubroPresupuestalResponse {
  id: number
  empresa: number
  empresa_nombre: string
  catalogo_base_codigo?: string
  catalogo_base_nombre?: string
  padre?: number
  codigo_completo: string
  nivel: number
  tipo: string
  tipo_display: string
  nombre_cuenta: string
  definicion?: string
  soporte_legal?: string
  tipo_presupuesto: 'INGRESO' | 'GASTO'
  tipo_presupuesto_display: string
  codigo_cuipo?: string
  centro_costos?: string
  presupuesto_inicial?: number
  presupuesto_actual: number
  ejecutado: number
  disponible: number
  activo: boolean
  es_cuenta_final: boolean
  created_at: string
  updated_at: string
  created_by: string
}

export interface RubrosPresupuestalesListResponse {
  count: number
  next: string | null
  previous: string | null
  results: RubroPresupuestalResponse[]
}

export class RubrosPresupuestalesService {
  private static readonly BASE_URL = 'presupuestal/rubros'

  /**
   * Obtiene todos los rubros presupuestales de la entidad
   * @param tipoPresupuesto - 'GASTO' | 'INGRESO' (default: 'GASTO' para compatibilidad)
   * Filtra por tipo_presupuesto y tipo = 'C' para mostrar todas las cuentas
   */
  static async obtenerRubrosGastos(params?: {
    search?: string
    page?: number
    page_size?: number
    nivel?: number
    es_cuenta_final?: boolean
    tipo_presupuesto?: 'INGRESO' | 'GASTO' // ✅ NUEVO: Soporte para INGRESO
  }): Promise<RubrosPresupuestalesListResponse> {
    const searchParams = new URLSearchParams()
    
    // Filtros dinámicos - Soporta GASTO e INGRESO
    const tipoPresupuesto = params?.tipo_presupuesto || 'GASTO' // Default: GASTO para compatibilidad
    searchParams.append('tipo_presupuesto', tipoPresupuesto)
    searchParams.append('tipo', 'C') // Solo cuentas tipo C
    searchParams.append('activo', 'true')
    
    // ✅ NUEVO: Si es INGRESO, filtrar solo aprobados
    if (tipoPresupuesto === 'INGRESO') {
      searchParams.append('presupuesto_aprobado', 'true')
    }
    
    // No filtrar por es_cuenta_final para mostrar todas las cuentas tipo C
    // El usuario puede navegar por toda la estructura
    
    // Parámetros opcionales
    if (params?.search) {
      searchParams.append('search', params.search)
    }
    if (params?.page) {
      searchParams.append('page', params.page.toString())
    }
    if (params?.page_size) {
      searchParams.append('page_size', params.page_size.toString())
    }
    if (params?.nivel) {
      searchParams.append('nivel', params.nivel.toString())
    }
    if (params?.es_cuenta_final !== undefined) {
      searchParams.append('es_cuenta_final', params.es_cuenta_final.toString())
    }

    const response = await api.get(`${this.BASE_URL}/?${searchParams.toString()}`)
    
    // 🔍 DEBUG: Ver qué devuelve realmente el backend
    logger.debug('🔍 Respuesta cruda del API:', response)
    logger.debug('🔍 response.data:', response.data)
    logger.debug('🔍 Tipo de response.data:', typeof response.data)
    
    // El backend puede devolver formato paginado {count, results} o directamente un array
    if (Array.isArray(response.data)) {
      // Formato directo: [rubro1, rubro2, ...]
      return {
        count: response.data.length,
        next: null,
        previous: null,
        results: response.data
      }
    }
    
    // Formato paginado: {count, next, previous, results}
    return response.data
  }

  /**
   * Busca rubros presupuestales por código o nombre
   * @param tipoPresupuesto - 'GASTO' | 'INGRESO' (default: 'GASTO')
   * Optimizado para autocompletado en formularios
   */
  static async buscarRubrosGastos(
    query: string, 
    tipoPresupuesto: 'INGRESO' | 'GASTO' = 'GASTO'
  ): Promise<RubroPresupuestal[]> {
    if (!query || query.trim().length < 2) {
      return []
    }

    try {
      const response = await this.obtenerRubrosGastos({
        search: query.trim(),
        page_size: 20, // Limitar resultados para autocompletado
        tipo_presupuesto: tipoPresupuesto // ✅ NUEVO: Pasar tipo
      })

      // 🔍 DEBUG: Ver qué está devolviendo el backend
      logger.debug('🔍 Respuesta completa del backend:', response)
      logger.debug('🔍 ¿Tiene results?', !!response.results)
      logger.debug('🔍 Tipo de response:', typeof response)

      // Verificar si los results están disponibles
      const results = response.results || []
      
      if (!Array.isArray(results)) {
        logger.warn('⚠️ Los results no son un array:', results)
        return []
      }

      // Convertir respuesta del backend a formato del frontend
      return results.map((rubro: unknown) => {
        const r = rubro as {
          id: number
          codigo_completo: string
          nombre_cuenta: string
          tipo: string
          nivel: number
          presupuesto_inicial?: number | null
          presupuesto_actual: number
          ejecutado: number
          disponible: number
          tipo_presupuesto: 'INGRESO' | 'GASTO'
          es_cuenta_final: boolean
          activo: boolean
        }
        return {
          id: r.id,
          codigo_completo: r.codigo_completo,
          nombre_cuenta: r.nombre_cuenta,
          tipo: r.tipo,
          nivel: r.nivel,
          presupuesto_inicial: r.presupuesto_inicial ?? undefined, // Manejar null/undefined
          presupuesto_actual: r.presupuesto_actual,
          ejecutado: r.ejecutado,
          disponible: r.disponible,
          tipo_presupuesto: r.tipo_presupuesto,
          es_cuenta_final: r.es_cuenta_final,
          activo: r.activo
        }
      })
    } catch (error) {
      logger.error('Error buscando rubros presupuestales:', error)
      return []
    }
  }

  /**
   * Obtiene un rubro presupuestal específico por ID
   */
  static async obtenerRubroById(id: number): Promise<RubroPresupuestal | null> {
    try {
      const response = await api.get(`${this.BASE_URL}/${id}/`)
      const rubro = response.data
      
      return {
        id: rubro.id,
        codigo_completo: rubro.codigo_completo,
        nombre_cuenta: rubro.nombre_cuenta,
        tipo: rubro.tipo,
        nivel: rubro.nivel,
        presupuesto_inicial: rubro.presupuesto_inicial ?? undefined,
        presupuesto_actual: rubro.presupuesto_actual,
        ejecutado: rubro.ejecutado,
        disponible: rubro.disponible,
        tipo_presupuesto: rubro.tipo_presupuesto,
        es_cuenta_final: rubro.es_cuenta_final,
        activo: rubro.activo
      }
    } catch (error) {
      logger.error('Error obteniendo rubro presupuestal:', error)
      return null
    }
  }

  /**
   * Obtiene rubros con saldo disponible mayor a cero
   * Útil para validar disponibilidad presupuestal
   */
  static async obtenerRubrosConSaldo(saldoMinimo: number = 0): Promise<RubroPresupuestal[]> {
    try {
      const response = await this.obtenerRubrosGastos({
        page_size: 100, // Obtener más resultados para rubros con saldo
        es_cuenta_final: true // Para rubros con saldo, preferir cuentas finales
      })

      // Filtrar rubros con saldo disponible
      return response.results
        .filter(rubro => rubro.disponible > saldoMinimo)
        .map(rubro => ({
          id: rubro.id,
          codigo_completo: rubro.codigo_completo,
          nombre_cuenta: rubro.nombre_cuenta,
          tipo: rubro.tipo,
          nivel: rubro.nivel,
          presupuesto_inicial: rubro.presupuesto_inicial ?? undefined,
          presupuesto_actual: rubro.presupuesto_actual,
          ejecutado: rubro.ejecutado,
          disponible: rubro.disponible,
          tipo_presupuesto: rubro.tipo_presupuesto,
          es_cuenta_final: rubro.es_cuenta_final,
          activo: rubro.activo
        }))
    } catch (error) {
      logger.error('Error obteniendo rubros con saldo:', error)
      return []
    }
  }

  /**
   * Formatea el valor monetario para mostrar en UI
   */
  static formatearValor(valor: number): string {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2
    }).format(valor)
  }

  /**
   * Obtiene TODAS las cuentas tipo C para el selector inicial
   * @param tipoPresupuesto - 'GASTO' | 'INGRESO' (default: 'GASTO')
   * Se muestra cuando se abre el selector sin búsqueda
   * ✅ INCLUYE todas las cuentas independientemente de su disponibilidad
   */
  static async obtenerTodasLasCuentasC(
    tipoPresupuesto: 'INGRESO' | 'GASTO' = 'GASTO'
  ): Promise<RubroPresupuestal[]> {
    try {
      // 🔥 Cargar TODAS las cuentas tipo C sin límite de paginación
      const response = await this.obtenerRubrosGastos({
        page_size: 1000, // Aumentar límite para asegurar que se cargan todas
        tipo_presupuesto: tipoPresupuesto // ✅ NUEVO: Filtrar por tipo
      })

      logger.debug(`📊 Cuentas tipo C ${tipoPresupuesto} cargadas: ${response.results.length}`)
      logger.debug(`📊 Total disponible según API: ${response.count}`)

      // Si hay más cuentas disponibles que las que se cargaron, hacer llamadas adicionales
      let todasLasCuentas = [...response.results]
      
      if (response.count > response.results.length && response.next) {
        logger.debug('🔄 Cargando páginas adicionales de cuentas tipo C...')
        let nextUrl: string | null = response.next
        let page = 2
        
        while (nextUrl && page <= 10) { // Límite de seguridad de 10 páginas
          try {
            const nextResponse = await this.obtenerRubrosGastos({
              page,
              page_size: 1000,
              tipo_presupuesto: tipoPresupuesto // ✅ NUEVO: Mantener filtro en paginación
            })
            todasLasCuentas = [...todasLasCuentas, ...nextResponse.results]
            nextUrl = nextResponse.next || null
            page++
            logger.debug(`📊 Página ${page-1} cargada: +${nextResponse.results.length} cuentas`)
          } catch (err) {
            logger.warn(`⚠️ Error cargando página ${page}:`, err)
            break
          }
        }
      }

      const cuentasFormateadas = todasLasCuentas.map(rubro => ({
        id: rubro.id,
        codigo_completo: rubro.codigo_completo,
        nombre_cuenta: rubro.nombre_cuenta,
        tipo: rubro.tipo,
        nivel: rubro.nivel,
        presupuesto_inicial: rubro.presupuesto_inicial ?? undefined,
        presupuesto_actual: rubro.presupuesto_actual,
        ejecutado: rubro.ejecutado,
        disponible: rubro.disponible,
        tipo_presupuesto: rubro.tipo_presupuesto,
        es_cuenta_final: rubro.es_cuenta_final,
        activo: rubro.activo
      }))

      logger.debug(`✅ Total cuentas tipo C disponibles en selector: ${cuentasFormateadas.length}`)
      
      // 📊 Estadísticas de disponibilidad para debug
      const conSaldo = cuentasFormateadas.filter(c => c.disponible > 0).length
      const sinSaldo = cuentasFormateadas.filter(c => c.disponible === 0).length
      const saldoNegativo = cuentasFormateadas.filter(c => c.disponible < 0).length
      
      logger.debug(`📈 Cuentas con saldo > 0: ${conSaldo}`)
      logger.debug(`⚪ Cuentas con saldo = 0: ${sinSaldo}`)
      logger.debug(`📉 Cuentas con saldo < 0: ${saldoNegativo}`)

      return cuentasFormateadas
    } catch (error) {
      logger.error('❌ Error obteniendo todas las cuentas C:', error)
      return []
    }
  }

  /**
   * Formatea el texto de un rubro para mostrar en select/autocomplete
   */
  static formatearTextoRubro(rubro: RubroPresupuestal, mostrarSaldo: boolean = false): string {
    const textoBase = `${rubro.codigo_completo} - ${rubro.nombre_cuenta}`
    
    if (mostrarSaldo) {
      const saldoFormateado = this.formatearValor(rubro.disponible)
      return `${textoBase} (Disponible: ${saldoFormateado})`
    }
    
    return textoBase
  }
}
