// Servicio de autenticación para GESPRECON - Versión 2025
import type {
  LoginCredentials,
  LoginResponse,
  BackendLoginResponse,
  User,
  ChangePasswordCredentials,
  FirstLoginPasswordChangeCredentials,
  PasswordRecoveryResponse
} from '../types/auth.types'
import { setTokenExpiry } from '@/services/api'
import { logger } from '@/utils/logger'

const API_BASE_URL = `${import.meta.env.VITE_API_URL || 'http://localhost:8000/api'}/auth`

// Error HTTP genérico que preserva el status code para lógica de retry
export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

// Error especializado para cambio de contraseña que preserva errores por campo
export class PasswordChangeError extends Error {
  /** Errores indexados por nombre de campo del formulario */
  fieldErrors: Record<string, string[]>

  constructor(message: string, fieldErrors: Record<string, string[]>) {
    super(message)
    this.name = 'PasswordChangeError'
    this.fieldErrors = fieldErrors
  }
}

// CRÍTICO: Lista de campos sensibles que NO deben ser almacenados.
// Usa exact-match (Set.has) para evitar falsos positivos con subcadenas.
// Ejemplo evitado: 'last_password_change' NO debe coincidir con 'password'.
const SENSITIVE_FIELDS = new Set([
  'password',
  'password_temp',
  'temp_password',
  'old_password',
  'new_password',
  'current_password',
  'token',
  'access_token',
  'refresh_token',
  'secret',
  'api_key',
  'private_key',
])

// CRÍTICO: Sanitizar datos del usuario antes de almacenar
function sanitizeUser(user: Record<string, unknown>): User {
  if (!user || typeof user !== 'object') {
    return user as User
  }

  const sanitized: Record<string, unknown> = {}

  for (const key in user) {
    // Exact-match: solo filtrar si el nombre completo del campo está en la lista
    if (SENSITIVE_FIELDS.has(key.toLowerCase())) {
      logger.warn(`[AUTH] Campo sensible filtrado: ${key}`)
      continue
    }

    // Sanitizar valores string para prevenir XSS
    if (typeof user[key] === 'string') {
      sanitized[key] = user[key]
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#x27;')
    } else {
      sanitized[key] = user[key]
    }
  }

  return sanitized as User
}

class ApiHelper {
  async post<T>(endpoint: string, data: unknown, token: string | null = null): Promise<T> {
    const fullUrl = `${API_BASE_URL}${endpoint}`

    const headers: HeadersInit = {
      'Content-Type': 'application/json',
    }
    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }

    const response = await fetch(fullUrl, {
      method: 'POST',
      headers,
      credentials: 'include',  // SEGURIDAD: envía/recibe cookies HttpOnly
      body: JSON.stringify(data),
    })

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({
        message: 'Error de red o respuesta no válida.'
      }))

      // Personalizar mensajes de error para que sean más amigables
      let friendlyMessage = errorData.detail || errorData.message || errorData.error || `Error ${response.status}`

      // Casos específicos de error
      if (response.status === 401) {
        // Si el mensaje contiene información específica sobre empresa, mantenerlo
        const lowerMessage = friendlyMessage.toLowerCase()

        if ((lowerMessage.includes('empresa') &&
            (lowerMessage.includes('desactivada') ||
             lowerMessage.includes('temporalmente') ||
             lowerMessage.includes('inactiva'))) ||
            lowerMessage.includes('soporte@gesprecon.com')) {
          // El mensaje del backend es específico y amigable, lo mantenemos tal como está
        } else if (lowerMessage.includes('bloqueado') || lowerMessage.includes('bloqueada') || lowerMessage.includes('demasiados intentos')) {
          // Mensaje de bloqueo de cuenta — mantener tal como está para que el usuario sepa qué ocurre
          // No reemplazar con mensaje genérico
        } else if (lowerMessage.includes('credenciales')) {
          friendlyMessage = 'Las credenciales proporcionadas no son válidas. Verifique su email y contraseña.'
        } else {
          friendlyMessage = 'Email o contraseña incorrectos. Por favor, verifique sus datos e intente nuevamente.'
        }
      } else if (response.status === 403) {
        friendlyMessage = 'No tiene permisos para acceder a esta funcionalidad.'
      } else if (response.status === 404) {
        friendlyMessage = 'El servicio solicitado no está disponible temporalmente.'
      } else if (response.status >= 500) {
        friendlyMessage = 'Error interno del servidor. Por favor, intente más tarde o contacte al soporte técnico.'
      }

      // Lanzar ApiError preservando el status para lógica de retry
      throw new ApiError(friendlyMessage, response.status)
    }

    // Para endpoints que no devuelven contenido (ej. logout, change password)
    if (response.status === 204 || response.headers.get('Content-Length') === '0') {
      return null as T
    }

    const result = await response.json()
    return result
  }

  async get<T>(endpoint: string, token: string | null = null): Promise<T> {
    const headers: HeadersInit = {}
    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: 'GET',
      headers,
      credentials: 'include',  // SEGURIDAD: envía cookies HttpOnly
    })

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({
        message: 'Error de red o respuesta no válida.'
      }))
      // Lanzar ApiError preservando el status HTTP para lógica de retry
      throw new ApiError(errorData.detail || errorData.message || `Error ${response.status}`, response.status)
    }

    return response.json()
  }
}

