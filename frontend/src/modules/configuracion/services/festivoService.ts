import api from '../../../services/api';
import type {
  FestivoNacional,
  FestivoEmpresa,
  FestivoEmpresaCreate,
  FestivoEmpresaUpdate,
  FestivosNacionalesResponse,
  InfoFecha,
  CalcularDiasRequest,
  CalcularDiasResponse,
  ContarDiasRequest,
  ContarDiasResponse,
  CalendarioMes,
} from '../types/festivo.types';

const BASE_URL = 'configuracion/festivos';

/**
 * Servicio para gestión de festivos y días hábiles
 *
 * Proporciona métodos para:
 * - Consultar festivos nacionales (calculados automáticamente)
 * - Gestión de festivos personalizados por empresa
 * - Validación de fechas
 * - Cálculo de días hábiles
 * - Generación de calendarios
 */
export const festivoService = {
  // ==========================================
  // FESTIVOS NACIONALES
  // ==========================================

  /**
   * Obtiene los festivos nacionales de Colombia para un año
   * @param año - Año para consultar (opcional, usa el actual si no se especifica)
   */
  getFestivosNacionales: async (año?: number): Promise<FestivosNacionalesResponse> => {
    const params = año ? { año } : {};
    const response = await api.get<FestivosNacionalesResponse>(`${BASE_URL}/nacionales/`, { params });
    return response.data;
  },

  /**
   * Obtiene todos los festivos (nacionales + empresa) para un año
   * @param año - Año para consultar (opcional, usa el actual si no se especifica)
   */
  getTodosFestivos: async (año?: number): Promise<FestivosNacionalesResponse> => {
    const params = año ? { año } : {};
    const response = await api.get<FestivosNacionalesResponse>(`${BASE_URL}/todos/`, { params });
    return response.data;
  },

  // ==========================================
  // FESTIVOS DE EMPRESA (CRUD)
  // ==========================================

  /**
   * Lista los festivos personalizados de la empresa
   */
  getFestivosEmpresa: async (): Promise<FestivoEmpresa[]> => {
    const response = await api.get<FestivoEmpresa[]>(`${BASE_URL}/`);
    return response.data;
  },

  /**
   * Obtiene un festivo de empresa por ID
   */
  getFestivoEmpresa: async (id: number): Promise<FestivoEmpresa> => {
    const response = await api.get<FestivoEmpresa>(`${BASE_URL}/${id}/`);
    return response.data;
  },

  /**
   * Crea un nuevo festivo de empresa
   */
  createFestivoEmpresa: async (data: FestivoEmpresaCreate): Promise<FestivoEmpresa> => {
    const response = await api.post<FestivoEmpresa>(`${BASE_URL}/`, data);
    return response.data;
  },

  /**
   * Actualiza un festivo de empresa
   */
  updateFestivoEmpresa: async (
    id: number,
    data: FestivoEmpresaUpdate
  ): Promise<FestivoEmpresa> => {
    const response = await api.patch<FestivoEmpresa>(`${BASE_URL}/${id}/`, data);
    return response.data;
  },

  /**
   * Elimina un festivo de empresa
   */
  deleteFestivoEmpresa: async (id: number): Promise<void> => {
    await api.delete(`${BASE_URL}/${id}/`);
  },

  // ==========================================
  // VALIDACIÓN Y CÁLCULOS
  // ==========================================

  /**
   * Valida si una fecha es día hábil
   * @param fecha - Fecha en formato ISO (YYYY-MM-DD)
   * @returns Información detallada de la fecha
   */
  validarFecha: async (fecha: string): Promise<InfoFecha> => {
    const response = await api.get<InfoFecha>(`${BASE_URL}/validar/`, {
      params: { fecha }
    });
    return response.data;
  },

  /**
   * Calcula la fecha resultante de agregar N días hábiles
   * @param data - Objeto con fecha_inicio y número de días
   * @returns Fecha resultante e información
   */
  calcularDiasHabiles: async (data: CalcularDiasRequest): Promise<CalcularDiasResponse> => {
    const response = await api.post<CalcularDiasResponse>(`${BASE_URL}/calcular-dias/`, data);
    return response.data;
  },

  /**
   * Cuenta los días hábiles entre dos fechas
   * @param data - Objeto con fecha_inicio y fecha_fin
   * @returns Conteo de días hábiles
   */
  contarDiasHabiles: async (data: ContarDiasRequest): Promise<ContarDiasResponse> => {
    const response = await api.post<ContarDiasResponse>(`${BASE_URL}/contar-dias/`, data);
    return response.data;
  },

  /**
   * Obtiene el calendario de un mes con información de días hábiles
   * @param año - Año del calendario
   * @param mes - Mes del calendario (1-12)
   * @returns Información completa del calendario mensual
   */
  getCalendarioMes: async (año: number, mes: number): Promise<CalendarioMes> => {
    const response = await api.get<CalendarioMes>(`${BASE_URL}/calendario/`, {
      params: { año, mes }
    });
    return response.data;
  },
};

// Exportar tipos para uso externo
export type * from '../types/festivo.types';
