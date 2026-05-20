/**
 * Configuración de Axios para API
 * Sistema GESPRECON - Frontend
 */

import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

// CRÍTICO: Flag para evitar múltiples intentos de refresh simultáneos
let isRefreshing = false;
let refreshSubscribers: Array<() => void> = [];

// Vida del access_token en ms (debe coincidir con el backend: 15 minutos)
const ACCESS_TOKEN_LIFETIME_MS = 15 * 60 * 1000;

/** Guarda el timestamp en que el access_token expirará */
export function setTokenExpiry(expiresInSeconds?: number): void {
  const lifetime = expiresInSeconds ? expiresInSeconds * 1000 : ACCESS_TOKEN_LIFETIME_MS;
  localStorage.setItem('token_expiry', String(Date.now() + lifetime));
}

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  // SEGURIDAD: enviar y recibir cookies HttpOnly en todas las peticiones cross-origin
  withCredentials: true,
});

api.interceptors.request.use(
  async (config) => {
    // Proactive token refresh: si el access_token expiró o expira en menos de 60 segundos,
    // refrescar ANTES de enviar la petición para evitar el 401 transitorio en consola.
    const tokenExpiry = localStorage.getItem('token_expiry');
    if (tokenExpiry && !isRefreshing) {
      const timeUntilExpiry = parseInt(tokenExpiry) - Date.now();
      // Cubre dos casos:
      //   timeUntilExpiry <= 0  → token ya expirado (usuario dejó la pestaña abierta)
      //   0 < timeUntilExpiry < 60s → token a punto de expirar
      if (timeUntilExpiry < 60 * 1000) {
        isRefreshing = true;
        try {
          await axios.post(`${API_BASE_URL}/auth/refresh/`, {}, { withCredentials: true });
          setTokenExpiry();
          onRefreshed();
        } catch {
          // Si falla el refresh proactivo, continuar — el interceptor de response lo manejará
        } finally {
          isRefreshing = false;
        }
      }
    }

    // Los tokens JWT viajan como HttpOnly cookies — el navegador los envía automáticamente.
    // NO enviar Authorization header desde storage: el sistema usa cookies exclusivamente.
    // Un header "Bearer undefined" o con token expirado causa 401 cuando la cookie no está.

    // Tenant ID
    const tenantId = getTenantId();
    if (tenantId) {
      config.headers['X-Tenant-ID'] = tenantId;
    }

    // Contexto Global de Vigencia
    const vigenciaId = localStorage.getItem('vigenciaActivaId');
    if (vigenciaId) {
      config.headers['X-Vigencia-Id'] = vigenciaId;
    }

    return config;
  },
  (error) => Promise.reject(error)
);

// CRÍTICO: Función para manejar refresh de token
function subscribeTokenRefresh(cb: () => void) {
  refreshSubscribers.push(cb);
}

function onRefreshed() {
  refreshSubscribers.forEach(cb => cb());
  refreshSubscribers = [];
}

// CRÍTICO: Limpieza de datos de sesión del storage (tokens en HttpOnly cookies, no en storage)
function clearAllAuthData(): void {
  const keysToRemove = ['user', 'token_expiry'];
  keysToRemove.forEach(key => {
    localStorage.removeItem(key);
    sessionStorage.removeItem(key);
  });

  // Limpiar también datos residuales de sesiones anteriores
  const cleanStorage = (storage: Storage) => {
    const keys = Object.keys(storage);
    keys.forEach(key => {
      if (key.startsWith('auth_') || key.startsWith('user_') || key.includes('mock')) {
        storage.removeItem(key);
      }
    });
  };

  cleanStorage(localStorage);
  cleanStorage(sessionStorage);
}

/**
 * Obtiene el Tenant ID de múltiples fuentes:
 * 1. localStorage (para desarrollo)
 * 2. Subdominio (para producción)
 */
function getTenantId(): string | null {
  // 1. Primero revisar localStorage (útil para desarrollo)
  const storedTenant = localStorage.getItem('tenantId');
  if (storedTenant) {
    return storedTenant;
  }

  // 2. Detectar desde subdominio
  const hostname = window.location.hostname;
  const parts = hostname.split('.');

  // Si tiene más de 2 partes y no es localhost
  if (parts.length > 2 && !hostname.includes('localhost')) {
    return parts[0]; // El subdominio es el tenant
  }

  return null;
}

/**
 * Establece el Tenant ID manualmente (para desarrollo/testing)
 */
export function setTenantId(tenantId: string | null) {
  if (tenantId) {
    localStorage.setItem('tenantId', tenantId);
  } else {
    localStorage.removeItem('tenantId');
  }
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // CRÍTICO: Manejo de 401 con refresh de token
    if (error.response?.status === 401 && !originalRequest._retry) {
      // Si el refresh falla, limpiar todo y redirigir
      if (originalRequest._isRefresh) {
        clearAllAuthData();
        window.location.href = '/auth/login';
        return Promise.reject(error);
      }

      if (isRefreshing) {
        // Si ya estamos refrescando, esperar y reintentar con la nueva cookie
        return new Promise((resolve) => {
          subscribeTokenRefresh(() => {
            originalRequest._retry = true;
            resolve(api(originalRequest));
          });
        });
      }

      isRefreshing = true;
      originalRequest._retry = true;

      try {
        // Refresh: sin body — la cookie refresh_token se envía automáticamente
        await axios.post(`${API_BASE_URL}/auth/refresh/`, {}, { withCredentials: true });

        // Actualizar el timestamp de expiración del nuevo access_token
        setTokenExpiry();

        // Nueva access_token cookie ya está en el browser
        onRefreshed();

        // Reintentar la solicitud original (cookie nueva se envía automáticamente)
        return api(originalRequest);
      } catch (refreshError) {
        clearAllAuthData();
        window.location.href = '/auth/login';
        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }
);

export default api;
