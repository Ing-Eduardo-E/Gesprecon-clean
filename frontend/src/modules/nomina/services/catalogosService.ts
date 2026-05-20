/**
 * Servicio de API para Catálogos de Nómina
 * Sistema de Nómina para entidades públicas colombianas
 *
 * NOTA: Las URLs usan /nomina/ (api.ts ya incluye /api/ en el baseURL)
 */

import api from '@/services/api';
import type {
  EPS,
  FondoPension,
  FondoCesantias,
  CajaCompensacion,
  ARL,
  BancoNomina,
  ConfiguracionNomina,
  ParametrosAnuales,
} from '../types';

const BASE_URL = '/nomina';

// ============================================
// Servicio de EPS
// ============================================

export const epsService = {
  listar: async (): Promise<EPS[]> => {
    const response = await api.get(`${BASE_URL}/catalogos/eps/`);
    return response.data.results || response.data;
  },

  obtener: async (id: number): Promise<EPS> => {
    const response = await api.get(`${BASE_URL}/catalogos/eps/${id}/`);
    return response.data;
  },

  crear: async (data: Omit<EPS, 'id'>): Promise<EPS> => {
    const response = await api.post(`${BASE_URL}/catalogos/eps/`, data);
    return response.data;
  },

  actualizar: async (id: number, data: Partial<EPS>): Promise<EPS> => {
    const response = await api.patch(`${BASE_URL}/catalogos/eps/${id}/`, data);
    return response.data;
  },

  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${BASE_URL}/catalogos/eps/${id}/`);
  },
};

// ============================================
// Servicio de Fondos de Pensión
// ============================================

export const fondoPensionService = {
  listar: async (): Promise<FondoPension[]> => {
    const response = await api.get(`${BASE_URL}/catalogos/fondos-pension/`);
    return response.data.results || response.data;
  },

  obtener: async (id: number): Promise<FondoPension> => {
    const response = await api.get(`${BASE_URL}/catalogos/fondos-pension/${id}/`);
    return response.data;
  },

  crear: async (data: Omit<FondoPension, 'id'>): Promise<FondoPension> => {
    const response = await api.post(`${BASE_URL}/catalogos/fondos-pension/`, data);
    return response.data;
  },

  actualizar: async (id: number, data: Partial<FondoPension>): Promise<FondoPension> => {
    const response = await api.patch(`${BASE_URL}/catalogos/fondos-pension/${id}/`, data);
    return response.data;
  },

  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${BASE_URL}/catalogos/fondos-pension/${id}/`);
  },
};

// ============================================
// Servicio de Fondos de Cesantías
// ============================================

export const fondoCesantiasService = {
  listar: async (): Promise<FondoCesantias[]> => {
    const response = await api.get(`${BASE_URL}/catalogos/fondos-cesantias/`);
    return response.data.results || response.data;
  },

  obtener: async (id: number): Promise<FondoCesantias> => {
    const response = await api.get(`${BASE_URL}/catalogos/fondos-cesantias/${id}/`);
    return response.data;
  },

  crear: async (data: Omit<FondoCesantias, 'id'>): Promise<FondoCesantias> => {
    const response = await api.post(`${BASE_URL}/catalogos/fondos-cesantias/`, data);
    return response.data;
  },

  actualizar: async (id: number, data: Partial<FondoCesantias>): Promise<FondoCesantias> => {
    const response = await api.patch(`${BASE_URL}/catalogos/fondos-cesantias/${id}/`, data);
    return response.data;
  },

  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${BASE_URL}/catalogos/fondos-cesantias/${id}/`);
  },
};

// ============================================
// Servicio de Cajas de Compensación
// ============================================

export const cajaCompensacionService = {
  listar: async (): Promise<CajaCompensacion[]> => {
    const response = await api.get(`${BASE_URL}/catalogos/cajas-compensacion/`);
    return response.data.results || response.data;
  },

  obtener: async (id: number): Promise<CajaCompensacion> => {
    const response = await api.get(`${BASE_URL}/catalogos/cajas-compensacion/${id}/`);
    return response.data;
  },

  crear: async (data: Omit<CajaCompensacion, 'id'>): Promise<CajaCompensacion> => {
    const response = await api.post(`${BASE_URL}/catalogos/cajas-compensacion/`, data);
    return response.data;
  },

  actualizar: async (id: number, data: Partial<CajaCompensacion>): Promise<CajaCompensacion> => {
    const response = await api.patch(`${BASE_URL}/catalogos/cajas-compensacion/${id}/`, data);
    return response.data;
  },

  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${BASE_URL}/catalogos/cajas-compensacion/${id}/`);
  },
};

