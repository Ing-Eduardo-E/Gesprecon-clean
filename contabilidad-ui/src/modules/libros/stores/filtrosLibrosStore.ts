import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { useShallow } from 'zustand/react/shallow'

type FiltrosLibrosState = {
  cuentaId: number | null
  fechaDesde: string
  fechaHasta: string
  vigenciaId: number | null
  // actions
  setFiltros: (patch: Partial<Omit<FiltrosLibrosState, 'setFiltros' | 'resetFiltros'>>) => void
  resetFiltros: () => void
}

const initial = {
  cuentaId: null,
  fechaDesde: '',
  fechaHasta: '',
  vigenciaId: null,
}

export const useFiltrosLibrosStore = create<FiltrosLibrosState>()(
  persist(
    (set) => ({
      ...initial,
      setFiltros: (patch) => set((s) => ({ ...s, ...patch })),
      resetFiltros: () => set({ ...initial }),
    }),
    {
      name: 'gesprecon.libros.filtros',
      storage: {
        getItem: (key) => {
          const v = sessionStorage.getItem(key)
          return v ? JSON.parse(v) : null
        },
        setItem: (key, value) => sessionStorage.setItem(key, JSON.stringify(value)),
        removeItem: (key) => sessionStorage.removeItem(key),
      },
    },
  ),
)

export function useFiltrosLibros() {
  return useFiltrosLibrosStore(
    useShallow((s) => ({
      cuentaId: s.cuentaId,
      fechaDesde: s.fechaDesde,
      fechaHasta: s.fechaHasta,
      vigenciaId: s.vigenciaId,
      setFiltros: s.setFiltros,
      resetFiltros: s.resetFiltros,
    })),
  )
}
