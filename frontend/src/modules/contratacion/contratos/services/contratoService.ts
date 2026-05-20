/**
 * Servicio API para Contratos
 * Basado en: backend/apps/contratacion/presentation/api/views/contrato_viewset.py
 */

import api from '@/services/api';
import { toISODateString } from '@/utils/dateUtils';
import type {
  Contrato,
  CrearDesdeRPData,
  CrearDesdeRPResponse,
  CrearContratoData,
  ActualizarContratoData,
  ContratosFilters,
  ContratosPaginatedResponse,
  EstadoContratoType,
} from '../types/contrato.types';
import type { DocumentoContractual } from '../../documentos/types/documento.types';

/**
 * Servicio de Contratos
 * Implementación singleton siguiendo patrón del módulo presupuestal
 */
class ContratoService {
  private baseURL = '/contratacion/contratos';

  /**
   * Transforma fechas de datos de contrato a formato ISO sin timezone
   */
  private transformFechas(data: CrearContratoData | ActualizarContratoData): CrearContratoData | ActualizarContratoData {
    const transformed = { ...data };

    // Transformar fechas a formato ISO sin timezone (YYYY-MM-DD)
    if ('fecha_suscripcion' in data && data.fecha_suscripcion) {
      transformed.fecha_suscripcion = toISODateString(data.fecha_suscripcion);
    }
    if ('fecha_inicio' in data && data.fecha_inicio) {
      transformed.fecha_inicio = toISODateString(data.fecha_inicio);
    }
    if ('fecha_terminacion' in data && data.fecha_terminacion) {
      transformed.fecha_terminacion = toISODateString(data.fecha_terminacion);
    }

    return transformed;
  }

  /**
   * Listar contratos con filtros
   */
  async list(params?: ContratosFilters): Promise<ContratosPaginatedResponse> {
    const response = await api.get<ContratosPaginatedResponse>(
      `${this.baseURL}/`,
      { params }
    );
    return response.data;
  }

  /**
   * Obtener contrato por ID
   */
  async get(id: number): Promise<Contrato> {
    const response = await api.get<Contrato>(`${this.baseURL}/${id}/`);
    return response.data;
  }

  /**
   * Crear contrato manual
   */
  async create(data: CrearContratoData): Promise<Contrato> {
    const transformedData = this.transformFechas(data);
    const response = await api.post<Contrato>(`${this.baseURL}/`, transformedData);
    return response.data;
  }

  /**
   * Actualizar contrato
   */
  async update(id: number, data: ActualizarContratoData): Promise<Contrato> {
    const transformedData = this.transformFechas(data);
    const response = await api.put<Contrato>(`${this.baseURL}/${id}/`, transformedData);
    return response.data;
  }

  /**
   * Actualización parcial
   */
  async patch(id: number, data: Partial<ActualizarContratoData>): Promise<Contrato> {
    const transformedData = this.transformFechas(data);
    const response = await api.patch<Contrato>(`${this.baseURL}/${id}/`, transformedData);
    return response.data;
  }

  /**
   * Eliminar contrato
   */
  async delete(id: number): Promise<void> {
    await api.delete(`${this.baseURL}/${id}/`);
  }

  /**
   * Crear contrato desde RP (acción custom)
   * POST /api/contratacion/contratos/crear_desde_rp/
   */
  async crearDesdeRP(data: CrearDesdeRPData): Promise<CrearDesdeRPResponse> {
    const transformedData = { ...data };

    // Transformar fechas adicionales si existen
    if (data.datos_adicionales) {
      if (data.datos_adicionales.fecha_inicio) {
        transformedData.datos_adicionales = {
          ...data.datos_adicionales,
          fecha_inicio: toISODateString(data.datos_adicionales.fecha_inicio)
        };
      }
    }

    const response = await api.post<CrearDesdeRPResponse>(
      `${this.baseURL}/crear_desde_rp/`,
      transformedData
    );
    return response.data;
  }

  /**
   * Listar documentos del contrato
   * GET /api/contratacion/contratos/{id}/documentos/
   */
  async getDocumentos(contratoId: number): Promise<DocumentoContractual[]> {
    const response = await api.get<DocumentoContractual[]>(
      `${this.baseURL}/${contratoId}/documentos/`
    );
    return response.data;
  }

  /**
   * Cambiar estado del contrato
   */
  async cambiarEstado(id: number, estado: string, observaciones?: string): Promise<Contrato> {
    return this.patch(id, { estado: estado as EstadoContratoType, observaciones });
  }

  /**
   * Obtener estadísticas del contrato
   * (para dashboard/resumen)
   */
  async getEstadisticas(id: number): Promise<{
    dias_transcurridos: number;
    dias_restantes: number;
    porcentaje_ejecucion: number;
    valor_ejecutado: string;
    saldo_por_ejecutar: string;
  }> {
    const response = await api.get(`${this.baseURL}/${id}/estadisticas/`);
    return response.data;
  }

  /**
   * Validar si se puede crear contrato desde RP
   */
  async validarRP(rpId: number): Promise<{
    valido: boolean;
    errores: string[];
    advertencias: string[];
  }> {
    const response = await api.get(`${this.baseURL}/validar_rp/`, {
      params: { rp_id: rpId },
    });
    return response.data;
  }
}

// Exportar instancia singleton
export const contratoService = new ContratoService();

// Exportar clase para casos especiales
export default ContratoService;
