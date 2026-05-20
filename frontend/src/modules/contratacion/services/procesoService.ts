import api from '@/services/api';
import type {
    CDPDisponible,
    RPDisponible,
    ProcesosPaginatedResponse,
    ProcesoDetalle,
    DocumentoContratacion,
    ValidacionCDPResponse,
    CrearProcesoDesdeCDPData,
    PlantillaProcesoResumen,
    PlantillaProcesoData,
} from '../types/procesoApi.types';

export const procesoService = {
    // ── Procesos ──────────────────────────────────────────────────────────────
    getProceso: async (id: number): Promise<ProcesoDetalle> => {
        const response = await api.get<ProcesoDetalle>(`/contratacion/procesos/${id}/`);
        return response.data;
    },

    getDocumentosProceso: async (procesoId: number): Promise<DocumentoContratacion[]> => {
        const response = await api.get<DocumentoContratacion[]>(`/contratacion/procesos/${procesoId}/documentos/`);
        return response.data;
    },

    previewDocumento: async (documentoId: number): Promise<string> => {
        const response = await api.get<string>(`/contratacion/documentos/${documentoId}/preview/`, {
            responseType: 'text',
        });
        return response.data as unknown as string;
    },

    getProcesos: async (params?: Record<string, string | number | boolean | undefined>): Promise<ProcesosPaginatedResponse> => {
        const response = await api.get<ProcesosPaginatedResponse>('/contratacion/procesos/', { params });
        return response.data;
    },

    getCdpsDisponibles: async (): Promise<CDPDisponible[]> => {
        const response = await api.get<CDPDisponible[]>('/contratacion/procesos/cdps_disponibles/');
        return response.data;
    },

    getRpsDisponibles: async (): Promise<RPDisponible[]> => {
        const response = await api.get<RPDisponible[]>('/contratacion/contratos/rps_disponibles/');
        return response.data;
    },

    validarCDP: async (cdpId: number): Promise<ValidacionCDPResponse> => {
        const response = await api.get<ValidacionCDPResponse>('/contratacion/procesos/validar_cdp/', {
            params: { cdp_id: cdpId }
        });
        return response.data;
    },

    crearDesdeCDP: async (data: CrearProcesoDesdeCDPData): Promise<ProcesoDetalle> => {
        const response = await api.post('/contratacion/procesos/crear_desde_cdp/', data);
        return response.data;
    },

    clonarProceso: async (
        procesoId: number,
        cdpId: number,
        overrides?: Record<string, unknown>,
        generarDocumentos = true
    ): Promise<ProcesoDetalle> => {
        const response = await api.post(`/contratacion/procesos/${procesoId}/clonar/`, {
            cdp_id: cdpId,
            overrides: overrides ?? {},
            generar_documentos: generarDocumentos,
        });
        return response.data;
    },

    crearDesdePlantilla: async (
        plantillaId: number,
        cdpId: number,
        overrides?: Record<string, unknown>,
        generarDocumentos = true
    ): Promise<ProcesoDetalle> => {
        const response = await api.post(
            `/contratacion/plantillas/${plantillaId}/crear_proceso/`,
            {
                cdp_id: cdpId,
                overrides: overrides ?? {},
                generar_documentos: generarDocumentos,
            }
        );
        return response.data;
    },

    // ── Plantillas de Proceso ─────────────────────────────────────────────────
    getPlantillas: async (): Promise<PlantillaProcesoResumen[]> => {
        const response = await api.get<PlantillaProcesoResumen[]>('/contratacion/plantillas/');
        return response.data;
    },

    crearPlantilla: async (data: PlantillaProcesoData): Promise<PlantillaProcesoResumen> => {
        const response = await api.post<PlantillaProcesoResumen>('/contratacion/plantillas/', data);
        return response.data;
    },

    actualizarPlantilla: async (id: number, data: Partial<PlantillaProcesoData>): Promise<PlantillaProcesoResumen> => {
        const response = await api.patch<PlantillaProcesoResumen>(`/contratacion/plantillas/${id}/`, data);
        return response.data;
    },

    eliminarPlantilla: async (id: number): Promise<void> => {
        await api.delete(`/contratacion/plantillas/${id}/`);
    },

    toggleActivaPlantilla: async (id: number): Promise<{ activa: boolean }>  => {
        const response = await api.post<{ activa: boolean }>(`/contratacion/plantillas/${id}/toggle_activa/`);
        return response.data;
    },

    // ── Estudios Previos ────────────────────────────────────────────────────────────────
    getEstudiosPreviosByProceso: async (procesoId: number): Promise<Record<string, unknown>[]> => {
        const response = await api.get('/contratacion/estudios-previos/', {
            params: { proceso_contratacion: procesoId }
        });
        // La API puede retornar paginado o array directo
        const data = response.data;
        return Array.isArray(data) ? data : (data.results ?? []);
    },

    patchEstudio: async (estudioId: number, data: Record<string, unknown>): Promise<Record<string, unknown>> => {
        const response = await api.patch(`/contratacion/estudios-previos/${estudioId}/`, data);
        return response.data;
    },

    completarConIA: async (estudioId: number): Promise<{ success: boolean; sugerencias: Record<string, unknown>; mensaje: string }> => {
        const response = await api.post(`/contratacion/estudios-previos/${estudioId}/completar_con_ia/`);
        return response.data;
    },

    sugerirObjetoObligaciones: async (params: {
        tipo_contratacion: string;
        rol_contratista: string;
        contexto_breve: string;
    }): Promise<{ objeto: string; obligaciones_contratista: string[]; provider: string }> => {
        const response = await api.post('/contratacion/ia/sugerir-objeto-obligaciones/', params);
        return response.data;
    },

    regenerarDocumento: async (procesoId: number, estudioId: number): Promise<Record<string, unknown>> => {
        const response = await api.post('/contratacion/documentos/generar/', {
            tipo_documento: 'ESTUDIO_PREVIO',
            proceso_contratacion_id: procesoId,
            estudio_previo_id: estudioId,
        });
        return response.data;
    },
};
