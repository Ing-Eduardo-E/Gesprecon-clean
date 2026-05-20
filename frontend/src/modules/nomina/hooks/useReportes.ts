/**
 * Hook para gestión de reportes de nómina
 * Sistema de Nómina para entidades públicas colombianas
 */

import { useState } from 'react';
import type { FiltroReporte } from '../types';
import { reportesService } from '../services';

interface UseReportesState {
  loading: boolean;
  error: string | null;
  ultimoReporte: string | null;
}

export const useReportes = () => {
  const [state, setState] = useState<UseReportesState>({
    loading: false,
    error: null,
    ultimoReporte: null,
  });

  const descargarArchivo = (blob: Blob, filename: string) => {
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  };

  const generarPILA = async (filtros: FiltroReporte) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    
    try {
      const response = await reportesService.generarPILA(filtros);
      
      if (filtros.formato !== 'json' && response instanceof Blob) {
        const extension = filtros.formato === 'excel' ? 'xlsx' : filtros.formato || 'txt';
        descargarArchivo(response, `pila_${filtros.periodo_id}.${extension}`);
      }
      
      setState(prev => ({ ...prev, loading: false, ultimoReporte: 'PILA' }));
      return { success: true, data: response };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al generar PILA';
      setState(prev => ({ ...prev, error: errorMessage, loading: false }));
      return { success: false, error: errorMessage };
    }
  };

  const generarArchivoBanco = async (
    filtros: FiltroReporte & { banco_codigo: string; cuenta_origen: string }
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    
    try {
      const response = await reportesService.generarArchivoBanco(filtros);
      
      if (filtros.formato !== 'json' && response instanceof Blob) {
        descargarArchivo(response, `banco_${filtros.banco_codigo}_${filtros.periodo_id}.txt`);
      }
      
      setState(prev => ({ ...prev, loading: false, ultimoReporte: 'Banco' }));
      return { success: true, data: response };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al generar archivo banco';
      setState(prev => ({ ...prev, error: errorMessage, loading: false }));
      return { success: false, error: errorMessage };
    }
  };

  const generarDesprendibles = async (filtros: FiltroReporte & { enviar_email?: boolean }) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    
    try {
      const response = await reportesService.generarDesprendibles(filtros);
      
      if (filtros.formato === 'pdf' && response instanceof Blob) {
        descargarArchivo(response, `desprendibles_${filtros.periodo_id}.pdf`);
      }
      
      setState(prev => ({ ...prev, loading: false, ultimoReporte: 'Desprendibles' }));
      return { success: true, data: response };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al generar desprendibles';
      setState(prev => ({ ...prev, error: errorMessage, loading: false }));
      return { success: false, error: errorMessage };
    }
  };

  const generarProvisiones = async (filtros: FiltroReporte) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    
    try {
      const response = await reportesService.generarProvisiones(filtros);
      
      if (filtros.formato !== 'json' && response instanceof Blob) {
        const extension = filtros.formato === 'excel' ? 'xlsx' : filtros.formato || 'pdf';
        descargarArchivo(response, `provisiones_${filtros.periodo_id}.${extension}`);
      }
      
      setState(prev => ({ ...prev, loading: false, ultimoReporte: 'Provisiones' }));
      return { success: true, data: response };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al generar provisiones';
      setState(prev => ({ ...prev, error: errorMessage, loading: false }));
      return { success: false, error: errorMessage };
    }
  };

  const generarConsolidado = async (filtros: FiltroReporte) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    
    try {
      const response = await reportesService.generarConsolidado(filtros);
      
      if (filtros.formato !== 'json' && response instanceof Blob) {
        const extension = filtros.formato === 'excel' ? 'xlsx' : filtros.formato || 'pdf';
        descargarArchivo(response, `consolidado_${filtros.periodo_id}.${extension}`);
      }
      
      setState(prev => ({ ...prev, loading: false, ultimoReporte: 'Consolidado' }));
      return { success: true, data: response };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al generar consolidado';
      setState(prev => ({ ...prev, error: errorMessage, loading: false }));
      return { success: false, error: errorMessage };
    }
  };

  const generarCostoLaboral = async (filtros: FiltroReporte) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    
    try {
      const response = await reportesService.generarCostoLaboral(filtros);
      
      if (filtros.formato !== 'json' && response instanceof Blob) {
        const extension = filtros.formato === 'excel' ? 'xlsx' : filtros.formato || 'pdf';
        descargarArchivo(response, `costo_laboral.${extension}`);
      }
      
      setState(prev => ({ ...prev, loading: false, ultimoReporte: 'Costo Laboral' }));
      return { success: true, data: response };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al generar costo laboral';
      setState(prev => ({ ...prev, error: errorMessage, loading: false }));
      return { success: false, error: errorMessage };
    }
  };

  const generarContabilizacion = async (filtros: FiltroReporte) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    
    try {
      const response = await reportesService.generarContabilizacion(filtros);
      
      if (filtros.formato !== 'json' && response instanceof Blob) {
        const extension = filtros.formato === 'excel' ? 'xlsx' : filtros.formato || 'pdf';
        descargarArchivo(response, `contabilizacion_${filtros.periodo_id}.${extension}`);
      }
      
      setState(prev => ({ ...prev, loading: false, ultimoReporte: 'Contabilización' }));
      return { success: true, data: response };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al generar contabilización';
      setState(prev => ({ ...prev, error: errorMessage, loading: false }));
      return { success: false, error: errorMessage };
    }
  };

  const limpiarError = () => {
    setState(prev => ({ ...prev, error: null }));
  };

  return {
    // Estado
    loading: state.loading,
    error: state.error,
    ultimoReporte: state.ultimoReporte,
    // Generadores de reportes
    generarPILA,
    generarArchivoBanco,
    generarDesprendibles,
    generarProvisiones,
    generarConsolidado,
    generarCostoLaboral,
    generarContabilizacion,
    // Utilidades
    limpiarError,
  };
};
