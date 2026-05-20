/**
 * Servicio de API para Períodos de Nómina
 * Sistema de Nómina para entidades públicas colombianas
 *
 * NOTA: Las URLs usan /nomina/ (api.ts ya incluye /api/ en el baseURL)
 */

import api from '@/services/api';
import type {
  PeriodoNomina,
  PeriodoNominaListItem,
  PeriodoNominaFilters,
  PeriodoNominaCreateData,
  ResumenPeriodo,
  NominaEmpleado,
  NominaEmpleadoListItem,
  CalcularNominaData,
  PaginatedResponse,
  DispersionBancariaResponse,
  ConfirmarPagoNominaData,
  ConfirmarPagoNominaResponse,
} from '../types';

// ============================================
// Servicio de Períodos de Nómina
// ============================================

const PERIODOS_URL = '/nomina/periodos';

export const periodoNominaService = {
  /**
   * Listar períodos con paginación y filtros
   */
  listar: async (filters: PeriodoNominaFilters = {}): Promise<PaginatedResponse<PeriodoNominaListItem>> => {
    const params = new URLSearchParams();
    
    if (filters.anio) params.append('anio', filters.anio.toString());
    if (filters.mes) params.append('mes', filters.mes.toString());
    if (filters.estado) params.append('estado', filters.estado);
    if (filters.tipo) params.append('tipo', filters.tipo);
    if (filters.page) params.append('page', filters.page.toString());
    if (filters.page_size) params.append('page_size', filters.page_size.toString());
    
    const response = await api.get(`${PERIODOS_URL}/?${params}`);
    return response.data;
  },

  /**
   * Obtener detalle de un período
   */
  obtener: async (id: number): Promise<PeriodoNomina> => {
    const response = await api.get(`${PERIODOS_URL}/${id}/`);
    return response.data;
  },

  /**
   * Crear nuevo período
   */
  crear: async (data: PeriodoNominaCreateData): Promise<PeriodoNomina> => {
    const response = await api.post(`${PERIODOS_URL}/`, data);
    return response.data;
  },

  /**
   * Actualizar período existente
   */
  actualizar: async (id: number, data: Partial<PeriodoNominaCreateData>): Promise<PeriodoNomina> => {
    const response = await api.patch(`${PERIODOS_URL}/${id}/`, data);
    return response.data;
  },

  /**
   * Eliminar período (solo si está en borrador)
   */
  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${PERIODOS_URL}/${id}/`);
  },

  /**
   * Calcular nómina del período
   */
  calcular: async (id: number, data: CalcularNominaData = {}): Promise<{ mensaje: string; empleados_calculados: number }> => {
    const response = await api.post(`${PERIODOS_URL}/${id}/calcular/`, data);
    return response.data;
  },

  /**
   * Alias de compatibilidad para calcular (liquidar = calcular)
   */
  liquidar: async (id: number, data: CalcularNominaData = {}): Promise<{ mensaje: string; empleados_calculados: number }> => {
    const response = await api.post(`${PERIODOS_URL}/${id}/calcular/`, data);
    return response.data;
  },

  /**
   * Aprobar nómina del período
   */
  aprobar: async (
    id: number,
    data?: {
      notas?: string;
      fecha_expedicion_op_pp?: string;
      planilla_pago_diferido?: boolean;
      fecha_pago_planilla?: string;
    },
  ): Promise<{ mensaje: string; planilla_pago_diferido?: boolean }> => {
    const response = await api.post(`${PERIODOS_URL}/${id}/aprobar/`, data ?? {});
    return response.data;
  },

  /**
   * Registrar pago efectivo de planilla PILA cuando fue diferida
   */
  pagarPlanilla: async (
    id: number,
    data: { fecha_pago: string; numero_planilla?: string; observaciones?: string },
  ): Promise<{ mensaje: string; comprobante_pila: number; fecha_pago: string }> => {
    const response = await api.post(`${PERIODOS_URL}/${id}/pagar-planilla/`, data);
    return response.data;
  },

  /**
   * Cerrar período
   */
  cerrar: async (id: number, notas?: string): Promise<{ mensaje: string }> => {
    const response = await api.post(`${PERIODOS_URL}/${id}/cerrar/`, { notas });
    return response.data;
  },

  /**
   * Reabrir período cerrado
   */
  reabrir: async (id: number, motivo: string): Promise<{ mensaje: string }> => {
    const response = await api.post(`${PERIODOS_URL}/${id}/reabrir/`, { motivo });
    return response.data;
  },

  /**
   * Obtener resumen del período
   */
  obtenerResumen: async (id: number): Promise<ResumenPeriodo> => {
    const response = await api.get(`${PERIODOS_URL}/${id}/resumen/`);
    return response.data;
  },

  /**
   * Obtener nóminas del período
   */
  obtenerNominas: async (id: number): Promise<NominaEmpleadoListItem[]> => {
    const response = await api.get(`${PERIODOS_URL}/${id}/nominas/`);
    return response.data;
  },

  /**
   * Obtener dispersión bancaria del período (JSON)
   */
  dispersionBancaria: async (id: number): Promise<DispersionBancariaResponse> => {
    const response = await api.get(`${PERIODOS_URL}/${id}/dispersion-bancaria/`);
    return response.data;
  },

  /**
   * Descargar CSV de dispersión bancaria
   */
  descargarDispersionCSV: (id: number): void => {
    // Construimos la URL manualmente para redirigir con descarga directa
    const baseURL = api.defaults.baseURL || '';
    window.open(`${baseURL}${PERIODOS_URL}/${id}/dispersion-bancaria/?formato=csv`, '_blank');
  },

  /**
   * Confirmar pago de la nómina del período (tesorero)
   */
  confirmarPago: async (id: number, data: ConfirmarPagoNominaData = {}): Promise<ConfirmarPagoNominaResponse> => {
    const response = await api.post(`${PERIODOS_URL}/${id}/confirmar-pago/`, data);
    return response.data;
  },

  /**
   * Obtener datos del comprobante de egreso para impresión
   */
  comprobanteEgreso: async (id: number, modo: 'nomina' | 'consolidado' = 'nomina') => {
    const response = await api.get(`${PERIODOS_URL}/${id}/comprobante-egreso/`, {
      params: { modo },
    });
    return response.data;
  },
};

// ============================================
// Servicio de Nómina por Empleado
// ============================================

const NOMINAS_URL = '/nomina/nominas-empleados';

export const nominaEmpleadoService = {
  /**
   * Listar nóminas de empleados
   */
  listar: async (periodoId: number): Promise<NominaEmpleadoListItem[]> => {
    const response = await api.get(`${NOMINAS_URL}/?periodo_id=${periodoId}`);
    return response.data.results || response.data;
  },

  /**
   * Obtener detalle de nómina de un empleado
   */
  obtener: async (id: number): Promise<NominaEmpleado> => {
    const response = await api.get(`${NOMINAS_URL}/${id}/`);
    return response.data;
  },

  /**
   * Descargar desprendible de pago en PDF
   */
  descargarDesprendible: async (id: number): Promise<Blob> => {
    const response = await api.get(`${NOMINAS_URL}/${id}/desprendible/`, {
      responseType: 'blob',
    });
    return response.data;
  },
};

export default periodoNominaService;