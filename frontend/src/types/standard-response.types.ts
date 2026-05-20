/**
 * Tipos para respuestas estándar de la API
 *
 * Se usa en conjunto con api.types.ts para tipar correctamente
 * las respuestas de los servicios.
 */

/**
 * Respuesta estándar de la API con datos
 */
export interface StandardApiResponse<T = unknown> {
  success: boolean;
  data: T;
  message: string;
}

/**
 * Respuesta estándar sin datos (para delete, etc)
 */
export interface StandardApiEmptyResponse {
  success: boolean;
  message: string;
}

/**
 * Respuesta de éxito para operaciones que no retornan datos
 */
export interface SuccessResponse {
  success: boolean;
  message: string;
}

/**
 * Helper para crear el tipo de respuesta con datos
 */
export type ApiResponseWithData<T> = StandardApiResponse<T>;

/**
 * Helper para crear el tipo de respuesta sin datos
 */
export type ApiResponseEmpty = StandardApiEmptyResponse;
