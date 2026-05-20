import { create } from 'zustand'
import { useShallow } from 'zustand/shallow'

// ── Tipos del wizard de facturación ───────────────────────────────────────

export type PasoWizard = 'cliente' | 'items' | 'revision' | 'confirmado'

export type ItemFactura = {
  descripcion: string
  cantidad: number
  precio_unitario: number
  subtotal: number
}

export type WizardFacturaState = {
  paso:      PasoWizard
  clienteId: string | null
  items:     ItemFactura[]
  notas:     string
  total:     number
}

type WizardFacturaStore = WizardFacturaState & {
  setPaso:      (p: PasoWizard)    => void
  setClienteId: (id: string)       => void
  addItem:      (item: ItemFactura) => void
  removeItem:   (index: number)    => void
  updateItem:   (index: number, partial: Partial<ItemFactura>) => void
  setNotas:     (n: string)        => void
  reset:        ()                 => void
}

const INITIAL: WizardFacturaState = {
  paso:      'cliente',
  clienteId: null,
  items:     [],
  notas:     '',
  total:     0,
}

function calcTotal(items: ItemFactura[]) {
  return items.reduce((acc, i) => acc + i.subtotal, 0)
}

/**
 * Borrador del wizard de facturación.
 * No se persiste (solo en sesión de navegación).
 */
export const useWizardFacturaStore = create<WizardFacturaStore>((set) => ({
  ...INITIAL,
  setPaso:      (paso) => set({ paso }),
  setClienteId: (clienteId) => set({ clienteId }),
  addItem: (item) =>
    set((s) => {
      const items = [...s.items, item]
      return { items, total: calcTotal(items) }
    }),
  removeItem: (index) =>
    set((s) => {
      const items = s.items.filter((_, i) => i !== index)
      return { items, total: calcTotal(items) }
    }),
  updateItem: (index, partial) =>
    set((s) => {
      const items = s.items.map((it, i) => {
        if (i !== index) return it
        const updated = { ...it, ...partial }
        updated.subtotal = updated.cantidad * updated.precio_unitario
        return updated
      })
      return { items, total: calcTotal(items) }
    }),
  setNotas: (notas) => set({ notas }),
  reset:    () => set(INITIAL),
}))

export function useWizardFactura() {
  return useWizardFacturaStore(
    useShallow((s) => ({
      paso:      s.paso,
      clienteId: s.clienteId,
      items:     s.items,
      total:     s.total,
      setPaso:   s.setPaso,
      reset:     s.reset,
    })),
  )
}
