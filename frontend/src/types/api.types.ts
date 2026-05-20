/**
 * Tipos centralizados para respuestas de API y errores
 *
 * Este archivo contiene tipos reutilizables para todas las interacciones con la API
 * ayudando a eliminar el uso de `any` en el proyecto.
 */

import { logger } from '@/utils/logger';

/**
 * Respuesta genérica de la API
 */
export interface ApiResponse<T = unknown> {
  data?: T;
  message?: string;
  success?: boolean;
  errors?: Record<string, string[]>;
  timestamp?: string;
}

/**
 * Respuesta paginada de la API
 */
export interface PaginatedResponse<T> {
  count: number;
  next?: string | null;
  previous?: string | null;
  results: T[];
}

/**
 * Error de API estándar
 */
export interface ApiError {
  message: string;
  code?: string;
  details?: Record<string, string[]>;
  field_errors?: Record<string, string>;
}

/**
 * Type guard para verificar si un error es de API
 */
export function isApiError(error: unknown): error is ApiError {
  return (
    typeof error === 'object' &&
    error !== null &&
    'message' in error
  );
}

/**
 * Type guard para verificar si un error es de Axios
 */
export function isAxiosError(error: unknown): error is { response?: { data?: ApiError } } {
  return (
    typeof error === 'object' &&
    error !== null &&
    'response' in error
  );
}

/**
 * Type guard para verificar si un error es de Error nativo
 */
export function isError(error: unknown): error is Error {
  return error instanceof Error;
}

/**
 * Manejador estándar de errores de API
 * Retorna el mensaje de error formateado
 */
export function getApiErrorMessage(error: unknown): string {
  // Error de Axios con datos de la API
  if (isAxiosError(error) && error.response?.data) {
    const apiError = error.response.data as ApiError;
    return apiError.message || apiError.field_errors
      ? Object.values(apiError.field_errors).join(', ')
      : 'Error desconocido';
  }

  // Error de API simple
  if (isApiError(error)) {
    return (error as ApiError).message || 'Error desconocido';
  }

  // Error nativo de JavaScript
  if (isError(error)) {
    return error.message;
  }

  // Error genérico
  return 'Error inesperado al procesar la solicitud';
}

/**
 * Manejador de errores para componentes React
 * Muestra toast con el mensaje de error
 */
export function handleApiError(
  error: unknown,
  options: {
    toast?: boolean;
    log?: boolean;
  defaultMessage?: string;
  onError?: (message: string) => void;
  } = {}
): void {
  const { toast: showToast = true, log: shouldLog = true, defaultMessage, onError } = options;

  const message = getApiErrorMessage(error) || defaultMessage || 'Error inesperado';

  if (shouldLog) {
    logger.error('API Error:', error);
  }

  if (onError) {
    onError(message);
  }

  // Solo mostrar toast si está disponible (evitar problemas en tests)
  if (showToast && typeof window !== 'undefined') {
    // Importar toast dinámicamente para evitar problemas de dependencias circulares
    import('sonner').then(({ toast }) => {
      toast.error(message);
    });
  }
}
