/**
 * Servicio para Entidades de Seguridad Social
 * Consume los endpoints de catálogos del módulo nómina
 */
import api from '@/services/api';
import {
  EPSEntity,
  AFPEntity,
  FondoCesantiasEntity,
  CajaCompensacionEntity,
  ARLEntity,
  EPSApiResponse,
  AFPApiResponse,
  FondoCesantiasApiResponse,
  CajaCompensacionApiResponse,
  ARLApiResponse,
  mapEPS,
  mapAFP,
  mapFondoCesantias,
  mapCajaCompensacion,
  mapARL,
} from '../types/entidadesSeguridadSocial.types';

const BASE = '/nomina/catalogos';

/** Normaliza la respuesta paginada o lista directa */
function unwrap<T>(data: T[] | { results: T[] }): T[] {
  return Array.isArray(data) ? data : (data?.results ?? []);
}

export const entidadesSeguridadSocialService = {
  // ── EPS ────────────────────────────────────────────────────────────────────

  /** EPS activas (todas) */
  getEPS: async (): Promise<EPSEntity[]> => {
    const { data } = await api.get(`${BASE}/eps/`);
    return unwrap<EPSApiResponse>(data).map(mapEPS);
  },

  /**
   * EPS filtradas por régimen
   * @param regimen 'CONTRIBUTIVO' | 'SUBSIDIADO'
   */
  getEPSPorRegimen: async (regimen: 'CONTRIBUTIVO' | 'SUBSIDIADO'): Promise<EPSEntity[]> => {
    const { data } = await api.get(`${BASE}/eps/`, { params: { regimen } });
    return unwrap<EPSApiResponse>(data).map(mapEPS);
  },

  /**
   * EPS con cobertura en un departamento
   * @param codigoDane código DANE del departamento (ej: '52' para Nariño)
   */
  getEPSPorDepartamento: async (codigoDane: string): Promise<EPSEntity[]> => {
    const { data } = await api.get(`${BASE}/eps/`, {
      params: { departamento: codigoDane },
    });
    return unwrap<EPSApiResponse>(data).map(mapEPS);
  },

  // ── AFP ────────────────────────────────────────────────────────────────────

  /** AFP / Fondos de Pensión activos */
  getAFP: async (): Promise<AFPEntity[]> => {
    const { data } = await api.get(`${BASE}/fondos-pension/`);
    return unwrap<AFPApiResponse>(data).map(mapAFP);
  },

  // ── Fondos de Cesantías ────────────────────────────────────────────────────

  /** Fondos de Cesantías activos */
  getFondosCesantias: async (): Promise<FondoCesantiasEntity[]> => {
    const { data } = await api.get(`${BASE}/fondos-cesantias/`);
    return unwrap<FondoCesantiasApiResponse>(data).map(mapFondoCesantias);
  },

  // ── Cajas de Compensación ─────────────────────────────────────────────────

  /** Cajas de Compensación activas (todas) */
  getCajasCompensacion: async (): Promise<CajaCompensacionEntity[]> => {
    const { data } = await api.get(`${BASE}/cajas-compensacion/`);
    return unwrap<CajaCompensacionApiResponse>(data).map(mapCajaCompensacion);
  },

  /**
   * Cajas de Compensación filtradas por departamento
   * @param codigoDane código DANE (ej: '52' para Nariño — Comfamiliar Nariño)
   */
  getCajasCompensacionPorDepartamento: async (
    codigoDane: string
  ): Promise<CajaCompensacionEntity[]> => {
    const { data } = await api.get(`${BASE}/cajas-compensacion/`, {
      params: { departamento: codigoDane },
    });
    return unwrap<CajaCompensacionApiResponse>(data).map(mapCajaCompensacion);
  },

  // ── ARL ────────────────────────────────────────────────────────────────────

  /** ARL activas */
  getARL: async (): Promise<ARLEntity[]> => {
    const { data } = await api.get(`${BASE}/arl/`);
    return unwrap<ARLApiResponse>(data).map(mapARL);
  },
};
