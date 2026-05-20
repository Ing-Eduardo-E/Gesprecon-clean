import { createContext } from 'react'
import type { User, LoginCredentials, AuthError } from '../types/auth.types'

interface AuthContextType {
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

export const AuthContext = createContext<AuthContextType | undefined>(undefined)
export type { AuthContextType }
