import type { InternalAxiosRequestConfig } from 'axios'
import { useTenantStore } from '@/shared/stores/tenant-store'

export function addTenantHeader(config: InternalAxiosRequestConfig): InternalAxiosRequestConfig {
  const tenant = useTenantStore.getState().tenant
  if (tenant?.id) {
    config.headers['X-Tenant-ID'] = String(tenant.id)
  }
  return config
}
