import { create } from 'zustand'
import { useShallow } from 'zustand/react/shallow'

export type FiltrosNovedades = {
  search: string
  tipo_novedad: string
  estado: string
  empleado_id: number | ''
  periodo_id: number | ''
  page: number
  page_size: number
}

type FiltrosNovedadesStore = {
  filtros: FiltrosNovedades
  setFiltros: (partial: Partial<FiltrosNovedades>) => void
  resetFiltros: () => void
}

const DEFAULT_FILTROS: FiltrosNovedades = {
  search: '',
  tipo_novedad: '',
  estado: '',
  empleado_id: '',
  periodo_id: '',
  page: 1,
  page_size: 20,
}

export const useFiltrosNovedadesStore = create<FiltrosNovedadesStore>()((set) => ({
  filtros: DEFAULT_FILTROS,
  setFiltros: (partial) =>
    set((s) => ({ filtros: { ...s.filtros, ...partial, page: partial.page ?? 1 } })),
  resetFiltros: () => set({ filtros: DEFAULT_FILTROS }),
}))

export function useFiltrosNovedades() {
  return useFiltrosNovedadesStore(
    useShallow((s) => ({
      filtros: s.filtros,
      setFiltros: s.setFiltros,
      resetFiltros: s.resetFiltros,
    })),
  )
}
