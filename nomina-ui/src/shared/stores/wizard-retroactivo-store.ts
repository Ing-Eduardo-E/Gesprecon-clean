import { create } from 'zustand'
import { useShallow } from 'zustand/react/shallow'

export type PasoRetroactivo = 'parametros' | 'empleados' | 'diferencias' | 'confirmacion'

type WizardRetroactivoStore = {
  pasoActual: PasoRetroactivo
  retroactivoId: number | null
  setPasoActual: (paso: PasoRetroactivo) => void
  setRetroactivoId: (id: number) => void
  resetWizard: () => void
}

export const useWizardRetroactivoStore = create<WizardRetroactivoStore>()((set) => ({
  pasoActual: 'parametros',
  retroactivoId: null,
  setPasoActual: (paso) => set({ pasoActual: paso }),
  setRetroactivoId: (id) => set({ retroactivoId: id }),
  resetWizard: () => set({ pasoActual: 'parametros', retroactivoId: null }),
}))

export function useWizardRetroactivo() {
  return useWizardRetroactivoStore(
    useShallow((s) => ({
      pasoActual: s.pasoActual,
      retroactivoId: s.retroactivoId,
      setPasoActual: s.setPasoActual,
      setRetroactivoId: s.setRetroactivoId,
      resetWizard: s.resetWizard,
    })),
  )
}
