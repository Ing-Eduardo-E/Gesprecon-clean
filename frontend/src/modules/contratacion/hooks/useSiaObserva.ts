import { useQuery, useMutation, type UseQueryResult, type UseMutationResult } from '@tanstack/react-query';
import { siaObservaService } from '../services/siaObservaService';
import type { ReporteSiaObserva, PeriodoReporteParams } from '../types/siaObserva.types';

// Claves base para React Query
export const siaObservaKeys = {
    all: ['sia-observa'] as const,
    reportes: () => [...siaObservaKeys.all, 'reportes'] as const,
    reporte: (params: PeriodoReporteParams) => [...siaObservaKeys.reportes(), params] as const,
};

/**
 * Hook para obtener el reporte consolidado de SIA OBSERVA
 */
export function useReporteSiaObserva(
    params: PeriodoReporteParams | null,
    options?: { enabled?: boolean }
): UseQueryResult<ReporteSiaObserva, Error> {
    return useQuery({
        queryKey: siaObservaKeys.reporte(params!),
        queryFn: () => siaObservaService.generarReporte(params!),
        enabled: !!params && (options?.enabled ?? true),
        staleTime: 5 * 60 * 1000, // 5 minutos de caché por defecto para reportes grandes
    });
}

/**
 * Hook para descargar/generar el archivo de reporte en Excel o XML
 */
export function useExportarReporteSiaObserva(): UseMutationResult<
    Blob,
    Error,
    { params: PeriodoReporteParams; formato: 'excel' | 'xml' }
> {
    return useMutation({
        mutationFn: ({ params, formato }) => {
            if (formato === 'excel') {
                return siaObservaService.exportarExcel(params);
            }
            return siaObservaService.exportarXML(params);
        },
    });
}
