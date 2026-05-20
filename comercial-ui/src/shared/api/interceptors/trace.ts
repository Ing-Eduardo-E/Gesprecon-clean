import { v4 as uuid } from 'uuid'
import type { InternalAxiosRequestConfig } from 'axios'

/**
 * Genera un traceparent W3C TraceContext por request (§5.3.3 F-Frontend).
 * Formato: 00-<traceId 32hex>-<spanId 16hex>-01
 */
function genTraceparent(): string {
  const traceId = (uuid().replace(/-/g, '') + uuid().replace(/-/g, '')).slice(0, 32)
  const spanId = uuid().replace(/-/g, '').slice(0, 16)
  return `00-${traceId}-${spanId}-01`
}

export function addTraceContext(config: InternalAxiosRequestConfig) {
  if (!config.headers['traceparent']) {
    config.headers['traceparent'] = genTraceparent()
  }
  return config
}
