/**
 * Servicio de API para Dashboard de Nómina
 * Sistema de Nómina para entidades públicas colombianas
 *
 * NOTA: Las URLs usan /nomina/ (api.ts ya incluye /api/ en el baseURL)
 */

import api from '@/services/api';

const API_BASE = '/nomina';

// ============================================================================
// Tipos
// ============================================================================

export interface DashboardStats {
  totalEmpleados: number;
  empleadosActivos: number;
  periodosActivos: number;
  periodosAprobados: number;
  nominaMesActual?: number;
  costoTotalMesActual?: number;
}

export interface PeriodoConTotales {
  id: number;
  fechaFin: string | Date;
  anio: number;
  mes: number;
  numero: number;
  totalNeto: number;
  totalDevengado: number;
  totalAportesPatronales: number;
  totalProvisiones: number;
  costoTotal: number;
  empleadosCount: number;
  estado: string;
}

export interface ContratacionMensual {
  mes: number;
  anio: number;
  cantidad: number;
}

// ============================================================================
// Servicio de Dashboard de Nómina
// ============================================================================

export const nominaDashboardService = {
  /**
   * Obtener estadísticas generales del dashboard
   * GET /api/nomina/dashboard/stats/
   */
  getStats: async (): Promise<DashboardStats> => {
    const response = await api.get(`${API_BASE}/dashboard/stats/`);
    return response.data;
  },

  /**
   * Obtener costos mensuales (últimos 6 meses)
   * GET /api/nomina/dashboard/costo-mensual/
   */
  getCostoMensual: async (): Promise<PeriodoConTotales[]> => {
    const response = await api.get(`${API_BASE}/dashboard/costo-mensual/?limit=6`);
    return response.data.results || response.data;
  },

  /**
   * Obtener contrataciones mensuales (últimos 6 meses)
   * GET /api/nomina/dashboard/contrataciones-mensual/
   */
  getContratacionesMensuales: async (): Promise<ContratacionMensual[]> => {
    const response = await api.get(`${API_BASE}/dashboard/contrataciones-mensual/?limit=6`);
    return response.data.results || response.data;
  },

  /**
   * Obtener empleados para cálculo de contrataciones
   * GET /api/nomina/empleados/
   */
  getEmpleados: async (): Promise<Record<string, unknown>[]> => {
    const response = await api.get(`${API_BASE}/empleados/?page_size=100`);
    return response.data.results || response.data;
  },

  /**
   * Obtener configuración de empresa
   * GET /api/nomina/dashboard/configuracion/
   */
  getConfiguracion: async (): Promise<Record<string, unknown>> => {
    const response = await api.get(`${API_BASE}/dashboard/configuracion/`);
    return response.data;
  },
};

export default nominaDashboardService;
