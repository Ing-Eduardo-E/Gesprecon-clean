/**
 * Servicio para el API de Deudores
 */
import api from '@/services/api';
import type { 
  Deudor, 
  DeudorList, 
  DeudorSelect, 
  DeudorFormData,
  ImportarDeudoresResult,
  TipoDeudorType,
  EstadoDeudorType 
} from '../types';

const BASE_URL = '/deudores';

// ===== Helper para respuestas paginadas =====
interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

function extractResults<T>(response: T[] | PaginatedResponse<T>): T[] {
  if (Array.isArray(response)) {
    return response;
  }
  return response.results || [];
}

// ===== CRUD =====

export interface GetDeudoresParams {
  page?: number;
  page_size?: number;
  search?: string;
  tipo_deudor?: TipoDeudorType;
  estado?: EstadoDeudorType;
  ordering?: string;
}

export async function getDeudores(params?: GetDeudoresParams): Promise<PaginatedResponse<DeudorList>> {
  const response = await api.get<PaginatedResponse<DeudorList>>(BASE_URL + '/', { params });
  return response.data;
}

export async function getDeudor(id: number): Promise<Deudor> {
  const response = await api.get<Deudor>(`${BASE_URL}/${id}/`);
  return response.data;
}

export async function crearDeudor(data: DeudorFormData): Promise<Deudor> {
  const response = await api.post<Deudor>(BASE_URL + '/', data);
  return response.data;
}

export async function actualizarDeudor(id: number, data: Partial<DeudorFormData>): Promise<Deudor> {
  const response = await api.patch<Deudor>(`${BASE_URL}/${id}/`, data);
  return response.data;
}

export async function eliminarDeudor(id: number): Promise<void> {
  await api.delete(`${BASE_URL}/${id}/`);
}

// ===== SELECTOR =====

export async function getDeudoresSelect(search?: string): Promise<DeudorSelect[]> {
  const response = await api.get<DeudorSelect[]>(`${BASE_URL}/select/`, {
    params: { search }
  });
  return extractResults(response.data);
}

// ===== IMPORTACIÓN EXCEL =====

export async function importarDeudoresExcel(archivo: File): Promise<ImportarDeudoresResult> {
  const formData = new FormData();
  formData.append('archivo', archivo);
  
  const response = await api.post<ImportarDeudoresResult>(
    `${BASE_URL}/importar_excel/`,
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }
  );
  return response.data;
}

/**
 * Importar deudores desde datos ya procesados (JSON)
 * El frontend procesa el Excel y envía los datos listos
 */
export async function importarDeudoresMasivo(datos: DeudorFormData[]): Promise<ImportarDeudoresResult> {
  const response = await api.post<ImportarDeudoresResult>(
    `${BASE_URL}/importar_masivo/`,
    { deudores: datos }
  );
  return response.data;
}

export async function descargarPlantillaDeudores(): Promise<Blob> {
  const response = await api.get(`${BASE_URL}/plantilla_excel/`, {
    responseType: 'blob',
  });
  return response.data;
}

// ===== Export default =====

export const deudorService = {
  getDeudores,
  getDeudor,
  crearDeudor,
  actualizarDeudor,
  eliminarDeudor,
  getDeudoresSelect,
  importarDeudoresExcel,
  importarDeudoresMasivo,
  descargarPlantillaDeudores,
};

export default deudorService;
