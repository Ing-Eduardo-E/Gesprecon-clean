/**
 * Servicio de API para Empleados de Nómina
 * Sistema de Nómina para entidades públicas colombianas
 *
 * NOTA: Las URLs usan /nomina/empleados (api.ts ya incluye /api/ en el baseURL)
 */

import api from '../../../services/api';
import type {
  Empleado,
  EmpleadoListItem,
  EmpleadoFilters,
  EmpleadoCreateData,
  CambioSalarioData,
  CambioCargoData,
  RetiroEmpleadoData,
  HistoricoSalario,
  HistoricoCargo,
  PaginatedResponse,
} from '../types';

const BASE_URL = '/nomina/empleados';

export const empleadoService = {
  /**
   * Listar empleados con paginación y filtros
   */
  listar: async (filters: EmpleadoFilters = {}): Promise<PaginatedResponse<EmpleadoListItem>> => {
    const params = new URLSearchParams();
    
    if (filters.estado) params.append('estado', filters.estado);
    if (filters.dependencia) params.append('dependencia', filters.dependencia);
    if (filters.cargo) params.append('cargo', filters.cargo);
    if (filters.search) params.append('search', filters.search);
    if (filters.page) params.append('page', filters.page.toString());
    if (filters.page_size) params.append('page_size', filters.page_size.toString());
    if (filters.periodo_desde) params.append('periodo_desde', filters.periodo_desde);
    if (filters.periodo_hasta) params.append('periodo_hasta', filters.periodo_hasta);
    
    const response = await api.get(`${BASE_URL}/?${params}`);
    return response.data;
  },

  /**
   * Obtener detalle de un empleado
   */
  obtener: async (id: number): Promise<Empleado> => {
    const response = await api.get(`${BASE_URL}/${id}/`);
    return response.data;
  },

  /**
   * Crear nuevo empleado
   */
  crear: async (data: EmpleadoCreateData): Promise<Empleado> => {
    const response = await api.post(`${BASE_URL}/`, data);
    return response.data;
  },

  /**
   * Actualizar empleado existente
   */
  actualizar: async (id: number, data: Partial<EmpleadoCreateData>): Promise<Empleado> => {
    const response = await api.patch(`${BASE_URL}/${id}/`, data);
    return response.data;
  },

  /**
   * Eliminar empleado
   */
  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${BASE_URL}/${id}/`);
  },

  /**
   * Cambiar salario de un empleado
   */
  cambiarSalario: async (id: number, data: CambioSalarioData): Promise<{ mensaje: string; historico: HistoricoSalario }> => {
    const response = await api.post(`${BASE_URL}/${id}/cambiar_salario/`, data);
    return response.data;
  },

  /**
   * Cambiar cargo de un empleado
   */
  cambiarCargo: async (id: number, data: CambioCargoData): Promise<{ mensaje: string; historico: HistoricoCargo }> => {
    const response = await api.post(`${BASE_URL}/${id}/cambiar_cargo/`, data);
    return response.data;
  },

  /**
   * Retirar empleado
   */
  retirar: async (id: number, data: RetiroEmpleadoData): Promise<{ mensaje: string }> => {
    const response = await api.post(`${BASE_URL}/${id}/retirar/`, data);
    return response.data;
  },

  /**
   * Reactivar empleado retirado
   */
  reactivar: async (id: number, data: { fecha_reactivacion: string; motivo?: string }): Promise<{ mensaje: string }> => {
    const response = await api.post(`${BASE_URL}/${id}/reactivar/`, data);
    return response.data;
  },

  /**
   * Obtener histórico de salarios
   */
  obtenerHistoricoSalarios: async (id: number): Promise<HistoricoSalario[]> => {
    const response = await api.get(`${BASE_URL}/${id}/historico_salarios/`);
    return response.data;
  },

  /**
   * Obtener histórico de cargos
   */
  obtenerHistoricoCargos: async (id: number): Promise<HistoricoCargo[]> => {
    const response = await api.get(`${BASE_URL}/${id}/historico_cargos/`);
    return response.data;
  },
};

export default empleadoService;