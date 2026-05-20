import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { ListarDocumentosParams } from '../types'

type FiltrosDocumentos = ListarDocumentosParams & {
  setFiltros: (f: Partial<ListarDocumentosParams>) => void
  resetFiltros: () => void
}

const DEFAULT: ListarDocumentosParams = { page: 1, page_size: 20 }

export const useDocumentosFiltrosStore = create<FiltrosDocumentos>()(
  persist(
    (set) => ({
      ...DEFAULT,
      setFiltros: (f) => set((prev) => ({ ...prev, ...f, page: 1 })),
      resetFiltros: () => set(DEFAULT),
    }),
    {
      name: 'gesprecon.dian.filtros_documentos',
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
