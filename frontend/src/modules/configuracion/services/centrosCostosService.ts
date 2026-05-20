import api from '@/services/api';
import type {
  CentroCostoCatalogoRaw,
  DistribucionResumen,
  GuardarDistribucionPayload,
  CopiarVigenciaPayload,
} from '../types/centrosCostos.types';

const BASE = '/configuracion';

export const centrosCostosService = {
  /**
   * Lista el catalogo de centros de costo.
   * Si tipo='PUBLICA' devuelve solo ADM; si tipo='EICE' devuelve todos.
   */
  getCentrosPorTipoEntidad: (tipo: 'PUBLICA' | 'EICE' = 'PUBLICA') =>
    api
      .get<CentroCostoCatalogoRaw[]>(`${BASE}/centros-costo-catalogo/por_tipo_entidad/`, {
        params: { tipo },
      })
      .then((r) => r.data),

  getAllCentros: () =>
    api
      .get<CentroCostoCatalogoRaw[]>(`${BASE}/centros-costo-catalogo/`)
      .then((r) => r.data),

  getServiciosPublicos: () =>
    api
      .get<CentroCostoCatalogoRaw[]>(`${BASE}/centros-costo-catalogo/servicios_publicos/`)
      .then((r) => r.data),

  /**
   * Obtiene la distribucion de porcentajes de servicios para una vigencia.
   * Solo aplica para EICE.
   */
  getDistribucionVigencia: (vigenciaId: number) =>
    api
      .get<DistribucionResumen>(`${BASE}/distribucion-vigencia/distribucion_vigencia/`, {
        params: { vigencia: vigenciaId },
      })
      .then((r) => r.data),

  guardarDistribucion: (payload: GuardarDistribucionPayload) =>
    api
      .post<{ message: string }>(`${BASE}/distribucion-vigencia/guardar_distribucion/`, payload)
      .then((r) => r.data),

  copiarDeVigencia: (payload: CopiarVigenciaPayload) =>
    api
      .post<{ message: string; copiadas: number }>(
        `${BASE}/distribucion-vigencia/copiar_de_vigencia/`,
        payload,
      )
      .then((r) => r.data),
};
