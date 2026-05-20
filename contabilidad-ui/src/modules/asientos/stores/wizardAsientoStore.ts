import { create } from 'zustand'
import { useShallow } from 'zustand/react/shallow'

export type DetalleWizard = {
  id: string // uuid local, no persistido
  cuenta_id: number | null
  cuenta_codigo: string
  cuenta_nombre: string
  descripcion: string
  debito: string
  credito: string
}

export type CabeceraWizard = {
  tipo: string
  fecha: string
  descripcion: string
  periodo_id: number | null
}

type WizardAsientoState = {
  cabecera: CabeceraWizard
  detalles: DetalleWizard[]
  // computed helpers
  totalDebito: () => string
  totalCredito: () => string
  cuadrado: () => boolean
  // actions
  setCabecera: (patch: Partial<CabeceraWizard>) => void
  addDetalle: () => void
  updateDetalle: (id: string, patch: Partial<DetalleWizard>) => void
  removeDetalle: (id: string) => void
  reset: () => void
}

const emptyDetalle = (): DetalleWizard => ({
  id: crypto.randomUUID(),
  cuenta_id: null,
  cuenta_codigo: '',
  cuenta_nombre: '',
  descripcion: '',
  debito: '0',
  credito: '0',
})

const initialCabecera: CabeceraWizard = {
  tipo: 'MANUAL',
  fecha: new Date().toISOString().slice(0, 10),
  descripcion: '',
  periodo_id: null,
}

export const useWizardAsientoStore = create<WizardAsientoState>((set, get) => ({
  cabecera: { ...initialCabecera },
  detalles: [emptyDetalle(), emptyDetalle()],

  totalDebito: () => {
    const sum = get().detalles.reduce((acc, d) => acc + parseFloat(d.debito || '0'), 0)
    return sum.toFixed(2)
  },
  totalCredito: () => {
    const sum = get().detalles.reduce((acc, d) => acc + parseFloat(d.credito || '0'), 0)
    return sum.toFixed(2)
  },
  cuadrado: () => {
    const td = parseFloat(get().totalDebito())
    const tc = parseFloat(get().totalCredito())
    return td > 0 && Math.abs(td - tc) < 0.005
  },

  setCabecera: (patch) =>
    set((s) => ({ cabecera: { ...s.cabecera, ...patch } })),

  addDetalle: () =>
    set((s) => ({ detalles: [...s.detalles, emptyDetalle()] })),

  updateDetalle: (id, patch) =>
    set((s) => ({
      detalles: s.detalles.map((d) => (d.id === id ? { ...d, ...patch } : d)),
    })),

  removeDetalle: (id) =>
    set((s) => ({
      detalles: s.detalles.filter((d) => d.id !== id),
    })),

  reset: () =>
    set({ cabecera: { ...initialCabecera }, detalles: [emptyDetalle(), emptyDetalle()] }),
}))

/** Hook de acceso reducido con shallow para evitar re-renders */
export function useWizardAsiento() {
  return useWizardAsientoStore(
    useShallow((s) => ({
      cabecera: s.cabecera,
      detalles: s.detalles,
      totalDebito: s.totalDebito,
      totalCredito: s.totalCredito,
      cuadrado: s.cuadrado,
      setCabecera: s.setCabecera,
      addDetalle: s.addDetalle,
      updateDetalle: s.updateDetalle,
      removeDetalle: s.removeDetalle,
      reset: s.reset,
    })),
  )
}
