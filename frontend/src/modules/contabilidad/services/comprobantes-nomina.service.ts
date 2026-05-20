/**
 * Servicio para Comprobantes de Egreso de Nómina y Pagos PILA
 */

import api from '@/services/api'
import type { PaginatedResponse } from '../types/contabilidad.types'
import type {
  ComprobanteEgresoNomina,
  ComprobantePagoPILA,
  FiltrosEgresoNomina,
  FiltrosPILA,
} from '../types/comprobantes-nomina.types'

const BASE_URL = '/contabilidad'

class ComprobantesNominaService {
  // ── Helpers ──
  private static unwrap<T>(responseData: { success?: boolean; data?: T } | T): T {
    if (responseData && typeof responseData === 'object' && 'success' in responseData && 'data' in responseData) {
      return (responseData as { data: T }).data
    }
    return responseData as T
  }

  // ── Egresos Nómina ──
  static async getEgresosNomina(
    filtros?: FiltrosEgresoNomina
  ): Promise<PaginatedResponse<ComprobanteEgresoNomina>> {
    const response = await api.get(`${BASE_URL}/egresos-nomina/`, { params: filtros })
    return this.unwrap(response.data)
  }

  static async getEgresoNomina(id: number): Promise<ComprobanteEgresoNomina> {
    const response = await api.get(`${BASE_URL}/egresos-nomina/${id}/`)
    return this.unwrap(response.data)
  }

  // ── Pagos PILA ──
  static async getPagosPILA(
    filtros?: FiltrosPILA
  ): Promise<PaginatedResponse<ComprobantePagoPILA>> {
    const response = await api.get(`${BASE_URL}/pagos-pila/`, { params: filtros })
    return this.unwrap(response.data)
  }

  static async getPagoPILA(id: number): Promise<ComprobantePagoPILA> {
    const response = await api.get(`${BASE_URL}/pagos-pila/${id}/`)
    return this.unwrap(response.data)
  }

  static async registrarPagoPILA(
    id: number,
    fecha_pago: string,
    numero_planilla?: string,
  ): Promise<ComprobantePagoPILA> {
    const payload: Record<string, string> = { estado: 'PAGADO', fecha_pago }
    if (numero_planilla) payload.numero_planilla = numero_planilla
    const response = await api.patch(`${BASE_URL}/pagos-pila/${id}/`, payload)
    return this.unwrap(response.data)
  }

  // ── Reporte por Empleado ──
  static async getEgresosPorEmpleado(params: {
    empleado_id?: number
    identificacion?: string
  }): Promise<import('../types/comprobantes-nomina.types').EgresoEmpleadoAgrupado[]> {
    const response = await api.get(`${BASE_URL}/egresos-nomina/por-empleado/`, { params })
    return this.unwrap(response.data)
  }
}

export default ComprobantesNominaService
