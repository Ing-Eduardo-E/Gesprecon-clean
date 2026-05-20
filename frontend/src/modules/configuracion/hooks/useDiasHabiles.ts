import { useQuery, useMutation } from '@tanstack/react-query';
import { festivoService } from '../services/festivoService';
import type {
  CalcularDiasRequest,
  ContarDiasRequest,
  InfoFecha,
  ResultadoValidacionFecha,
} from '../types/festivo.types';

// ==========================================
// QUERY KEYS
// ==========================================
export const diasHabilesKeys = {
  all: ['dias-habiles'] as const,
  validar: (fecha: string) => [...diasHabilesKeys.all, 'validar', fecha] as const,
  festivos: (año?: number) => [...diasHabilesKeys.all, 'festivos', año] as const,
};

// ==========================================
// QUERIES
// ==========================================

/**
 * Hook para validar si una fecha es día hábil
 * @param fecha - Fecha en formato ISO (YYYY-MM-DD)
 * @param enabled - Si la query debe ejecutarse (default: true)
 * @example
 * const { data: info, isLoading } = useValidarFecha('2026-03-10');
 */
export function useValidarFecha(fecha: string | null, enabled: boolean = true) {
  return useQuery({
    queryKey: diasHabilesKeys.validar(fecha ?? ''),
    queryFn: () => festivoService.validarFecha(fecha!),
    enabled: enabled && !!fecha && fecha.length === 10, // Solo si hay fecha válida
    staleTime: 1000 * 60 * 60, // 1 hora
  });
}

// ==========================================
// MUTATIONS
// ==========================================

/**
 * Hook mutation para calcular días hábiles
 * @example
 * const calcularMutation = useCalcularDiasHabiles();
 * calcularMutation.mutate({ fecha_inicio: '2026-03-10', dias: 5 });
 */
export function useCalcularDiasHabiles() {
  return useMutation({
    mutationFn: (data: CalcularDiasRequest) =>
      festivoService.calcularDiasHabiles(data),
  });
}

/**
 * Hook mutation para contar días hábiles
 * @example
 * const contarMutation = useContarDiasHabiles();
 * contarMutation.mutate({ fecha_inicio: '2026-03-01', fecha_fin: '2026-03-31' });
 */
export function useContarDiasHabiles() {
  return useMutation({
    mutationFn: (data: ContarDiasRequest) =>
      festivoService.contarDiasHabiles(data),
  });
}

// ==========================================
// HELPERS
// ==========================================

/**
 * Hook helper que combina validación con sugerencia
 * @example
 * const { validarYSugerir, isLoading } = useFechaHabilValidator();
 * const resultado = await validarYSugerir('2026-03-14'); // Sábado
 * if (!resultado.esValida) {
 *   console.log('Usar fecha:', resultado.sugerencia);
 * }
 */
export function useFechaHabilValidator() {
  const calcularMutation = useCalcularDiasHabiles();

  const validarYSugerir = async (fecha: string): Promise<ResultadoValidacionFecha> => {
    const info = await festivoService.validarFecha(fecha);

    if (info.es_dia_habil) {
      return {
        esValida: true,
        fecha,
        info,
        sugerencia: null,
      };
    }

    return {
      esValida: false,
      fecha,
      info,
      sugerencia: info.fecha_sugerida || null,
    };
  };

  return {
    validarYSugerir,
    isLoading: calcularMutation.isPending,
  };
}

/**
 * Hook para obtener información del día de la semana en español
 * @example
 * const { getNombreDia } = useDiasSemana();
 * getNombreDia(1); // "Martes"
 */
export function useDiasSemana() {
  const nombres = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'];

  return {
    getNombreDia: (dayIndex: number): string => nombres[dayIndex] || '',
    nombres,
  };
}

/**
 * Hook para verificar si un día es fin de semana
 * @example
 * const { esFinDeSemana } = useFinDeSemana();
 * esFinDeSemana(new Date('2026-03-14')); // true (Sábado)
 */
export function useFinDeSemana() {
  const esFinDeSemana = (fecha: Date | string): boolean => {
    const dateObj = typeof fecha === 'string' ? new Date(fecha) : fecha;
    const day = dateObj.getDay();
    return day === 0 || day === 6; // 0 = Domingo, 6 = Sábado
  };

  return {
    esFinDeSemana,
  };
}

/**
 * Hook para obtener todos los festivos (nacionales + empresa)
 * @param año - Año para consultar (opcional)
 * @example
 * const { data: festivos, isLoading } = useTodosFestivos(2026);
 */
export function useTodosFestivos(año?: number) {
  return useQuery({
    queryKey: diasHabilesKeys.festivos(año),
    queryFn: () => festivoService.getTodosFestivos(año),
    staleTime: 1000 * 60 * 5, // 5 minutos
  });
}
