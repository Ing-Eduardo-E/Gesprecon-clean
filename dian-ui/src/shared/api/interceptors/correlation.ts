import type { InternalAxiosRequestConfig } from 'axios'
import { v4 as uuid } from 'uuid'

const KEY = 'gesprecon.correlation_id'

export function addCorrelationId(
  config: InternalAxiosRequestConfig,
): InternalAxiosRequestConfig {
  let id = sessionStorage.getItem(KEY)
  if (!id) {
    id = uuid()
    sessionStorage.setItem(KEY, id)
  }
  config.headers['X-Correlation-ID'] = id
  return config
}
