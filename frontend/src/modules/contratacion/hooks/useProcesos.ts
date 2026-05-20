import { useQuery, useMutation, useQueryClient, type UseQueryResult } from '@tanstack/react-query';
import { procesoService } from '../services/procesoService';
import type {
    ProcesosPaginatedResponse,
    CrearProcesoDesdeCDPData
} from '../types/procesoApi.types';
import { toast } from 'sonner';
import { logger } from '@/utils/logger'

export const procesoKeys = {
    all: ['procesos'] as const,
    lists: () => [...procesoKeys.all, 'list'] as const,
    list: (filters: Record<string, string | number | boolean | undefined>) => [...procesoKeys.lists(), { filters }] as const,
    cdpsDisponibles: () => [...procesoKeys.all, 'cdps_disponibles'] as const,
    validarCdp: (cdpId: number) => [...procesoKeys.all, 'validar_cdp', cdpId] as const,
};

export function useProcesos(filters: Record<string, string | number | boolean | undefined> = {}): UseQueryResult<ProcesosPaginatedResponse, Error> {
    return useQuery({
        queryKey: procesoKeys.list(filters),
        queryFn: () => procesoService.getProcesos(filters),
        staleTime: 5 * 60 * 1000,
    });
}

export function useCdpsDisponibles() {
    return useQuery({
        queryKey: procesoKeys.cdpsDisponibles(),
        queryFn: () => procesoService.getCdpsDisponibles(),
        staleTime: 5 * 60 * 1000,
    });
}

export function useValidarCDP(cdpId: number) {
    return useQuery({
        queryKey: procesoKeys.validarCdp(cdpId),
        queryFn: () => procesoService.validarCDP(cdpId),
        enabled: !!cdpId,
        retry: false,
    });
}

export function useCrearProcesoDesdeCDP() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: (data: CrearProcesoDesdeCDPData) => procesoService.crearDesdeCDP(data),
        onSuccess: () => {
            toast.success('Proceso de contratación creado exitosamente');
            // Invalidate queries to refetch lists
            queryClient.invalidateQueries({ queryKey: procesoKeys.lists() });
            queryClient.invalidateQueries({ queryKey: procesoKeys.cdpsDisponibles() });
        },
        onError: (error: Error) => {
            logger.error('Error al crear proceso:', error);
            toast.error(error.message || 'No se pudo crear el proceso de contratación');
        },
    });
}
