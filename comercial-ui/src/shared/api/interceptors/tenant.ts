import type { InternalAxiosRequestConfig } from 'axios'
import { useTenantStore } from '@/shared/stores/tenant-store'

/**
 * Inyecta X-Tenant-ID en cada request (§5.3.1 F-Frontend).
 * Sin el header el backend devuelve 403.
 */
export function addTenantHeader(config: InternalAxiosRequestConfig) {
  const tenant = useTenantStore.getState().tenant
  if (tenant?.id) {
    config.headers['X-Tenant-ID'] = tenant.id
  }
  return config
}
