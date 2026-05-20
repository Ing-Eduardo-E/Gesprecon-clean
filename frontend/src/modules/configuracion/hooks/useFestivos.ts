import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { festivoService } from '../services/festivoService';
import type {
  FestivoEmpresaCreate,
  FestivoEmpresaUpdate,
} from '../types/festivo.types';

// ==========================================
// QUERY KEYS
// ==========================================
export const festivoKeys = {
  all: ['festivos'] as const,
  nacionales: (año?: number) => [...festivoKeys.all, 'nacionales', año] as const,
  todos: (año?: number) => [...festivoKeys.all, 'todos', año] as const,
  empresa: () => [...festivoKeys.all, 'empresa'] as const,
  calendario: (año: number, mes: number) =>
    [...festivoKeys.all, 'calendario', año, mes] as const,
};

// ==========================================
// QUERIES
// ==========================================

/**
 * Hook para obtener festivos nacionales de Colombia
 * @param año - Año para consultar (opcional)
 * @example
 * const { data: festivos, isLoading } = useFestivosNacionales(2026);
 */
export function useFestivosNacionales(año?: number) {
  return useQuery({
    queryKey: festivoKeys.nacionales(año),
    queryFn: () => festivoService.getFestivosNacionales(año),
    staleTime: 1000 * 60 * 60 * 24, // 24 horas (no cambian frecuentemente)
  });
}

/**
 * Hook para obtener todos los festivos (nacionales + empresa)
 * @param año - Año para consultar (opcional)
 * @example
 * const { data: festivos, isLoading } = useTodosFestivos(2026);
 */
export function useTodosFestivos(año?: number) {
  return useQuery({
    queryKey: festivoKeys.todos(año),
    queryFn: () => festivoService.getTodosFestivos(año),
    staleTime: 1000 * 60 * 5, // 5 minutos
  });
}

/**
 * Hook para obtener festivos personalizados de la empresa
 * @example
 * const { data: festivos, isLoading, refetch } = useFestivosEmpresa();
 */
export function useFestivosEmpresa() {
  return useQuery({
    queryKey: festivoKeys.empresa(),
    queryFn: festivoService.getFestivosEmpresa,
    staleTime: 1000 * 60 * 5,
  });
}

/**
 * Hook para obtener el calendario de un mes con información de días hábiles
 * @param año - Año del calendario
 * @param mes - Mes del calendario (1-12)
 * @param enabled - Si la query debe ejecutarse (default: true)
 * @example
 * const { data: calendario, isLoading } = useCalendarioMes(2026, 3);
 */
export function useCalendarioMes(año: number, mes: number, enabled: boolean = true) {
  return useQuery({
    queryKey: festivoKeys.calendario(año, mes),
    queryFn: () => festivoService.getCalendarioMes(año, mes),
    staleTime: 1000 * 60 * 5,
    enabled: enabled && año > 0 && mes >= 1 && mes <= 12,
  });
}

// ==========================================
// MUTATIONS
// ==========================================

/**
 * Hook para crear un festivo de empresa
 * @example
 * const createFestivo = useCreateFestivoEmpresa();
 * createFestivo.mutate({ fecha: '2026-12-25', nombre: 'Navidad Empresa' });
 */
export function useCreateFestivoEmpresa() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: FestivoEmpresaCreate) =>
      festivoService.createFestivoEmpresa(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: festivoKeys.empresa() });
      queryClient.invalidateQueries({ queryKey: festivoKeys.todos() });
      toast.success('Festivo de empresa creado correctamente');
    },
    onError: (error: Error) => {
      toast.error('Error al crear festivo: ' + error.message);
    },
  });
}

/**
 * Hook para actualizar un festivo de empresa
 * @example
 * const updateFestivo = useUpdateFestivoEmpresa();
 * updateFestivo.mutate({ id: 1, nombre: 'Nuevo nombre' });
 */
export function useUpdateFestivoEmpresa() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: FestivoEmpresaUpdate }) =>
      festivoService.updateFestivoEmpresa(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: festivoKeys.empresa() });
      queryClient.invalidateQueries({ queryKey: festivoKeys.todos() });
      toast.success('Festivo de empresa actualizado correctamente');
    },
    onError: (error: Error) => {
      toast.error('Error al actualizar festivo: ' + error.message);
    },
  });
}

/**
 * Hook para eliminar un festivo de empresa
 * @example
 * const deleteFestivo = useDeleteFestivoEmpresa();
 * deleteFestivo.mutate(1);
 */
export function useDeleteFestivoEmpresa() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => festivoService.deleteFestivoEmpresa(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: festivoKeys.empresa() });
      queryClient.invalidateQueries({ queryKey: festivoKeys.todos() });
      toast.success('Festivo de empresa eliminado correctamente');
    },
    onError: (error: Error) => {
      toast.error('Error al eliminar festivo: ' + error.message);
    },
  });
}
