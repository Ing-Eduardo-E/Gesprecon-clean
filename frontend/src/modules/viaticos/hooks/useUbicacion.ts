/**
 * Hooks de TanStack Query para Departamentos y Municipios
 */

import { useQuery } from '@tanstack/react-query'
import { ubicacionService } from '../services/ubicacionService'
import type { Departamento, Municipio } from '../services/ubicacionService'

export const ubicacionQueryKeys = {
  departamentos: ['departamentos'] as const,
  municipios: (departamentoId: number) =>
    ['municipios', departamentoId] as const,
}

/** Hook para obtener la lista de departamentos */
export function useDepartamentos() {
  return useQuery<Departamento[]>({
    queryKey: ubicacionQueryKeys.departamentos,
    queryFn: ubicacionService.listarDepartamentos,
    staleTime: 1000 * 60 * 60, // 1 hora — catálogo estable
  })
}

/** Hook para obtener municipios de un departamento */
export function useMunicipios(departamentoId: number | null) {
  return useQuery<Municipio[]>({
    queryKey: ubicacionQueryKeys.municipios(departamentoId!),
    queryFn: () => ubicacionService.listarMunicipios(departamentoId!),
    enabled: !!departamentoId,
    staleTime: 1000 * 60 * 60,
  })
}
