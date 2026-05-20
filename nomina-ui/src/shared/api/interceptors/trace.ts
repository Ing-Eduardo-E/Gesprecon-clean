import type { InternalAxiosRequestConfig } from 'axios'
import { v4 as uuid } from 'uuid'

/**
 * Genera un traceparent W3C Trace Context v0.
 * Formato: 00-<traceId>-<parentId>-01
 */
function genTraceparent(): string {
  const traceId = uuid().replace(/-/g, '')
  const parentId = uuid().replace(/-/g, '').slice(0, 16)
  return `00-${traceId}-${parentId}-01`
}

export function addTraceContext(
  config: InternalAxiosRequestConfig,
): InternalAxiosRequestConfig {
  if (!config.headers['traceparent']) {
    config.headers['traceparent'] = genTraceparent()
  }
  return config
}
