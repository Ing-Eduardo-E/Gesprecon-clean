import api from '@/services/api';
import type { ReporteSiaObserva, PeriodoReporteParams } from '../types/siaObserva.types';

const BASE_PATH = '/contratacion/sia-observa';

export const siaObservaService = {
    generarReporte: async (periodoReporte: PeriodoReporteParams): Promise<ReporteSiaObserva> => {
        const response = await api.get<ReporteSiaObserva>(`${BASE_PATH}/reporte/`, {
            params: periodoReporte
        });
        return response.data;
    },

    exportarExcel: async (periodoReporte: PeriodoReporteParams): Promise<Blob> => {
        const response = await api.get(`${BASE_PATH}/reporte/exportar/excel/`, {
            params: periodoReporte,
            responseType: 'blob'
        });
        return response.data;
    },

    exportarXML: async (periodoReporte: PeriodoReporteParams): Promise<Blob> => {
        const response = await api.get(`${BASE_PATH}/reporte/exportar/xml/`, {
            params: periodoReporte,
            responseType: 'blob'
        });
        return response.data;
    },
};
