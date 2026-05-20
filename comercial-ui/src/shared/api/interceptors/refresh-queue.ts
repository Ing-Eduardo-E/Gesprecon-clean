import type { AxiosError } from 'axios'
import { logger } from '@/shared/lib/logger'

let isRefreshing = false
let pendingQueue: Array<() => void> = []

function redirectToLogin() {
  const iamUrl = import.meta.env.VITE_IAM_URL
  const loginUrl = `${iamUrl}/auth/login?redirect=${encodeURIComponent(window.location.href)}`
  window.location.replace(loginUrl)
}

/**
 * Cola de refresh: cuando varias requests caen en 401 simultáneamente,
 * se hace UN solo refresh y se reintentan todas (§5.3.5 F-Frontend).
 */
export async function handle401WithRefresh(error: AxiosError) {
  if (error.response?.status !== 401) return Promise.reject(error)
  if (error.config?.url?.includes('/auth/')) return Promise.reject(error)  // evitar recursión

  if (isRefreshing) {
    return new Promise<void>((resolve, reject) => {
      pendingQueue.push(async () => {
        try {
          const { api } = await import('../axios')
          resolve(await api.request(error.config!))
        } catch (e) {
          reject(e)
        }
      })
    })
  }

  isRefreshing = true
  try {
    const { api } = await import('../axios')
    await api.post('/v1/auth/refresh', null)
    pendingQueue.forEach((cb) => cb())
    pendingQueue = []
    return api.request(error.config!)
  } catch (refreshError) {
    pendingQueue = []
    logger.warn('Refresh falló — redirigiendo a login')
    redirectToLogin()
    return Promise.reject(refreshError)
  } finally {
    isRefreshing = false
  }
}