// ============================================
// Servicio de ARL
// ============================================

export const arlService = {
  listar: async (): Promise<ARL[]> => {
    const response = await api.get(`${BASE_URL}/catalogos/arl/`);
    return response.data.results || response.data;
  },

  obtener: async (id: number): Promise<ARL> => {
    const response = await api.get(`${BASE_URL}/catalogos/arl/${id}/`);
    return response.data;
  },

  crear: async (data: Omit<ARL, 'id'>): Promise<ARL> => {
    const response = await api.post(`${BASE_URL}/catalogos/arl/`, data);
    return response.data;
  },

  actualizar: async (id: number, data: Partial<ARL>): Promise<ARL> => {
    const response = await api.patch(`${BASE_URL}/catalogos/arl/${id}/`, data);
    return response.data;
  },

  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${BASE_URL}/catalogos/arl/${id}/`);
  },
};

// ============================================
// Servicio de Bancos
// ============================================

export const bancoNominaService = {
  listar: async (): Promise<BancoNomina[]> => {
    const response = await api.get(`${BASE_URL}/catalogos/bancos/`);
    return response.data.results || response.data;
  },

  obtener: async (id: number): Promise<BancoNomina> => {
    const response = await api.get(`${BASE_URL}/catalogos/bancos/${id}/`);
    return response.data;
  },

  crear: async (data: Omit<BancoNomina, 'id'>): Promise<BancoNomina> => {
    const response = await api.post(`${BASE_URL}/catalogos/bancos/`, data);
    return response.data;
  },

  actualizar: async (id: number, data: Partial<BancoNomina>): Promise<BancoNomina> => {
    const response = await api.patch(`${BASE_URL}/catalogos/bancos/${id}/`, data);
    return response.data;
  },

  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${BASE_URL}/catalogos/bancos/${id}/`);
  },
};

// ============================================
// Servicio de Configuración de Nómina
// ============================================

export const configuracionNominaService = {
  obtener: async (empresaId: number): Promise<ConfiguracionNomina> => {
    const response = await api.get(`${BASE_URL}/configuracion/?empresa_id=${empresaId}`);
    const data = response.data.results || response.data;
    return Array.isArray(data) ? data[0] : data;
  },

  actualizar: async (id: number, data: Partial<ConfiguracionNomina>): Promise<ConfiguracionNomina> => {
    const response = await api.patch(`${BASE_URL}/configuracion/${id}/`, data);
    return response.data;
  },
};

// ============================================
// Servicio de Parámetros Anuales
// ============================================

export const parametrosAnualesService = {
  listar: async (): Promise<ParametrosAnuales[]> => {
    const response = await api.get(`${BASE_URL}/parametros-anuales/`);
    return response.data.results || response.data;
  },

  obtener: async (id: number): Promise<ParametrosAnuales> => {
    const response = await api.get(`${BASE_URL}/parametros-anuales/${id}/`);
    return response.data;
  },

  obtenerVigentes: async (anio?: number): Promise<ParametrosAnuales> => {
    const params = anio ? `?anio=${anio}` : '';
    const response = await api.get(`${BASE_URL}/parametros-anuales/vigentes/${params}`);
    return response.data;
  },

  crear: async (data: Omit<ParametrosAnuales, 'id' | 'created_at' | 'updated_at'>): Promise<ParametrosAnuales> => {
    const response = await api.post(`${BASE_URL}/parametros-anuales/`, data);
    return response.data;
  },

  actualizar: async (id: number, data: Partial<ParametrosAnuales>): Promise<ParametrosAnuales> => {
    const response = await api.patch(`${BASE_URL}/parametros-anuales/${id}/`, data);
    return response.data;
  },
};

// ============================================
// Exportación unificada de catálogos
// ============================================

export const catalogosService = {
  eps: epsService,
  fondoPension: fondoPensionService,
  fondoCesantias: fondoCesantiasService,
  cajaCompensacion: cajaCompensacionService,
  arl: arlService,
  banco: bancoNominaService,
  configuracion: configuracionNominaService,
  parametros: parametrosAnualesService,
};

export default catalogosService;
