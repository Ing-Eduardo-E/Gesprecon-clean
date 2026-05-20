/**
 * Servicio para gestión de disponibilidades presupuestales con integración en tiempo real
 * Maneja consultas de saldos, verificación de disponibilidad y comunicación con el presupuesto
 */

import api from '@/services/api'
import { logger } from '@/utils/logger'

// Tipos para los datos de disponibilidad presupuestal
export interface SaldoDisponibilidad {
  rubro: {
    id: number
    codigo_completo: string
    nombre_cuenta: string
    presupuesto_inicial: number
    presupuesto_actual: number
    ejecutado: number
    disponible_teorico: number
  }
  compromisos: {
    cdps_vigentes: {
      cantidad: number
      valor_total: number
      detalle: Array<{
        numero_cdp: string
        valor: number
        fecha_expedicion: string
        fecha_vencimiento: string
        dias_restantes: number
        elaborado_por: string
        objeto_gasto: string
      }>
    }
    rps_vigentes: {
      cantidad: number
      valor_total: number
    }
    total_comprometido: number
  }
  saldo_actual: {
    disponible: number
    disponible_positivo: boolean
    porcentaje_disponible: number
  }
  fecha_consulta: string
}

export interface VerificacionDisponibilidad {
  verificacion: {
    valor_solicitado: number
    saldo_disponible: number
    diferencia: number
    disponible: boolean
    mensaje: string
  }
  rubro: {
    id: number
    codigo_completo: string
    nombre_cuenta: string
    presupuesto_inicial: number
    presupuesto_actual: number
    ejecutado: number
    disponible: number
  }
}

export interface RubroDisponible {
  id: number
  codigo_completo: string
  nombre_cuenta: string
  presupuesto_inicial: number
  presupuesto_actual: number
  ejecutado: number
  disponible_real: number
  cdps_vigentes: number
  valor_comprometido: number
}

export interface DashboardDisponibilidades {
  resumen: {
    presupuesto_total: number
    ejecutado_total: number
    porcentaje_ejecucion: number
    cdps_vigentes: number
    valor_cdps_vigentes: number
    total_cdps_año: number
  }
  alertas: {
    cdps_por_vencer: Array<{
      numero_cdp: string
      valor: number
      fecha_vencimiento: string
      dias_restantes: number
      rubro: string
    }>
  }
  empresa: string
  vigencia_fiscal: number
  fecha_consulta: string
}

export class DisponibilidadService {
  private static BASE_URL = 'presupuestal/disponibilidades'

  /**
   * Consulta el saldo disponible REAL de un rubro presupuestal
   * Formula: Presupuesto Inicial - CDPs Activos (ELABORADOS + EXPEDIDOS) = Saldo Disponible
   * Función reutilizable para informes y cálculos presupuestales
   */
  static async consultarSaldoDisponibleReal(rubroId: number): Promise<{
    rubro: {
      id: number
      codigo_completo: string
      nombre_cuenta: string
      presupuesto_inicial: number
      presupuesto_actual: number
      ejecutado: number
    }
    cdps_activos: {
      elaborados: {
        cantidad: number
        valor_total: number
        detalle: Array<{
          numero_cdp: string
          valor: number
          fecha_elaboracion: string
          elaborado_por: string
          objeto_gasto: string
        }>
        descripcion: string
      }
      expedidos: {
        cantidad: number
        valor_total: number
        detalle: Array<{
          numero_cdp: string
          valor: number
          fecha_expedicion: string
          fecha_vencimiento: string
          dias_restantes: number
          elaborado_por: string
          objeto_gasto: string
        }>
        descripcion: string
      }
      total_activos: number
    }
    saldo_disponible: {
      valor: number
      positivo: boolean
      porcentaje_disponible: number
      porcentaje_comprometido: number
    }
    calculo_formula: {
      presupuesto_inicial: number
      menos_cdps_elaborados: number
      menos_cdps_expedidos: number
      igual_saldo_disponible: number
      formula: string
    }
    fecha_consulta: string
  }> {
    const response = await api.get(`${this.BASE_URL}/rubro/${rubroId}/saldo-real/`)
    return response.data
  }

