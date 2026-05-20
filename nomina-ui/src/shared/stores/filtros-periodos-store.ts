import { create } from 'zustand'
import { useShallow } from 'zustand/react/shallow'

export type FiltrosPeriodos = {
  search: string
  estado: string
  tipo_periodo: string
  anio: number | ''
  page: number
  page_size: number
}

type FiltrosPeriodosStore = {
  filtros: FiltrosPeriodos
  setFiltros: (partial: Partial<FiltrosPeriodos>) => void
  resetFiltros: () => void
}

const DEFAULT_FILTROS: FiltrosPeriodos = {
  search: '',
  estado: '',
  tipo_periodo: '',
  anio: new Date().getFullYear(),
  page: 1,
  page_size: 20,
}

export const useFiltrosPeriodosStore = create<FiltrosPeriodosStore>()((set) => ({
  filtros: DEFAULT_FILTROS,
  setFiltros: (partial) =>
    set((s) => ({ filtros: { ...s.filtros, ...partial, page: partial.page ?? 1 } })),
  resetFiltros: () => set({ filtros: DEFAULT_FILTROS }),
}))

export function useFiltrosPeriodos() {
  return useFiltrosPeriodosStore(
    useShallow((s) => ({
      filtros: s.filtros,
      setFiltros: s.setFiltros,
      resetFiltros: s.resetFiltros,
    })),
  )
}
