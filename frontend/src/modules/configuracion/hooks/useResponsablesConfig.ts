/**
 * Hook para gestión de responsables
 * Integrado con el módulo de responsables presupuestales
 *
 * Migrado a TanStack Query para manejo automático de cache,
 * deduplicación de requests y revalidación.
 */

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { responsablesService } from '@/modules/presupuestal/responsables/services/responsables.service'
import type { ResponsableLista } from '@/modules/presupuestal/responsables/types/responsables.types'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const responsablesConfigQueryKeys = {
  all: ['responsables-config'] as const,
  list: () => [...responsablesConfigQueryKeys.all, 'list'] as const,
}

// ============================================================================
// TIPOS
// ============================================================================

export interface Responsable {
  id: number
  nombre: string
  email?: string
  cargo?: string
  tipo?: 'ORDENADOR' | 'CONTADOR' | 'TESORERO' | 'JEFE_PRESUPUESTO'
  // Campos adicionales del sistema de responsables
  tipo_responsable?: string
  roles_cdp?: string[]
  roles_rp?: string[]
  roles_obligacion?: string[]
  roles_pago?: string[]
}

export interface UseResponsablesConfigReturn {
  responsables: Responsable[]
  isLoading: boolean
  error: Error | null
  refetch: () => void
}

// ============================================================================
// TRANSFORM
// ============================================================================

/**
 * Transforma y agrupa responsables por beneficiario para evitar duplicados
 */
function transformResponsables(data: ResponsableLista[]): Responsable[] {
  const agrupados = new Map<string, Responsable>()

  data.forEach(r => {
    const key = r.beneficiario?.id
      ? `beneficiario-${r.beneficiario.id}`
      : `manual-${r.nombre_manual}`

    if (!agrupados.has(key)) {
      agrupados.set(key, {
        id: r.id,
        nombre: r.nombre_completo || r.nombre_manual || 'Sin nombre',
        email: undefined,
        cargo: r.cargo || r.cargo_manual || undefined,
        tipo_responsable: r.tipo_responsable,
        roles_cdp: [],
        roles_rp: [],
        roles_obligacion: [],
        roles_pago: []
      })
    }

    const resp = agrupados.get(key)!

    // Agregar roles sin duplicados
    if (r.rol_en_cdp && !resp.roles_cdp?.includes(r.rol_en_cdp)) {
      resp.roles_cdp?.push(r.rol_en_cdp)
    }
    if (r.rol_en_rp && !resp.roles_rp?.includes(r.rol_en_rp)) {
      resp.roles_rp?.push(r.rol_en_rp)
    }
    if (r.rol_en_obligacion && !resp.roles_obligacion?.includes(r.rol_en_obligacion)) {
      resp.roles_obligacion?.push(r.rol_en_obligacion)
    }
    if (r.rol_en_pago && !resp.roles_pago?.includes(r.rol_en_pago)) {
      resp.roles_pago?.push(r.rol_en_pago)
    }
  })

  return Array.from(agrupados.values())
}

// ============================================================================
// HOOK
// ============================================================================

export default function useResponsablesConfig(): UseResponsablesConfigReturn {
  const queryClient = useQueryClient()

  const query = useQuery({
    queryKey: responsablesConfigQueryKeys.list(),
    queryFn: async () => {
      const data: ResponsableLista[] = await responsablesService.listar()
      return transformResponsables(data)
    },
    staleTime: 5 * 60 * 1000, // 5 minutos
    refetchOnWindowFocus: false,
  })

  const refetch = () => {
    queryClient.invalidateQueries({ queryKey: responsablesConfigQueryKeys.list() })
  }

  return {
    responsables: query.data ?? [],
    isLoading: query.isLoading,
    error: query.error as Error | null,
    refetch,
  }
}