const api = new ApiHelper()

// LOCK singleton: evita que llamadas concurrentes al refresh quemen el token
// (p.ej. React 19 StrictMode double-invocation + ROTATE_REFRESH_TOKENS=True)
let _refreshLockPromise: Promise<string | null> | null = null

export const authService = {
  // Autenticación principal
  login: async (credentials: LoginCredentials): Promise<LoginResponse> => {
    const loginData = {
      email: credentials.email,
      password: credentials.password,
      // Enviar al backend para que diferencie la vida del refresh token
      remember_me: credentials.remember_me ?? false,
    }

    const backendResponse = await api.post<BackendLoginResponse>('/login/', loginData)

    // Convertir respuesta del backend a formato del frontend
    // SEGURIDAD: los tokens ahora viajan como HttpOnly cookies — no se guardan en storage
    const frontendResponse: LoginResponse = {
      token: '',  // Ya no se expone el token al frontend
      user: backendResponse.user
    }

    if (backendResponse.user) {
      // Solo guardar datos del usuario (no tokens)
      authService.storeAuthData(frontendResponse, credentials.remember_me)
      // Guardar timestamp de expiración del access_token para refresh proactivo
      // (no el token mismo — solo cuándo expira)
      setTokenExpiry(backendResponse.expires_in)
    }

    return frontendResponse
  },

  logout: async (): Promise<void> => {
    try {
      // El refresh_token viaja automáticamente como cookie HttpOnly
      await api.post('/logout/', {})
    } catch (error) {
      logger.warn('No se pudo notificar al backend sobre el logout:', error)
    }
    authService.clearAllData()
  },

  // Cambio de contraseña
  changePassword: async (credentials: ChangePasswordCredentials): Promise<void> => {
    // SEGURIDAD: Esta app usa HttpOnly cookies — el navegador envía la cookie
    // automáticamente vía credentials:'include'. No adjuntar token en el header.
    // Usamos fetch nativo para poder acceder a la estructura completa del error
    // (el backend devuelve {errors: {campo: [mensajes]}} en respuestas 400).
    const response = await fetch(`${API_BASE_URL}/usuarios/cambiar-password/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({
        current_password: credentials.old_password,
        new_password: credentials.new_password,
      }),
    })

    if (!response.ok) {
      const data = await response.json().catch(() => ({}))

      // Si el backend devuelve errores estructurados por campo, preservarlos
      if (data.errors && typeof data.errors === 'object') {
        const firstMessage = Object.values(data.errors as Record<string, string[]>)
          .flat()[0] ?? 'Error al cambiar la contraseña'
        throw new PasswordChangeError(firstMessage, data.errors as Record<string, string[]>)
      }

      throw new Error(
        data.detail || data.message || data.error || 'Error al cambiar la contraseña'
      )
    }
  },

  firstLoginPasswordChange: async (credentials: FirstLoginPasswordChangeCredentials): Promise<LoginResponse> => {
    const backendResponse = await api.post<BackendLoginResponse>('/usuarios/cambiar-password/', credentials)

    // Convertir respuesta del backend a formato del frontend
    const frontendResponse: LoginResponse = {
      token: backendResponse.access_token,
      user: backendResponse.user
    }

    if (backendResponse.access_token && backendResponse.user) {
      authService.storeAuthData(frontendResponse, true)
    }

    return frontendResponse
  },

  // Recuperación de contraseña
  requestPasswordRecovery: async (email: string): Promise<PasswordRecoveryResponse> => {
    return api.post<PasswordRecoveryResponse>('/recuperacion/solicitar/', { email })
  },

  verifyRecoveryCode: async (email: string, code: string): Promise<PasswordRecoveryResponse> => {
    return api.post<PasswordRecoveryResponse>('/recuperacion/validar-codigo/', {
      email,
      codigo: code
    })
  },

  changePasswordWithToken: async (email: string, codigo: string, newPassword: string): Promise<PasswordRecoveryResponse> => {
    return api.post<PasswordRecoveryResponse>('/recuperacion/restablecer/', {
      email,
      codigo,
      nueva_password: newPassword,
      confirmar_password: newPassword
    })
  },

  resendRecoveryCode: async (email: string): Promise<PasswordRecoveryResponse> => {
    return api.post<PasswordRecoveryResponse>('/recuperacion/solicitar/', { email })
  },

  // Gestión de tokens y datos
  getCurrentUser(): User | null {
    const userStr = localStorage.getItem('user') || sessionStorage.getItem('user')
    if (!userStr) return null

    try {
      return JSON.parse(userStr)
    } catch {
      return null
    }
  },

  setCurrentUser: (user: User): void => {
    // CRÍTICO: Sanitizar datos del usuario antes de almacenar
    const sanitizedUser = sanitizeUser(user)
    const storage = localStorage.getItem('accessToken') ? localStorage : sessionStorage
    storage.setItem('user', JSON.stringify(sanitizedUser))
  },

  getToken: (): string | null => {
    // SEGURIDAD: access_token está en HttpOnly cookie, inaccesible desde JavaScript.
    // Retorna null — el navegador envía la cookie automáticamente en cada petición.
    return null
  },

  getRefreshToken: (): string | null => {
    // SEGURIDAD: refresh_token está en HttpOnly cookie, inaccesible desde JavaScript.
    return null
  },

  isTokenValid: (): boolean => {
    // Con HttpOnly cookies el frontend no puede leer el token para decodificarlo.
    // La validez real la determina el backend en cada petición autenticada.
    // Retorna true si hay datos de usuario en storage (indicador de sesión activa).
    const user = authService.getCurrentUser()
    return user !== null && !!user.email
  },

  storeAuthData: (response: LoginResponse, rememberMe: boolean = false, refreshToken?: string): void => {
    // SEGURIDAD: los tokens JWT están en HttpOnly cookies — solo guardamos datos del usuario
    const sanitizedUser = sanitizeUser(response.user)
    const storage = rememberMe ? localStorage : sessionStorage
    storage.setItem('user', JSON.stringify(sanitizedUser))
    // Guardar timestamp del login para pre-flight proactivo de refresh (ver validateCurrentSession)
    storage.setItem('auth_refreshed_at', String(Date.now()))
    // refreshToken param mantenido para compatibilidad de tipos pero ignorado
    void refreshToken
  },

  clearAllData: (): void => {
    // SEGURIDAD: los tokens están en HttpOnly cookies — solo limpiamos datos de usuario del storage
    const userKeys = ['user', 'auth_refreshed_at', 'token_expiry']
    userKeys.forEach(key => {
      localStorage.removeItem(key)
      sessionStorage.removeItem(key)
    })

    // Limpiar cualquier dato residual de sesiones anteriores
    const cleanStorage = (storage: Storage) => {
      Object.keys(storage).forEach(key => {
        if (key.startsWith('auth_') || key.startsWith('user_') ||
            key.includes('mock')) {
          storage.removeItem(key)
        }
      })
    }
    cleanStorage(localStorage)
    cleanStorage(sessionStorage)
  },

  /**
   * Refrescar access token usando refresh token.
   * THREAD-SAFE: usa un lock singleton para evitar que llamadas concurrentes
   * (p.ej. React StrictMode double-invoke) quemen el refresh_token en backends
   * con ROTATE_REFRESH_TOKENS=True + BLACKLIST_AFTER_ROTATION=True.
   * @returns 'refreshed' si tuvo éxito, null si falló
   */
  refreshAccessToken: async (): Promise<string | null> => {
    // Si ya hay un refresh en vuelo, reusar la misma promesa en lugar
    // de lanzar una segunda petición que blacklistearía el token recién rotado.
    if (_refreshLockPromise) {
      return _refreshLockPromise
    }

    _refreshLockPromise = (async (): Promise<string | null> => {
      try {
        // Con HttpOnly cookies la cookie refresh_token se envía automáticamente.
        await api.post('/refresh/', {})
        // Actualizar timestamp para que el próximo checkAuth no haga otro refresh innecesario
        const storage = localStorage.getItem('user') ? localStorage : sessionStorage
        storage.setItem('auth_refreshed_at', String(Date.now()))
        return 'refreshed'
      } catch (error) {
        logger.error('[AUTHSERVICE] Error al refrescar token:', error)
        authService.clearAllData()
        return null
      } finally {
        _refreshLockPromise = null
      }
    })()

    return _refreshLockPromise
  },

  // Verificación de usuario actual
  validateCurrentSession: async (): Promise<User | null> => {
    // Con HttpOnly cookies, getToken() retorna null siempre.
    // La validez real la determina el backend si la cookie expiró devuelve 401.
    // Flujo optimizado:
    //   1. Si el access_token probablemente expiró (> 14 min desde último login/refresh)
    //      → hacer refresh PROACTIVO para evitar el 401 visible en la consola del navegador.
    //   2. GET /perfil/ — si llega un 401 inesperado → último intento de refresh → reintentar.

    const fetchPerfil = async (): Promise<User | null> => {
      const rawUser = await api.get<Record<string, unknown>>('/usuarios/perfil/', null)

      // NORMALIZACIÓN: UsuarioSerializer devuelve empresa como FK entero + empresa_info
      // como objeto anidado. El tipo User espera empresa como objeto.
      // Si no normalizamos, user.empresa.id será undefined tras recarga de página.
      if (rawUser && typeof rawUser.empresa === 'number' && rawUser.empresa_info) {
        rawUser.empresa = rawUser.empresa_info
      }
      if (rawUser && typeof rawUser.rol === 'number' && rawUser.rol_info) {
        rawUser.rol = rawUser.rol_info
      }

      const user = rawUser as User
      authService.setCurrentUser(user)
      return user
    }

    // PRE-FLIGHT PROACTIVO: Si el access_token (lifetime: 15 min) probablemente ya expiró,
    // renovar ANTES de llamar a /perfil/ para evitar el 401 visible en la consola.
    const ACCESS_TOKEN_LIFETIME_MS = 14 * 60 * 1000  // 14 min (1 min de margen)
    const lastRefreshedAt = Number(
      localStorage.getItem('auth_refreshed_at') ?? sessionStorage.getItem('auth_refreshed_at') ?? '0'
    )
    const tokenProbablyExpired = lastRefreshedAt === 0 || (Date.now() - lastRefreshedAt) > ACCESS_TOKEN_LIFETIME_MS

    if (tokenProbablyExpired) {
      const refreshed = await authService.refreshAccessToken()
      if (!refreshed) {
        // Refresh falló — la sesión no es recuperable
        authService.clearAllData()
        return null
      }
      // Token renovado — llamar a /perfil/ (debería responder 200 directamente)
      try {
        return await fetchPerfil()
      } catch {
        authService.clearAllData()
        return null
      }
    }

    // Token probablemente todavía válido — flujo normal con fallback
    try {
      return await fetchPerfil()
    } catch (firstError) {
      // Si fue un 401 (access_token expirado antes de lo esperado), intentar refresh
      if (firstError instanceof ApiError && firstError.status === 401) {
        try {
          const refreshed = await authService.refreshAccessToken()
          if (refreshed) {
            // Nuevo access_token en cookie — reintentar /perfil/
            return await fetchPerfil()
          }
        } catch {
          // El refresh también falló (refresh_token expirado o inválido)
        }
      }
      // 401 irrecuperable o cualquier otro error → limpiar datos de usuario
      authService.clearAllData()
      return null
    }
  }
}
