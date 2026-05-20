import { create } from 'zustand'
import { useShallow } from 'zustand/react/shallow'

type EstadoExportacion = 'PENDING' | 'RUNNING' | 'DONE' | 'ERROR'

type ExportacionState = {
  jobId: string | null
  status: EstadoExportacion | null
  urlDescarga: string | null
  startedAt: string | null
  // actions
  setJob: (jobId: string) => void
  setStatus: (status: EstadoExportacion, urlDescarga?: string | null) => void
  reset: () => void
}

export const useExportacionStore = create<ExportacionState>()((set) => ({
  jobId: null,
  status: null,
  urlDescarga: null,
  startedAt: null,
  setJob: (jobId) =>
    set({ jobId, status: 'PENDING', urlDescarga: null, startedAt: new Date().toISOString() }),
  setStatus: (status, urlDescarga = null) => set({ status, urlDescarga }),
  reset: () => set({ jobId: null, status: null, urlDescarga: null, startedAt: null }),
}))

export function useExportacion() {
  return useExportacionStore(
    useShallow((s) => ({
      jobId: s.jobId,
      status: s.status,
      urlDescarga: s.urlDescarga,
      startedAt: s.startedAt,
      setJob: s.setJob,
      setStatus: s.setStatus,
      reset: s.reset,
    })),
  )
}
