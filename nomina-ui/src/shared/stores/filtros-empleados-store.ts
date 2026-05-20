import { create } from 'zustand'
import { useShallow } from 'zustand/react/shallow'

export type FiltrosEmpleados = {
  search: string
  estado: 'ACTIVO' | 'INACTIVO' | ''
  tipo_contrato: string
  cargo: string
  centro_costos: string
  page: number
  page_size: number
}

type FiltrosEmpleadosStore = {
  filtros: FiltrosEmpleados
  setFiltros: (partial: Partial<FiltrosEmpleados>) => void
  resetFiltros: () => void
}

const DEFAULT_FILTROS: FiltrosEmpleados = {
  search: '',
  estado: 'ACTIVO',
  tipo_contrato: '',
  cargo: '',
  centro_costos: '',
  page: 1,
  page_size: 20,
}

export const useFiltrosEmpleadosStore = create<FiltrosEmpleadosStore>()((set) => ({
  filtros: DEFAULT_FILTROS,
  setFiltros: (partial) =>
    set((s) => ({ filtros: { ...s.filtros, ...partial, page: partial.page ?? 1 } })),
  resetFiltros: () => set({ filtros: DEFAULT_FILTROS }),
}))

export function useFiltrosEmpleados() {
  return useFiltrosEmpleadosStore(
    useShallow((s) => ({
      filtros: s.filtros,
      setFiltros: s.setFiltros,
      resetFiltros: s.resetFiltros,
    })),
  )
}
