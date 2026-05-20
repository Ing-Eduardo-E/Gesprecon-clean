/**
 * Servicio de utilidades y acciones especiales para CDPs
 */

import api from '@/services/api'
import type { DisponibilidadPresupuestal, CambiarEstadoCDP } from '../types/cdp.types'
import { EstadoCDP } from '../types/cdp.types'
import { toISODateString } from '@/utils/dateUtils'
import type { 
  VerificarDisponibilidadResponse,
  EstadisticasCDPResponse,
  EstadisticasParams
} from './cdp.types.service'
import { cdpCrudService } from './cdp.crud.service'
import { logger } from '@/utils/logger'

/**
 * Servicio de utilidades CDP
 */
export const cdpUtilsService = {
  /**
   * Obtener el próximo número de CDP disponible para la empresa
   */
  async obtenerProximoNumeroCDP(): Promise<{
    numero_cdp: string
    secuencia: number
    empresa: string
    vigencia: number
  }> {
    try {
      const response = await api.get('presupuestal/disponibilidades/proximo-numero/')
      return response.data
    } catch (error) {
      // Si el endpoint no existe, generar número localmente
      const vigencia = new Date().getFullYear()
      const secuencia = Math.floor(Math.random() * 10000) + 1
      logger.warn('⚠️ [cdpUtilsService] Endpoint proximo-numero no disponible, generando número local')
      return {
        numero_cdp: `CDP-${vigencia}-${secuencia.toString().padStart(4, '0')}`,
        secuencia,
        empresa: 'DESCONOCIDA',
        vigencia
      }
    }
  },

  /**
   * Verificar disponibilidad presupuestal
   */
  async verificarDisponibilidad(
    rubroId: number,
    valor: number
  ): Promise<VerificarDisponibilidadResponse> {
    const response = await api.post('presupuestal/disponibilidades/verificar_disponibilidad/', {
      rubro_presupuestal_id: rubroId,
      valor_solicitado: valor,
    })
    return response.data
  },

  /**
   * Obtener estadísticas globales de CDPs desde el backend
   */
  async obtenerEstadisticas(filtros: EstadisticasParams = {}): Promise<EstadisticasCDPResponse> {
    try {
      const params = new URLSearchParams()
      if (filtros.vigencia) {
        params.append('vigencia', filtros.vigencia.toString())
      }
      
      const queryString = params.toString()
      const url = `presupuestal/disponibilidades/estadisticas/${queryString ? '?' + queryString : ''}`
      
      const response = await api.get(url)
      return response.data
    } catch (error) {
      logger.error('Error al obtener estadísticas del backend:', error)
      throw error
    }
  },

  /**
   * Expedir un CDP (cambiar estado a CERTIFICADO)
   */
  async expedirCDP(id: number): Promise<DisponibilidadPresupuestal> {
    return cdpCrudService.cambiarEstado(id, {
      estado: EstadoCDP.CERTIFICADO,
      observaciones: 'CDP expedido para ejecución presupuestal'
    })
  },

  /**
   * Expirar un CDP (cambiar estado a EXPIRADO)
   */
  async expirarCDP(id: number, observaciones?: string): Promise<DisponibilidadPresupuestal> {
    return cdpCrudService.cambiarEstado(id, {
      estado: 'EXPIRADO',
      observaciones: observaciones || 'CDP expirado por vencimiento'
    } as CambiarEstadoCDP)
  },

  /**
   * Obtener estadísticas corregidas de CDPs usando lógica robusta
   */
  async obtenerEstadisticasCorregidas(filtros: EstadisticasParams = {}): Promise<EstadisticasCDPResponse> {
    try {
      // Intentar primero obtener desde el endpoint oficial
      const estadisticas = await this.obtenerEstadisticas(filtros)
      return estadisticas
    } catch {
      // Fallback silencioso: generar estadísticas desde los CDPs obtenidos
      logger.warn('⚠️ Fallback: Calculando estadísticas localmente')
      const cdps = await cdpCrudService.listarCDPs({
        ...filtros,
        page_size: 1000 // Obtener muchos registros
      })
      
      return this.calcularEstadisticasLocales(cdps.results)
    }
  },

  /**
   * Calcular estadísticas localmente desde una lista de CDPs
   */
  calcularEstadisticasLocales(cdps: DisponibilidadPresupuestal[]): EstadisticasCDPResponse {
    const stats: EstadisticasCDPResponse = {
      total_cdps: cdps.length,
      total_valor: 0,
      por_estado: {},
      por_tipo_operacion: {}
    }
    
    cdps.forEach(cdp => {
      const valor = cdp.valor_solicitado || 0
      stats.total_valor += valor
      
      // Estadísticas por estado
      const estado = cdp.estado || 'DESCONOCIDO'
      if (!stats.por_estado[estado]) {
        stats.por_estado[estado] = { cantidad: 0, valor: 0 }
      }
      stats.por_estado[estado].cantidad++
      stats.por_estado[estado].valor += valor
      
      // Estadísticas por tipo de operación
      const tipoOperacion = cdp.tipo_operacion || 'NO_DEFINIDO'
      if (!stats.por_tipo_operacion[tipoOperacion]) {
        stats.por_tipo_operacion[tipoOperacion] = { cantidad: 0, valor: 0 }
      }
      stats.por_tipo_operacion[tipoOperacion].cantidad++
      stats.por_tipo_operacion[tipoOperacion].valor += valor
    })
    
    return stats
  },

  /**
   * Validar vigencia de CDP
   */
  validarVigenciaCDP(fechaExpedicion: string, diasVigencia: number): {
    vigente: boolean
    diasRestantes: number
    fechaVencimiento: string
  } {
    const fechaExp = new Date(fechaExpedicion)
    const fechaVenc = new Date(fechaExp)
    fechaVenc.setDate(fechaVenc.getDate() + diasVigencia)
    
    const hoy = new Date()
    const diasRestantes = Math.ceil((fechaVenc.getTime() - hoy.getTime()) / (1000 * 60 * 60 * 24))
    
    return {
      vigente: diasRestantes > 0,
      diasRestantes: Math.max(0, diasRestantes),
      fechaVencimiento: toISODateString(fechaVenc) || fechaVenc.toISOString().split('T')[0]
    }
  },

  /**
   * Formatear número de CDP
   */
  formatearNumeroCDP(numero: string | number, empresa: string = '', vigencia?: number): string {
    const numeroStr = String(numero).padStart(4, '0')
    const vigenciaStr = vigencia ? String(vigencia) : new Date().getFullYear().toString()
    const empresaStr = empresa ? empresa.substring(0, 3).toUpperCase() : 'GES'
    
    return `${empresaStr}-CDP-${numeroStr}-${vigenciaStr}`
  }
}