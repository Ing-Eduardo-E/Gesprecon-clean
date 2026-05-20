import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { useShallow } from 'zustand/shallow'
import type { TipoIdentificacion } from '@/modules/clientes/types'

// ── Tipos de filtro ────────────────────────────────────────────────────────

export type FiltrosClientes = {
  search?: string
  tipo_identificacion?: TipoIdentificacion
  activo?: boolean
  page?: number
  page_size?: number
}

export type FiltrosFacturas = {
  search?: string
  estado?: string
  fecha_desde?: string
  fecha_hasta?: string
  cliente_id?: string
  page?: number
  page_size?: number
}

export type FiltrosRecaudos = {
  search?: string
  estado?: string
  fecha_desde?: string
  fecha_hasta?: string
  page?: number
  page_size?: number
}

export type FiltrosSuscriptores = {
  search?: string
  tipo_servicio?: string
  activo?: boolean
  page?: number
  page_size?: number
}

// ── Store ──────────────────────────────────────────────────────────────────

type ComercialFiltrosStore = {
  clientes:     FiltrosClientes
  facturas:     FiltrosFacturas
  recaudos:     FiltrosRecaudos
  suscriptores: FiltrosSuscriptores

  setFiltrosClientes:     (f: Partial<FiltrosClientes>)     => void
  setFiltrosFacturas:     (f: Partial<FiltrosFacturas>)     => void
  setFiltrosRecaudos:     (f: Partial<FiltrosRecaudos>)     => void
  setFiltrosSuscriptores: (f: Partial<FiltrosSuscriptores>) => void

  resetClientes:     () => void
  resetFacturas:     () => void
  resetRecaudos:     () => void
  resetSuscriptores: () => void
}

const DEFAULT: {
  clientes: FiltrosClientes
  facturas: FiltrosFacturas
  recaudos: FiltrosRecaudos
  suscriptores: FiltrosSuscriptores
} = {
  clientes:     { page: 1, page_size: 20 },
  facturas:     { page: 1, page_size: 20 },
  recaudos:     { page: 1, page_size: 20 },
  suscriptores: { page: 1, page_size: 20 },
}

/**
 * Filtros de listados comerciales.
 * Persistido en sessionStorage (§6.4 F-Frontend).
 */
export const useComercialFiltrosStore = create<ComercialFiltrosStore>()(
  persist(
    (set) => ({
      ...DEFAULT,
      setFiltrosClientes:     (f) => set((s) => ({ clientes: { ...s.clientes, ...f, page: 1 } })),
      setFiltrosFacturas:     (f) => set((s) => ({ facturas: { ...s.facturas, ...f, page: 1 } })),
      setFiltrosRecaudos:     (f) => set((s) => ({ recaudos: { ...s.recaudos, ...f, page: 1 } })),
      setFiltrosSuscriptores: (f) => set((s) => ({ suscriptores: { ...s.suscriptores, ...f, page: 1 } })),
      resetClientes:     () => set({ clientes: DEFAULT.clientes }),
      resetFacturas:     () => set({ facturas: DEFAULT.facturas }),
      resetRecaudos:     () => set({ recaudos: DEFAULT.recaudos }),
      resetSuscriptores: () => set({ suscriptores: DEFAULT.suscriptores }),
    }),
    {
      name: 'gesprecon.comercial.filtros',
      storage: {
        getItem: (key) => {
          const raw = sessionStorage.getItem(key)
          return raw ? JSON.parse(raw) : null
        },
        setItem: (key, value) => sessionStorage.setItem(key, JSON.stringify(value)),
        removeItem: (key) => sessionStorage.removeItem(key),
      },
    },
  ),
)

export function useFiltrosClientes() {
  return useComercialFiltrosStore(
    useShallow((s) => ({ filtros: s.clientes, setFiltros: s.setFiltrosClientes, reset: s.resetClientes })),
  )
}

export function useFiltrosFacturas() {
  return useComercialFiltrosStore(
    useShallow((s) => ({ filtros: s.facturas, setFiltros: s.setFiltrosFacturas, reset: s.resetFacturas })),
  )
}
