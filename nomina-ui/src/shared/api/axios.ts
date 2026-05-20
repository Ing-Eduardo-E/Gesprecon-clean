import axios from 'axios'
import { addTenantHeader } from './interceptors/tenant'
import { addCorrelationId } from './interceptors/correlation'
import { addTraceContext } from './interceptors/trace'
import { proactiveRefresh } from './interceptors/proactive-refresh'
import { handle401WithRefresh } from './interceptors/refresh-queue'
import { mapToProblemDetails } from './interceptors/error-mapping'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  timeout: 30_000,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
  paramsSerializer: {
    serialize: (params: Record<string, unknown>) =>
      Object.entries(params)
        .filter(([, v]) => v !== undefined && v !== null && v !== '')
        .map(([k, v]) =>
          Array.isArray(v)
            ? `${encodeURIComponent(k)}=${v.map(String).map(encodeURIComponent).join(',')}`
            : `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`,
        )
        .join('&'),
  },
})

// Orden de interceptores de request (se ejecutan LIFO):
// proactiveRefresh → addTenantHeader → addCorrelationId → addTraceContext
api.interceptors.request.use(proactiveRefresh)
api.interceptors.request.use(addTenantHeader)
api.interceptors.request.use(addCorrelationId)
api.interceptors.request.use(addTraceContext)

// Response: primero handle401, luego mapeo de errores
api.interceptors.response.use(undefined, handle401WithRefresh)
api.interceptors.response.use(undefined, mapToProblemDetails)
