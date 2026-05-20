import type { InternalAxiosRequestConfig } from 'axios'
import { logger } from '@/shared/lib/logger'

const PROACTIVE_WINDOW_MS = 60_000
const EXPIRY_KEY = 'gesprecon.token_expiry'

let refreshSingleton: Promise<void> | null = null

async function refreshTokenSingleton(): Promise<void> {
  if (refreshSingleton) return refreshSingleton
  refreshSingleton = (async () => {
    const { api } = await import('../axios')
    await api.post('/v1/auth/refresh', null)
    const newExpiry = Date.now() + 15 * 60 * 1000
    localStorage.setItem(EXPIRY_KEY, String(newExpiry))
  })()
  try {
    await refreshSingleton
  } finally {
    refreshSingleton = null
  }
}

/**
 * Refresh proactivo si el token vence en menos de 60 s (§5.3.4 F-Frontend).
 */
export async function proactiveRefresh(config: InternalAxiosRequestConfig) {
  const expiryStr = localStorage.getItem(EXPIRY_KEY)
  if (!expiryStr) return config

  const timeUntilExpiry = parseInt(expiryStr) - Date.now()
  if (timeUntilExpiry < PROACTIVE_WINDOW_MS) {
    try {
      await refreshTokenSingleton()
    } catch (err) {
      // Si falla, el interceptor de response manejará el 401
      logger.debug('Proactive refresh failed, letting 401 handler take over', err)
    }
  }
  return config
}
