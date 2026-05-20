import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { useShallow } from 'zustand/react/shallow'
import type { EstadoCDP, EstadoRP, EstadoOP, EstadoPP } from '@/types'

// ── Filtros CDP ───────────────────────────────────────────────────────────────
export type FiltrosCDP = {
  search?: string
  estado?: EstadoCDP | ''
  rubro_id?: string
  vigencia_id?: string
  fecha_desde?: string
  fecha_hasta?: string
  ordering?: string
  page?: number
  page_size?: number
}

// ── Filtros RP ────────────────────────────────────────────────────────────────
export type FiltrosRP = {
  search?: string
  estado?: EstadoRP | ''
  cdp_id?: string
  vigencia_id?: string
  fecha_desde?: string
  fecha_hasta?: string
  ordering?: string
  page?: number
  page_size?: number
}

// ── Filtros OP ────────────────────────────────────────────────────────────────
export type FiltrosOP = {
  search?: string
  estado?: EstadoOP | ''
  rp_id?: string
  vigencia_id?: string
  fecha_desde?: string
  fecha_hasta?: string
  ordering?: string
  page?: number
  page_size?: number
}

// ── Filtros PP ────────────────────────────────────────────────────────────────
export type FiltrosPP = {
  search?: string
  estado?: EstadoPP | ''
  op_id?: string
  vigencia_id?: string
  fecha_desde?: string
  fecha_hasta?: string
  ordering?: string
  page?: number
  page_size?: number
}

// ── Filtros Rubros ─────────────────────────────────────────────────────────────
export type FiltrosRubros = {
  search?: string
  tipo?: string
  vigencia_id?: string
  ordering?: string
  page?: number
  page_size?: number
}

// ── Store ─────────────────────────────────────────────────────────────────────
type PresupuestoFiltrosStore = {
  cdp: FiltrosCDP
  rp: FiltrosRP
  op: FiltrosOP
  pp: FiltrosPP
  rubros: FiltrosRubros

  setCdpFiltros: (f: Partial<FiltrosCDP>) => void
  setRpFiltros: (f: Partial<FiltrosRP>) => void
  setOpFiltros: (f: Partial<FiltrosOP>) => void
  setPpFiltros: (f: Partial<FiltrosPP>) => void
  setRubrosFiltros: (f: Partial<FiltrosRubros>) => void

  resetCdpFiltros: () => void
  resetRpFiltros: () => void
  resetOpFiltros: () => void
  resetPpFiltros: () => void
  resetRubrosFiltros: () => void
}

const DEFAULT_CDP: FiltrosCDP = { page: 1, page_size: 20, ordering: '-fecha_expedicion' }
const DEFAULT_RP: FiltrosRP = { page: 1, page_size: 20, ordering: '-fecha_expedicion' }
const DEFAULT_OP: FiltrosOP = { page: 1, page_size: 20, ordering: '-fecha_elaboracion' }
const DEFAULT_PP: FiltrosPP = { page: 1, page_size: 20, ordering: '-fecha_pago' }
const DEFAULT_RUBROS: FiltrosRubros = { page: 1, page_size: 50, ordering: 'codigo' }

export const usePresupuestoFiltrosStore = create<PresupuestoFiltrosStore>()(
  persist(
    (set) => ({
      cdp: DEFAULT_CDP,
      rp: DEFAULT_RP,
      op: DEFAULT_OP,
      pp: DEFAULT_PP,
      rubros: DEFAULT_RUBROS,

      setCdpFiltros: (f) => set((s) => ({ cdp: { ...s.cdp, ...f } })),
      setRpFiltros: (f) => set((s) => ({ rp: { ...s.rp, ...f } })),
      setOpFiltros: (f) => set((s) => ({ op: { ...s.op, ...f } })),
      setPpFiltros: (f) => set((s) => ({ pp: { ...s.pp, ...f } })),
      setRubrosFiltros: (f) => set((s) => ({ rubros: { ...s.rubros, ...f } })),

      resetCdpFiltros: () => set({ cdp: DEFAULT_CDP }),
      resetRpFiltros: () => set({ rp: DEFAULT_RP }),
      resetOpFiltros: () => set({ op: DEFAULT_OP }),
      resetPpFiltros: () => set({ pp: DEFAULT_PP }),
      resetRubrosFiltros: () => set({ rubros: DEFAULT_RUBROS }),
    }),
    {
      name: 'gesprecon.presupuesto.filtros',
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

/** Hook cdp-filtros con shallow equality */
export function useCdpFiltros() {
  return usePresupuestoFiltrosStore(
    useShallow((s) => ({ filtros: s.cdp, setFiltros: s.setCdpFiltros, resetFiltros: s.resetCdpFiltros })),
  )
}

/** Hook rp-filtros con shallow equality */
export function useRpFiltros() {
  return usePresupuestoFiltrosStore(
    useShallow((s) => ({ filtros: s.rp, setFiltros: s.setRpFiltros, resetFiltros: s.resetRpFiltros })),
  )
}

/** Hook op-filtros con shallow equality */
export function useOpFiltros() {
  return usePresupuestoFiltrosStore(
    useShallow((s) => ({ filtros: s.op, setFiltros: s.setOpFiltros, resetFiltros: s.resetOpFiltros })),
  )
}

/** Hook pp-filtros con shallow equality */
export function usePpFiltros() {
  return usePresupuestoFiltrosStore(
    useShallow((s) => ({ filtros: s.pp, setFiltros: s.setPpFiltros, resetFiltros: s.resetPpFiltros })),
  )
}