  /**
   * Consulta el saldo disponible de un rubro presupuestal en tiempo real (función legacy)
   */
  static async consultarSaldoRubro(rubroId: number): Promise<SaldoDisponibilidad> {
    const response = await api.get(`${this.BASE_URL}/rubro/${rubroId}/saldo/`)
    return response.data
  }

  /**
   * Verifica si existe disponibilidad suficiente para un CDP
   */
  static async verificarDisponibilidadCDP(
    rubroId: number, 
    valorSolicitado: number
  ): Promise<VerificacionDisponibilidad> {
    const response = await api.post(`${this.BASE_URL}/verificar/`, {
      rubro_id: rubroId,
      valor_solicitado: valorSolicitado
    })
    return response.data
  }

  /**
   * Obtiene lista de rubros presupuestales con disponibilidad > 0
   */
  static async obtenerRubrosDisponibles(
    tipo: 'GASTO' | 'INGRESO' = 'GASTO',
    search?: string,
    limite?: number
  ): Promise<{
    rubros: RubroDisponible[]
    total: number
    tipo_presupuesto: string
    empresa: string
    fecha_consulta: string
  }> {
    const params = new URLSearchParams()
    params.append('tipo_presupuesto', tipo)
    if (search) {
      params.append('search', search)
    }
    if (limite) {
      params.append('limite', limite.toString())
    }

    const response = await api.get(`${this.BASE_URL}/rubros-disponibles/?${params.toString()}`)
    return response.data
  }

  /**
   * Libera CDPs vencidos de manera manual
   */
  static async liberarCDPsVencidos(): Promise<{
    mensaje: string
    estadisticas: {
      cdps_procesados: number
      valor_liberado: number
      cdps_liberados: Array<{
        numero_cdp: string
        valor: number
        fecha_vencimiento: string
        rubro: string
      }>
    }
    fecha_proceso: string
  }> {
    const response = await api.post(`${this.BASE_URL}/liberar-vencidos/`)
    return response.data
  }

  /**
   * Obtiene dashboard con estadísticas de disponibilidades presupuestales.
   * @param vigencia Año fiscal. Si se omite, el backend usa la vigencia activa.
   */
  static async obtenerDashboard(vigencia?: number): Promise<DashboardDisponibilidades> {
    const params = vigencia ? `?vigencia=${vigencia}` : ''
    const response = await api.get(`${this.BASE_URL}/dashboard/${params}`)
    return response.data
  }

  /**
   * Crea un nuevo CDP con validación automática de disponibilidad
   */
  static async crearCDP(datosCDP: unknown): Promise<unknown> {
    const response = await api.post(`${this.BASE_URL}/`, datosCDP)
    return response.data
  }

