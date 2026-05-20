import axios, { type AxiosError } from 'axios'

interface ApiErrorResponse {
  detail?: string
  error?: string
  message?: string
  non_field_errors?: string[]
}

/**
 * Extrae un mensaje de error legible de cualquier tipo de error.
 * Soporta AxiosError con respuestas de la API, Error nativo y strings.
 */
export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = (error as AxiosError<ApiErrorResponse>).response?.data
    if (data) {
      if (typeof data === 'string') return data
      if (data.detail) return data.detail
      if (data.error) return data.error
      if (data.message) return data.message
      if (data.non_field_errors) return data.non_field_errors.join(', ')
    }
    return error.message
  }
  if (error instanceof Error) return error.message
  if (typeof error === 'string') return error
  return 'Error desconocido'
}
