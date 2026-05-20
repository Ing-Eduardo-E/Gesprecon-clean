/**
 * Tipos para el módulo de Gestión de Usuarios
 * Sistema GESPRECON - Frontend
 */

import type { PermisosMap } from './permisos.types'

// ============================================================================
// ROL
// ============================================================================

export interface Rol {
  id: number
  codigo: string
  nombre: string
  descripcion?: string
}

// ============================================================================
// USUARIO
// ============================================================================

export interface Usuario {
  id: number
  email: string
  first_name: string
  last_name: string
  nombre_completo: string
  telefono?: string
  rol: Rol
  empresa: {
    id: number
    razon_social: string
  }
  is_active: boolean
  is_first_login: boolean
  fecha_creacion: string
  ultimo_acceso?: string
}

export interface UsuarioDetalle extends Usuario {
  permisos_count: number
  es_admin_empresa: boolean
}

// ============================================================================
// DTOs - CREATE/UPDATE
// ============================================================================

export interface CrearUsuarioDTO {
  email: string
  first_name: string
  last_name: string
  telefono?: string
  rol: number  // ID del rol
  generar_password_automatica?: boolean
  password?: string
  password_confirm?: string
}

export interface AsignarPermisosDTO {
  permisos: string[]  // Array de códigos de permisos
}

// ============================================================================
// RESPONSES
// ============================================================================

export interface ListarUsuariosResponse {
  success: boolean
  data: {
    usuarios: Usuario[]
    total: number
    pagina: number
    total_paginas: number
  }
  message: string
}

export interface CrearUsuarioResponse {
  success: boolean
  data: UsuarioDetalle
  message: string
  notificacion_enviada: boolean
}

export interface DetalleUsuarioResponse {
  success: boolean
  data: UsuarioDetalle
  message: string
}

export interface ListarRolesResponse {
  success: boolean
  data: Rol[]
  message: string
}

export interface PermisosUsuarioResponse {
  success: boolean
  data: {
    usuario_id: number
    email: string
    nombre_completo: string
    es_admin_empresa: boolean
    permisos: PermisosMap
  }
  message: string
}

export interface AsignarPermisosResponse {
  success: boolean
  data: {
    usuario_id: number
    permisos_asignados: number
    permisos: PermisosMap
  }
  message: string
}

// ============================================================================
// FILTROS Y PAGINACIÓN
// ============================================================================

export interface FiltrosUsuarios {
  search?: string
  rol?: string
  activo?: boolean
  pagina?: number
  limite?: number
}

// ============================================================================
// ESTADOS DE UI
// ============================================================================

export interface EstadoGestionUsuarios {
  usuarios: Usuario[]
  usuarioSeleccionado: UsuarioDetalle | null
  roles: Rol[]
  loading: boolean
  error: Error | null
}
