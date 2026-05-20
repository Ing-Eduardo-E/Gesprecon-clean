import type { AxiosError } from 'axios'
import type { ProblemDetails } from '@/types'

function mapStatusToTitle(status: number | undefined): string {
  switch (status) {
    case 400: return 'Solicitud inválida'
    case 401: return 'No autenticado'
    case 403: return 'Sin permiso'
    case 404: return 'Recurso no encontrado'
    case 409: return 'Conflicto de estado'
    case 422: return 'Error de validación'
    case 429: return 'Demasiadas solicitudes'
    case 500: return 'Error interno del servidor'
    case 502: return 'Servicio no disponible'
    case 503: return 'Servicio en mantenimiento'
    default:  return 'Error desconocido'
  }
}

/**
 * Normaliza cualquier AxiosError a ProblemDetails RFC 7807 (§5.3.6 F-Frontend).
 * Nunca propaga el objeto AxiosError crudo a la UI.
 */
export function mapToProblemDetails(error: AxiosError) {
  const data = error.response?.data as Partial<ProblemDetails> | undefined
  const correlationId = error.config?.headers?.['X-Correlation-ID'] as string | undefined

  const problem: ProblemDetails & { correlation_id?: string } = {
    type: data?.type ?? 'about:blank',
    title: data?.title ?? mapStatusToTitle(error.response?.status),
    status: error.response?.status ?? 0,
    detail: data?.detail ?? error.message,
    instance: data?.instance,
    errors: data?.errors,
    correlation_id: correlationId,
  }

  return Promise.reject(problem)
}
