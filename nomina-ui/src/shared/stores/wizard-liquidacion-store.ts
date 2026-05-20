import { create } from 'zustand'
import { useShallow } from 'zustand/react/shallow'

/** Pasos del wizard de liquidación de período */
export type PasoLiquidacion =
  | 'configuracion'
  | 'empleados'
  | 'conceptos'
  | 'calculo'
  | 'revision'
  | 'aprobacion'

type WizardLiquidacionStore = {
  pasoActual: PasoLiquidacion
  periodoId: number | null
  setPasoActual: (paso: PasoLiquidacion) => void
  setPeriodoId: (id: number) => void
  resetWizard: () => void
}

export const useWizardLiquidacionStore = create<WizardLiquidacionStore>()((set) => ({
  pasoActual: 'configuracion',
  periodoId: null,
  setPasoActual: (paso) => set({ pasoActual: paso }),
  setPeriodoId: (id) => set({ periodoId: id }),
  resetWizard: () => set({ pasoActual: 'configuracion', periodoId: null }),
}))

export function useWizardLiquidacion() {
  return useWizardLiquidacionStore(
    useShallow((s) => ({
      pasoActual: s.pasoActual,
      periodoId: s.periodoId,
      setPasoActual: s.setPasoActual,
      setPeriodoId: s.setPeriodoId,
      resetWizard: s.resetWizard,
    })),
  )
}
