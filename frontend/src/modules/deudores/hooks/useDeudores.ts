/**
 * Hooks de React Query para Deudores
 */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { deudorService, type GetDeudoresParams } from '../services';
import type { DeudorFormData } from '../types';
import { toast } from 'sonner';

// ===== Query Keys =====
export const deudorKeys = {
  all: ['deudores'] as const,
  lists: () => [...deudorKeys.all, 'list'] as const,
  list: (params: GetDeudoresParams) => [...deudorKeys.lists(), params] as const,
  details: () => [...deudorKeys.all, 'detail'] as const,
  detail: (id: number) => [...deudorKeys.details(), id] as const,
  select: (search?: string) => [...deudorKeys.all, 'select', search] as const,
};

// ===== Queries =====

export function useDeudores(params?: GetDeudoresParams) {
  return useQuery({
    queryKey: deudorKeys.list(params || {}),
    queryFn: () => deudorService.getDeudores(params),
  });
}

export function useDeudor(id: number) {
  return useQuery({
    queryKey: deudorKeys.detail(id),
    queryFn: () => deudorService.getDeudor(id),
    enabled: !!id,
  });
}

export function useDeudoresSelect(search?: string) {
  return useQuery({
    queryKey: deudorKeys.select(search),
    queryFn: () => deudorService.getDeudoresSelect(search),
    staleTime: 1000 * 60 * 5, // 5 minutos
  });
}

// ===== Mutations =====

export function useCrearDeudor() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (data: DeudorFormData) => deudorService.crearDeudor(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: deudorKeys.all });
      toast.success('Deudor creado exitosamente');
    },
    onError: (error: Error) => {
      toast.error(`Error al crear deudor: ${error.message}`);
    },
  });
}

export function useActualizarDeudor() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<DeudorFormData> }) => 
      deudorService.actualizarDeudor(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: deudorKeys.all });
      queryClient.invalidateQueries({ queryKey: deudorKeys.detail(id) });
      toast.success('Deudor actualizado exitosamente');
    },
    onError: (error: Error) => {
      toast.error(`Error al actualizar deudor: ${error.message}`);
    },
  });
}

export function useEliminarDeudor() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (id: number) => deudorService.eliminarDeudor(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: deudorKeys.all });
      toast.success('Deudor eliminado exitosamente');
    },
    onError: (error: Error) => {
      toast.error(`Error al eliminar deudor: ${error.message}`);
    },
  });
}

export function useImportarDeudores() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (datos: DeudorFormData[]) => deudorService.importarDeudoresMasivo(datos),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: deudorKeys.all });
    },
    onError: (error: Error) => {
      toast.error(`Error en importación: ${error.message}`);
    },
  });
}

/**
 * Hook para importar deudores desde archivo Excel (el backend procesa)
 */
export function useImportarDeudoresExcel() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (archivo: File) => deudorService.importarDeudoresExcel(archivo),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: deudorKeys.all });
      const mensaje = `Importación completada: ${result.creados} creados, ${result.actualizados} actualizados`;
      if (result.errores.length > 0) {
        toast.warning(`${mensaje}. ${result.errores.length} errores.`);
      } else {
        toast.success(mensaje);
      }
    },
    onError: (error: Error) => {
      toast.error(`Error en importación: ${error.message}`);
    },
  });
}