  /**
   * Lista CDPs con filtros avanzados
   */
  static async listarCDPs(filtros?: {
    estado?: string
    rubro?: number
    fecha_desde?: string
    fecha_hasta?: string
  }): Promise<{
    results: unknown[]
    count: number
    next: string | null
    previous: string | null
  }> {
    const params = new URLSearchParams()
    if (filtros) {
      Object.entries(filtros).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          params.append(key, value.toString())
        }
      })
    }

    const response = await api.get(`${this.BASE_URL}/?${params.toString()}`)
    return response.data
  }

  /**
   * Obtiene detalles de un CDP específico
   */
  static async obtenerCDP(cdpId: number): Promise<unknown> {
    const response = await api.get(`${this.BASE_URL}/${cdpId}/`)
    return response.data
  }

  /**
   * Actualiza un CDP existente
   */
  static async actualizarCDP(cdpId: number, datos: unknown): Promise<unknown> {
    const response = await api.put(`${this.BASE_URL}/${cdpId}/`, datos)
    return response.data
  }

  /**
   * Certifica un CDP (cambia estado de ELABORADO a CERTIFICADO/EXPEDIDO)
   */
  static async certificarCDP(cdpId: number): Promise<unknown> {
    const response = await api.post(`${this.BASE_URL}/${cdpId}/certificar/`)
    return response.data
  }

  /**
   * Elimina un CDP (usa anulación lógica para preservar trazabilidad)
   * @deprecated Use anularCDP() para mayor claridad semántica
   */
  static async eliminarCDP(cdpId: number, motivo: string = 'Anulado desde interfaz de usuario'): Promise<void> {
    logger.warn('eliminarCDP() está deprecado. Use anularCDP() para mayor claridad.')
    await this.anularCDP(cdpId, motivo)
  }

  /**
   * Anula un CDP lógicamente
   */
  static async anularCDP(cdpId: number, motivo: string): Promise<void> {
    await api.post(`${this.BASE_URL}/${cdpId}/anular/`, {
      motivo_anulacion: motivo
    })
  }

  // Métodos de utilidad para formateo y cálculos

  /**
   * Formatea un valor monetario en pesos colombianos
   */
  static formatearMoneda(valor: number): string {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(valor)
  }

  /**
   * Calcula el porcentaje de disponibilidad de un rubro
   */
  static calcularPorcentajeDisponibilidad(
    disponible: number, 
    presupuestoTotal: number
  ): number {
    if (presupuestoTotal <= 0) return 0
    return Math.round((disponible / presupuestoTotal) * 100)
  }

  /**
   * Determina el color del indicador según el porcentaje de disponibilidad
   */
  static obtenerColorDisponibilidad(porcentaje: number): {
    color: string
    className: string
    descripcion: string
  } {
    if (porcentaje >= 70) {
      return {
        color: 'green',
        className: 'text-green-600 bg-green-100',
        descripcion: 'Disponibilidad alta'
      }
    } else if (porcentaje >= 30) {
      return {
        color: 'yellow',
        className: 'text-yellow-600 bg-yellow-100',
        descripcion: 'Disponibilidad media'
      }
    } else if (porcentaje > 0) {
      return {
        color: 'orange',
        className: 'text-orange-600 bg-orange-100',
        descripcion: 'Disponibilidad baja'
      }
    } else {
      return {
        color: 'red',
        className: 'text-red-600 bg-red-100',
        descripcion: 'Sin disponibilidad'
      }
    }
  }

  /**
   * Calcula días restantes hasta vencimiento de un CDP
   */
  static calcularDiasRestantes(fechaVencimiento: string): number {
    const hoy = new Date()
    const vencimiento = new Date(fechaVencimiento)
    const diferencia = vencimiento.getTime() - hoy.getTime()
    return Math.ceil(diferencia / (1000 * 60 * 60 * 24))
  }

  /**
   * Valida si un valor solicitado está dentro de los límites del rubro
   */
  static validarValorSolicitado(
    valorSolicitado: number,
    saldoDisponible: number
  ): {
    valido: boolean
    mensaje: string
    tipo: 'success' | 'warning' | 'error'
  } {
    if (valorSolicitado <= 0) {
      return {
        valido: false,
        mensaje: 'El valor debe ser mayor a cero',
        tipo: 'error'
      }
    }

    if (valorSolicitado > saldoDisponible) {
      const faltante = valorSolicitado - saldoDisponible
      return {
        valido: false,
        mensaje: `Disponibilidad insuficiente. Faltante: ${this.formatearMoneda(faltante)}`,
        tipo: 'error'
      }
    }

    const porcentajeUso = (valorSolicitado / saldoDisponible) * 100
    if (porcentajeUso > 80) {
      return {
        valido: true,
        mensaje: `Atención: Se utilizará ${porcentajeUso.toFixed(1)}% del saldo disponible`,
        tipo: 'warning'
      }
    }

    return {
      valido: true,
      mensaje: 'Disponibilidad suficiente',
      tipo: 'success'
    }
  }
}

export default DisponibilidadService