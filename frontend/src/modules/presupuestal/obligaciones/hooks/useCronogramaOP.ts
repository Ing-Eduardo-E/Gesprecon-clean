/**
 * Hook personalizado para gestión de cronogramas de pago de OP
 * 
 * Proporciona acceso a las cuotas del cronograma heredado,
 * resumen estadístico, y operaciones de herencia y gestión.
 */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import axios from 'axios'
import { toast } from 'sonner'
import { cronogramaOPService } from '../services/cronogramaOPService'
import type {
    HeredarCronogramaRequest,
    MarcarCuotaPagadaRequest,
    ActualizarEstadoCuotaRequest,
} from '../types/cronograma.types'

/**
 * Query keys para cronogramas de OP
 */
export const cronogramaOPKeys = {
    all: ['cronograma-op'] as const,
    cuotas: (opId: number) => [...cronogramaOPKeys.all, 'cuotas', opId] as const,
    resumen: (opId: number) => [...cronogramaOPKeys.all, 'resumen', opId] as const,
    cuota: (cuotaId: number) => [...cronogramaOPKeys.all, 'cuota', cuotaId] as const,
    estadisticas: () => [...cronogramaOPKeys.all, 'estadisticas'] as const,
}

/**
 * Hook principal para gestión de cronogramas de OP
 */
export function useCronogramaOP(opId?: number) {
    const queryClient = useQueryClient()

    // Query para obtener cuotas de una OP
    const cuotasQuery = useQuery({
        queryKey: cronogramaOPKeys.cuotas(opId!),
        queryFn: () => cronogramaOPService.obtenerCuotasPorOP(opId!),
        enabled: !!opId,
        staleTime: 30 * 1000, // 30 segundos
        retry: false, // No reintentar en caso de 404
    })

    // Query para obtener resumen estadístico
    const resumenQuery = useQuery({
        queryKey: cronogramaOPKeys.resumen(opId!),
        queryFn: () => cronogramaOPService.obtenerResumenCronograma(opId!),
        enabled: !!opId,
        staleTime: 30 * 1000,
        retry: false, // No reintentar en caso de 404
    })

    // Mutation para heredar cronograma desde RP
    const heredarMutation = useMutation({
        mutationFn: (data: HeredarCronogramaRequest) =>
            cronogramaOPService.heredarCronograma(data),
        onSuccess: (resultado) => {
            toast.success('Cronograma heredado exitosamente', {
                description: resultado.message,
                duration: 5000,
            })

            // Invalidar queries relacionadas
            queryClient.invalidateQueries({
                queryKey: cronogramaOPKeys.cuotas(resultado.data.op_id),
            })
            queryClient.invalidateQueries({
                queryKey: cronogramaOPKeys.resumen(resultado.data.op_id),
            })
            queryClient.invalidateQueries({ queryKey: ['obligaciones'] })
        },
        onError: (error: Error) => {
            const mensaje = axios.isAxiosError(error)
                ? error.response?.data?.message || error.message
                : error.message || 'Error al heredar cronograma'
            toast.error('Error al heredar cronograma', {
                description: mensaje,
                duration: 8000,
            })
        },
    })

    // Mutation para marcar cuota como pagada
    const marcarPagadaMutation = useMutation({
        mutationFn: ({
            cuotaId,
            data,
        }: {
            cuotaId: number
            data?: MarcarCuotaPagadaRequest
        }) => cronogramaOPService.marcarCuotaPagada(cuotaId, data),
        onSuccess: (resultado) => {
            toast.success('Cuota marcada como pagada', {
                description: resultado.message,
                duration: 4000,
            })

            // Invalidar queries relacionadas
            if (opId) {
                queryClient.invalidateQueries({
                    queryKey: cronogramaOPKeys.cuotas(opId),
                })
                queryClient.invalidateQueries({
                    queryKey: cronogramaOPKeys.resumen(opId),
                })
            }
        },
        onError: (error: Error) => {
            const mensaje = axios.isAxiosError(error)
                ? error.response?.data?.message || error.message
                : error.message || 'Error al marcar cuota como pagada'
            toast.error('Error al marcar cuota', {
                description: mensaje,
                duration: 6000,
            })
        },
    })

    // Mutation para actualizar estado de cuota
    const actualizarEstadoMutation = useMutation({
        mutationFn: ({
            cuotaId,
            data,
        }: {
            cuotaId: number
            data: ActualizarEstadoCuotaRequest
        }) => cronogramaOPService.actualizarEstadoCuota(cuotaId, data),
        onSuccess: (resultado) => {
            toast.success('Estado de cuota actualizado', {
                description: resultado.message,
                duration: 4000,
            })

            // Invalidar queries relacionadas
            if (opId) {
                queryClient.invalidateQueries({
                    queryKey: cronogramaOPKeys.cuotas(opId),
                })
                queryClient.invalidateQueries({
                    queryKey: cronogramaOPKeys.resumen(opId),
                })
            }
        },
        onError: (error: Error) => {
            const mensaje = axios.isAxiosError(error)
                ? error.response?.data?.message || error.message
                : error.message || 'Error al actualizar estado'
            toast.error('Error al actualizar estado', {
                description: mensaje,
                duration: 6000,
            })
        },
    })

    // Refrescar datos manualmente
    const refrescar = () => {
        if (opId) {
            queryClient.invalidateQueries({
                queryKey: cronogramaOPKeys.cuotas(opId),
            })
            queryClient.invalidateQueries({
                queryKey: cronogramaOPKeys.resumen(opId),
            })
        }
    }

    return {
        // Datos de cuotas
        cuotas: cuotasQuery.data || [],
        isLoadingCuotas: cuotasQuery.isLoading,
        errorCuotas: cuotasQuery.error,

        // Datos de resumen
        resumen: resumenQuery.data,
        isLoadingResumen: resumenQuery.isLoading,
        errorResumen: resumenQuery.error,

        // Estado general de carga
        isLoading: cuotasQuery.isLoading || resumenQuery.isLoading,
        tieneCronograma: (cuotasQuery.data?.length || 0) > 0,

        // Acciones
        heredarCronograma: heredarMutation.mutate,
        heredarCronogramaAsync: heredarMutation.mutateAsync,
        isHeredando: heredarMutation.isPending,

        marcarCuotaPagada: marcarPagadaMutation.mutate,
        isMarcarPagadaPending: marcarPagadaMutation.isPending,

        actualizarEstadoCuota: actualizarEstadoMutation.mutate,
        isActualizarEstadoPending: actualizarEstadoMutation.isPending,

        refrescar,
    }
}

/**
 * Hook para obtener estadísticas generales de cronogramas
 */
export function useEstadisticasCronogramas() {
    const estadisticasQuery = useQuery({
        queryKey: cronogramaOPKeys.estadisticas(),
        queryFn: () => cronogramaOPService.obtenerEstadisticas(),
        staleTime: 60 * 1000, // 1 minuto
    })

    return {
        estadisticas: estadisticasQuery.data?.data,
        isLoading: estadisticasQuery.isLoading,
        error: estadisticasQuery.error,
    }
}

/**
 * Hook para verificar si una OP tiene cronograma heredado
 */
export function useVerificarCronogramaHeredado(opId?: number) {
    const { cuotas, isLoading } = useCronogramaOP(opId)

    return {
        tieneCronograma: cuotas.length > 0,
        isLoading,
        cantidadCuotas: cuotas.length,
    }
}

export default useCronogramaOP
