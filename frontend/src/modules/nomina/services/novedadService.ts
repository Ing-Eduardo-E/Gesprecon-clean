/**
 * Servicio de API para Novedades de Nómina
 * Sistema de Nómina para entidades públicas colombianas
 *
 * NOTA: Las URLs usan /nomina/ (api.ts ya incluye /api/ en el baseURL)
 */

import api from '@/services/api';
import type {
  Novedad,
  NovedadListItem,
  NovedadFilters,
  DeduccionFija,
  DeduccionFijaCreateData,
  Prestamo,
  PrestamoCreateData,
  Embargo,
  EmbargoCreateData,
  PaginatedResponse,
} from '../types';

// ============================================
// Servicio de Novedades
// ============================================

const NOVEDADES_URL = '/nomina/novedades';

export const novedadService = {
  /**
   * Listar novedades con paginación y filtros
   */
  listar: async (filters: NovedadFilters = {}): Promise<PaginatedResponse<NovedadListItem>> => {
    const params = new URLSearchParams();
    
    if (filters.periodo) params.append('periodo', filters.periodo.toString());
    if (filters.empleado) params.append('empleado', filters.empleado.toString());
    if (filters.tipo) params.append('tipo', filters.tipo);
    if (filters.estado) params.append('estado', filters.estado);
    if (filters.fecha_inicio) params.append('fecha_inicio', filters.fecha_inicio);
    if (filters.fecha_fin) params.append('fecha_fin', filters.fecha_fin);
    if (filters.page) params.append('page', filters.page.toString());
    if (filters.page_size) params.append('page_size', filters.page_size.toString());
    
    const response = await api.get(`${NOVEDADES_URL}/?${params}`);
    return response.data;
  },

  /**
   * Obtener detalle de una novedad
   */
  obtener: async (id: number): Promise<Novedad> => {
    const response = await api.get(`${NOVEDADES_URL}/${id}/`);
    return response.data;
  },

  /**
   * Crear nueva novedad
   * Acepta cualquier payload que coincida con el serializer del backend
   */
  crear: async (data: Record<string, unknown>): Promise<Novedad> => {
    const response = await api.post(`${NOVEDADES_URL}/`, data);
    return response.data;
  },

  /**
   * Actualizar novedad existente
   */
  actualizar: async (id: number, data: Record<string, unknown>): Promise<Novedad> => {
    const response = await api.patch(`${NOVEDADES_URL}/${id}/`, data);
    return response.data;
  },

  /**
   * Eliminar novedad
   */
  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${NOVEDADES_URL}/${id}/`);
  },

  /**
   * Aprobar novedad
   */
  aprobar: async (id: number, observaciones?: string): Promise<{ mensaje: string }> => {
    const response = await api.post(`${NOVEDADES_URL}/${id}/aprobar/`, { observaciones });
    return response.data;
  },

  /**
   * Rechazar novedad
   */
  rechazar: async (id: number, motivo: string): Promise<{ mensaje: string }> => {
    const response = await api.post(`${NOVEDADES_URL}/${id}/rechazar/`, { motivo });
    return response.data;
  },
};

// ============================================
// Servicio de Deducciones Fijas
// ============================================

const DEDUCCIONES_URL = '/nomina/deducciones-fijas';

export const deduccionFijaService = {
  /**
   * Listar deducciones fijas
   */
  listar: async (empleadoId?: number): Promise<DeduccionFija[]> => {
    const params = empleadoId ? `?empleado_id=${empleadoId}` : '';
    const response = await api.get(`${DEDUCCIONES_URL}/${params}`);
    return response.data.results || response.data;
  },

  /**
   * Obtener deducción fija
   */
  obtener: async (id: number): Promise<DeduccionFija> => {
    const response = await api.get(`${DEDUCCIONES_URL}/${id}/`);
    return response.data;
  },

  /**
   * Crear deducción fija
   */
  crear: async (data: DeduccionFijaCreateData): Promise<DeduccionFija> => {
    const response = await api.post(`${DEDUCCIONES_URL}/`, data);
    return response.data;
  },

  /**
   * Actualizar deducción fija
   */
  actualizar: async (id: number, data: Partial<DeduccionFijaCreateData>): Promise<DeduccionFija> => {
    const response = await api.patch(`${DEDUCCIONES_URL}/${id}/`, data);
    return response.data;
  },

  /**
   * Eliminar/desactivar deducción fija
   */
  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${DEDUCCIONES_URL}/${id}/`);
  },
};

// ============================================
// Servicio de Préstamos
// ============================================

const PRESTAMOS_URL = '/nomina/prestamos';

export const prestamoService = {
  /**
   * Listar préstamos
   */
  listar: async (empleadoId?: number, estado?: string): Promise<Prestamo[]> => {
    const params = new URLSearchParams();
    if (empleadoId) params.append('empleado_id', empleadoId.toString());
    if (estado) params.append('estado', estado);
    
    const response = await api.get(`${PRESTAMOS_URL}/?${params}`);
    return response.data.results || response.data;
  },

  /**
   * Obtener préstamo
   */
  obtener: async (id: number): Promise<Prestamo> => {
    const response = await api.get(`${PRESTAMOS_URL}/${id}/`);
    return response.data;
  },

  /**
   * Crear préstamo
   */
  crear: async (data: PrestamoCreateData): Promise<Prestamo> => {
    const response = await api.post(`${PRESTAMOS_URL}/`, data);
    return response.data;
  },

  /**
   * Aprobar préstamo
   */
  aprobar: async (id: number, observaciones?: string): Promise<{ mensaje: string; prestamo: Prestamo }> => {
    const response = await api.post(`${PRESTAMOS_URL}/${id}/aprobar/`, { observaciones });
    return response.data;
  },

  /**
   * Eliminar/cancelar préstamo
   */
  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${PRESTAMOS_URL}/${id}/`);
  },
};

// ============================================
// Servicio de Embargos
// ============================================

const EMBARGOS_URL = '/nomina/embargos';

export const embargoService = {
  /**
   * Listar embargos
   */
  listar: async (empleadoId?: number, estado?: string): Promise<Embargo[]> => {
    const params = new URLSearchParams();
    if (empleadoId) params.append('empleado_id', empleadoId.toString());
    if (estado) params.append('estado', estado);
    
    const response = await api.get(`${EMBARGOS_URL}/?${params}`);
    return response.data.results || response.data;
  },

  /**
   * Obtener embargo
   */
  obtener: async (id: number): Promise<Embargo> => {
    const response = await api.get(`${EMBARGOS_URL}/${id}/`);
    return response.data;
  },

  /**
   * Crear embargo
   */
  crear: async (data: EmbargoCreateData): Promise<Embargo> => {
    const response = await api.post(`${EMBARGOS_URL}/`, data);
    return response.data;
  },

  /**
   * Actualizar embargo
   */
  actualizar: async (id: number, data: Partial<EmbargoCreateData>): Promise<Embargo> => {
    const response = await api.patch(`${EMBARGOS_URL}/${id}/`, data);
    return response.data;
  },

  /**
   * Eliminar/terminar embargo
   */
  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${EMBARGOS_URL}/${id}/`);
  },
};

export default novedadService;