import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { ListarNotasParams } from '../types'

type FiltrosNotas = ListarNotasParams & {
  setFiltros: (f: Partial<ListarNotasParams>) => void
  resetFiltros: () => void
}

const DEFAULT: ListarNotasParams = { page: 1, page_size: 20 }

export const useNotasFiltrosStore = create<FiltrosNotas>()(
  persist(
    (set) => ({
      ...DEFAULT,
      setFiltros: (f) => set((prev) => ({ ...prev, ...f, page: 1 })),
      resetFiltros: () => set(DEFAULT),
    }),
    {
      name: 'gesprecon.dian.filtros_notas',
      storage: {
        getItem: (key) => {
          const raw = sessionStorage.getItem(key)
          return raw ? (JSON.parse(raw) as ReturnType<typeof JSON.parse>) : null
        },
        setItem: (key, value) => sessionStorage.setItem(key, JSON.stringify(value)),
        removeItem: (key) => sessionStorage.removeItem(key),
      },
    },
  ),
)
