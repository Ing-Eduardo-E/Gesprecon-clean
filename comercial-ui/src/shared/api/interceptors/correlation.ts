import { v4 as uuid } from 'uuid'
import type { InternalAxiosRequestConfig } from 'axios'

const KEY = 'gesprecon.correlation_id'

/**
 * Asigna un correlation ID por pestaña (§5.3.2 F-Frontend).
 * Persiste en sessionStorage para encadenar logs frontend ↔ backend.
 */
export function addCorrelationId(config: InternalAxiosRequestConfig) {
  let id = sessionStorage.getItem(KEY)
  if (!id) {
    id = uuid()
    sessionStorage.setItem(KEY, id)
  }
  config.headers['X-Correlation-ID'] = id
  return config
}
