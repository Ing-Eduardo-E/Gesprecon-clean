import { create } from 'zustand'
import { useShallow } from 'zustand/react/shallow'

type CalculoPeriodoStore = {
  /** ID del período en cálculo */
  periodoId: number | null
  /** Progreso de 0 a 100 */
  progreso: number
  /** Estado del cálculo */
  estado: 'idle' | 'calculando' | 'completado' | 'error'
  /** Mensaje de error si estado === 'error' */
  errorMsg: string | null

  iniciarCalculo: (periodoId: number) => void
  actualizarProgreso: (progreso: number) => void
  completarCalculo: () => void
  fallarCalculo: (msg: string) => void
  resetCalculo: () => void
}

export const useCalculoPeriodoStore = create<CalculoPeriodoStore>()((set) => ({
  periodoId: null,
  progreso: 0,
  estado: 'idle',
  errorMsg: null,

  iniciarCalculo: (periodoId) => set({ periodoId, progreso: 0, estado: 'calculando', errorMsg: null }),
  actualizarProgreso: (progreso) => set({ progreso }),
  completarCalculo: () => set({ progreso: 100, estado: 'completado' }),
  fallarCalculo: (msg) => set({ estado: 'error', errorMsg: msg }),
  resetCalculo: () => set({ periodoId: null, progreso: 0, estado: 'idle', errorMsg: null }),
}))

export function useCalculoPeriodo() {
  return useCalculoPeriodoStore(
    useShallow((s) => ({
      periodoId: s.periodoId,
      progreso: s.progreso,
      estado: s.estado,
      errorMsg: s.errorMsg,
      iniciarCalculo: s.iniciarCalculo,
      actualizarProgreso: s.actualizarProgreso,
      completarCalculo: s.completarCalculo,
      fallarCalculo: s.fallarCalculo,
      resetCalculo: s.resetCalculo,
    })),
  )
}
