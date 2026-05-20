/**
 * Servicio de API para Reportes de Nómina
 * Sistema de Nómina para entidades públicas colombianas
 *
 * NOTA: Las URLs usan /nomina/ (api.ts ya incluye /api/ en el baseURL)
 */

import api from '@/services/api';
import type {
  FiltroReporte,
  ReportePILA,
  ReporteBanco,
  ReporteDesprendible,
  ReporteProvisiones,
  ReporteConsolidado,
  ReporteCostoLaboral,
  ReporteAusentismo,
  ReporteHorasExtras,
  ReporteContabilizacion,
} from '../types';

const REPORTES_URL = '/nomina/reportes';

export const reportesService = {
  /**
   * Generar reporte PILA
   */
  generarPILA: async (filtros: FiltroReporte): Promise<ReportePILA | Blob> => {
    const response = await api.post(`${REPORTES_URL}/pila/`, filtros, {
      responseType: filtros.formato === 'json' ? 'json' : 'blob',
    });
    return response.data;
  },

  /**
   * Generar archivo plano para banco
   */
  generarArchivoBanco: async (
    filtros: FiltroReporte & { banco_codigo: string; cuenta_origen: string }
  ): Promise<ReporteBanco | Blob> => {
    const response = await api.post(`${REPORTES_URL}/banco/`, filtros, {
      responseType: filtros.formato === 'json' ? 'json' : 'blob',
    });
    return response.data;
  },

  /**
   * Generar desprendibles de pago
   */
  generarDesprendibles: async (
    filtros: FiltroReporte & { enviar_email?: boolean }
  ): Promise<{ desprendibles: ReporteDesprendible[]; enviados?: number } | Blob> => {
    const response = await api.post(`${REPORTES_URL}/desprendibles/`, filtros, {
      responseType: filtros.formato === 'pdf' ? 'blob' : 'json',
    });
    return response.data;
  },

  /**
   * Generar reporte de provisiones
   */
  generarProvisiones: async (filtros: FiltroReporte): Promise<ReporteProvisiones | Blob> => {
    const response = await api.post(`${REPORTES_URL}/provisiones/`, filtros, {
      responseType: filtros.formato === 'json' ? 'json' : 'blob',
    });
    return response.data;
  },

  /**
   * Generar reporte consolidado de nómina
   */
  generarConsolidado: async (filtros: FiltroReporte): Promise<ReporteConsolidado | Blob> => {
    const response = await api.post(`${REPORTES_URL}/consolidado/`, filtros, {
      responseType: filtros.formato === 'json' ? 'json' : 'blob',
    });
    return response.data;
  },

  /**
   * Generar reporte de costo laboral
   */
  generarCostoLaboral: async (filtros: FiltroReporte): Promise<ReporteCostoLaboral | Blob> => {
    const response = await api.post(`${REPORTES_URL}/costo-laboral/`, filtros, {
      responseType: filtros.formato === 'json' ? 'json' : 'blob',
    });
    return response.data;
  },

  /**
   * Generar reporte de ausentismo
   */
  generarAusentismo: async (filtros: FiltroReporte): Promise<ReporteAusentismo | Blob> => {
    const response = await api.post(`${REPORTES_URL}/ausentismo/`, filtros, {
      responseType: filtros.formato === 'json' ? 'json' : 'blob',
    });
    return response.data;
  },

  /**
   * Generar reporte de horas extras
   */
  generarHorasExtras: async (filtros: FiltroReporte): Promise<ReporteHorasExtras | Blob> => {
    const response = await api.post(`${REPORTES_URL}/horas-extras/`, filtros, {
      responseType: filtros.formato === 'json' ? 'json' : 'blob',
    });
    return response.data;
  },

  /**
   * Generar reporte de contabilización
   */
  generarContabilizacion: async (filtros: FiltroReporte): Promise<ReporteContabilizacion | Blob> => {
    const response = await api.post(`${REPORTES_URL}/contabilizacion/`, filtros, {
      responseType: filtros.formato === 'json' ? 'json' : 'blob',
    });
    return response.data;
  },

  /**
   * Generar reporte de pagos para transferencia manual
   *
   * Contexto: Empresas pequeñas que usan banca virtual y requieren
   * listado de pagos con datos bancarios para transferencias manuales.
   *
   * @param periodoId - ID del periodo de nómina
   * @param formato - 'pdf' (default) o 'excel'
   * @returns Blob con el archivo PDF/Excel
   */
  generarPagosTransferencia: async (
    periodoId: number,
    formato: 'pdf' | 'excel' = 'pdf'
  ): Promise<Blob> => {
    const params = new URLSearchParams({
      periodo: periodoId.toString(),
      formato,
    });

    const response = await api.get(`${REPORTES_URL}/pagos-transferencia/?${params}`, {
      responseType: 'blob',
    });
    return response.data;
  },

  /**
   * Descargar archivo generado
   */
  descargarArchivo: async (url: string): Promise<Blob> => {
    const response = await api.get(url, { responseType: 'blob' });
    return response.data;
  },
};

export default reportesService;
