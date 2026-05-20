/**
 * Servicio API para Prorrateo de Centros de Costos (EICE)
 * Endpoint: /nomina/prorrateo-cc/
 */
import api from '../../../services/api';

export interface ProrrateoCCData {
  id?: number;
  empresa?: number;
  porcentaje_acueducto: number;
  porcentaje_alcantarillado: number;
  porcentaje_aseo: number;
  porcentaje_administrativo: number;
  observaciones?: string;
  total_porcentaje?: number;
  updated_at?: string;
}

export const prorrateoService = {
  /**
   * Obtener la configuración de prorrateo de la empresa actual.
   * GET /nomina/prorrateo-cc/me/
   */
  getMio: async (): Promise<ProrrateoCCData | null> => {
    const resp = await api.get('/nomina/prorrateo-cc/me/');
    return resp.data?.data ?? resp.data ?? null;
  },

  /**
   * Guardar (crear o actualizar) la configuración de prorrateo.
   * POST /nomina/prorrateo-cc/
   */
  guardar: async (data: Omit<ProrrateoCCData, 'id' | 'empresa' | 'total_porcentaje' | 'updated_at'>): Promise<ProrrateoCCData> => {
    const resp = await api.post('/nomina/prorrateo-cc/', data);
    return resp.data?.data ?? resp.data;
  },
};
