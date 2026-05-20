import axios from 'axios'
import { addTenantHeader }   from './interceptors/tenant'
import { addCorrelationId }  from './interceptors/correlation'
import { addTraceContext }   from './interceptors/trace'
import { proactiveRefresh }  from './interceptors/proactive-refresh'
import { handle401WithRefresh } from './interceptors/refresh-queue'
import { mapToProblemDetails }  from './interceptors/error-mapping'

/**
 * Única instancia Axios de comercial-ui (§5.2 F-Frontend).
 *
 * Orden de request interceptors:
 *   1. proactiveRefresh  — renueva token si TTL < 60 s
 *   2. addTenantHeader   — X-Tenant-ID
 *   3. addCorrelationId  — X-Correlation-ID (por pestaña)
 *   4. addTraceContext   — traceparent W3C por request
 *
 * Orden de response interceptors (inverso al stack):
 *   1. handle401WithRefresh — cola de refresh ante 401
 *   2. mapToProblemDetails  — normaliza errores a RFC 7807
 */
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  timeout: 30_000,
  withCredentials: true,        // cookies HttpOnly viajan (obligatorio)
  headers: { 'Content-Type': 'application/json' },
  paramsSerializer: {
    // Arrays → coma separada: tipos=CC,NIT  (no tipos[]=CC&tipos[]=NIT)
    serialize: (params) =>
      Object.entries(params)
        .filter(([, v]) => v !== undefined && v !== null && v !== '')
        .map(([k, v]) =>
          Array.isArray(v)
            ? `${encodeURIComponent(k)}=${v.map(encodeURIComponent).join(',')}`
            : `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`,
        )
        .join('&'),
  },
})

// ── Request interceptors ───────────────────────────────────────────────────

api.interceptors.request.use(proactiveRefresh)
api.interceptors.request.use(addTenantHeader)
api.interceptors.request.use(addCorrelationId)
api.interceptors.request.use(addTraceContext)

// ── Response interceptors ──────────────────────────────────────────────────

api.interceptors.response.use(undefined, handle401WithRefresh)
api.interceptors.response.use(undefined, mapToProblemDetails)
