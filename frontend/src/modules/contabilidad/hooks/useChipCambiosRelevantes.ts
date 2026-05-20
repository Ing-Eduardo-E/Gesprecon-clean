import { useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'

import ContabilidadService, { descargarBlob } from '../services/contabilidad.service'
import type {
  ParamsCambiosRelevantes,
  DetectarCambiosResponse,
  GenerarCGN2025005Response,
} from '../types/chip-cambios-relevantes.types'

export function useDetectarCambios() {
  return useMutation<DetectarCambiosResponse, unknown, ParamsCambiosRelevantes>({
    mutationFn: (params) => ContabilidadService.detectarCambiosRelevantes(params),
    onError: (error) => {
      const mensaje = extraerMensajeError(error) ?? 'Error detectando cambios'
      toast.error(mensaje)
    },
  })
}

export function useGenerarCGN2025005() {
  return useMutation<GenerarCGN2025005Response, unknown, ParamsCambiosRelevantes>({
    mutationFn: (params) => ContabilidadService.generarCGN2025005(params),
    onSuccess: (data) => {
      if (data.archivo) {
        const blob = new Blob([data.archivo], { type: 'text/plain;charset=utf-8' })
        descargarBlob(blob, data.nombre_archivo)
        toast.success(`Archivo generado: ${data.nombre_archivo} (${data.registros_count} registros)`)
      } else {
        toast.info(data.message ?? 'Sin cambios significativos para exportar')
      }
    },
    onError: (error) => {
      const mensaje = extraerMensajeError(error) ?? 'Error generando CGN2025_005'
      toast.error(mensaje)
    },
  })
}

function extraerMensajeError(error: unknown): string | null {
  if (typeof error === 'object' && error !== null && 'response' in error) {
    const resp = (error as { response?: { data?: { error?: string; detail?: string } } }).response
    return resp?.data?.error ?? resp?.data?.detail ?? null
  }
  return null
}
