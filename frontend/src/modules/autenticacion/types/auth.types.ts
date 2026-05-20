// Tipos para el módulo de autenticación GESPRECON

export interface User {
  id: string
  email: string
  first_name: string
  last_name: string
  is_staff: boolean
  is_active: boolean
  is_first_login: boolean
  rol: Rol
  empresa: {
    id: number
    nombre: string
    nit: string
    tipo: 'PUBLICA' | 'EICE'
    usa_bpin?: boolean
    logotipo_url?: string | null
  }
  permisos: Permiso[]
}

export interface Rol {
  id: number
  codigo: string
  nombre: string
  descripcion: string
  nivel_jerarquico: number
  permisos?: string[]
  permisos_presupuesto?: Record<string, boolean>
  permisos_contabilidad?: Record<string, boolean>
  permisos_comercial?: Record<string, boolean>
  is_active: boolean
  created_at: string
  updated_at: string
  modulos?: string[]
}

export interface Permiso {
  id: string
  modulo: string
  accion: string
  recurso: string
}

// Respuesta del backend (Django)
export interface BackendLoginResponse {
  access_token: string
  refresh_token: string
  user: User
  token_type: string
  expires_in: number
}

// Respuesta procesada para el frontend
export interface LoginResponse {
  token: string
  user: User
}

export interface LoginCredentials {
  email: string
  password: string
  remember_me?: boolean
}

export interface ChangePasswordCredentials {
  old_password: string
  new_password: string
  new_password_confirm: string
}

export interface FirstLoginPasswordChangeCredentials {
  email: string
  temporary_password: string
  new_password: string
}

export interface AuthError {
  code: string
  message: string
}

export interface AuthState {
  isAuthenticated: boolean
  user: User | null
  token: string | null
  isLoading: boolean
  error: AuthError | null
}

// Tipo del contexto de autenticación
export interface AuthContextType {
  isAuthenticated: boolean
  user: User | null
  token: string | null
  isLoading: boolean
  error: AuthError | null
  login: (credentials: LoginCredentials) => Promise<void>
  logout: () => Promise<void>
  changePassword: (credentials: { currentPassword: string; newPassword: string }) => Promise<void>
  clearError: () => void
  refreshUser: () => Promise<void>
}

// Tipos para recuperación de contraseña
export interface PasswordRecoveryRequest {
  email: string
}

export interface PasswordRecoveryVerification {
  email: string
  code: string
}

export interface PasswordRecoveryChange {
  token: string
  new_password: string
}

export interface PasswordRecoveryResponse {
  success?: boolean
  message: string
  next_step?: string
  token?: string
  // Para validación de código
  valid?: boolean
  token_id?: number
}
