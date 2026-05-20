/**
 * Service: Gestión de Usuarios
 * Sistema GESPRECON - Frontend
 * 
 * Maneja todas las operaciones relacionadas con usuarios y permisos
 */

import api from '@/services/api'
import type {
  ListarUsuariosResponse,
  CrearUsuarioResponse,
  DetalleUsuarioResponse,
  ListarRolesResponse,
  PermisosUsuarioResponse,
  AsignarPermisosResponse,
  CrearUsuarioDTO,
  AsignarPermisosDTO,
  FiltrosUsuarios
} from '@/types/usuario.types'
import type { MisPermisosResponse } from '@/types/permisos.types'
import type { ApiResponseWithData, ApiResponseEmpty } from '@/types/standard-response.types'

// ============================================================================
// GESTIÓN DE USUARIOS
// ============================================================================

export const usuariosService = {
  /**
   * Lista todos los usuarios de la empresa con filtros opcionales
   */
  async listarUsuarios(filtros?: FiltrosUsuarios): Promise<ListarUsuariosResponse> {
    const params = new URLSearchParams()
    if (filtros?.search) params.append('search', filtros.search)
    if (filtros?.rol) params.append('rol', filtros.rol)
    if (filtros?.activo !== undefined) params.append('activo', String(filtros.activo))
    if (filtros?.pagina) params.append('pagina', String(filtros.pagina))
    if (filtros?.limite) params.append('limite', String(filtros.limite))

    const queryString = params.toString()
    const url = `/usuarios/listar/${queryString ? `?${queryString}` : ''}`

    const response = await api.get<ListarUsuariosResponse>(url)

    return response.data
  },

  /**
   * Crea un nuevo usuario en la empresa
   */
  async crearUsuario(datos: CrearUsuarioDTO): Promise<CrearUsuarioResponse> {
    const response = await api.post<CrearUsuarioResponse>(
      '/usuarios/crear/',
      datos
    )

    return response.data
  },

  /**
   * Obtiene detalles de un usuario específico
   */
  async obtenerDetalleUsuario(usuarioId: number): Promise<DetalleUsuarioResponse> {
    const response = await api.get<DetalleUsuarioResponse>(
      `/usuarios/${usuarioId}/`
    )

    return response.data
  },

  /**
   * Cambia el estado activo/inactivo de un usuario
   */
  async cambiarEstadoUsuario(usuarioId: number, activo: boolean): Promise<ApiResponseEmpty> {
    const response = await api.put<ApiResponseEmpty>(
      `/usuarios/${usuarioId}/cambiar-estado/`,
      { activo }
    )

    return response.data
  },

  /**
   * Reenvía el email de notificación/activación a un usuario
   */
  async reenviarNotificacion(usuarioId: number): Promise<ApiResponseEmpty> {
    const response = await api.post<ApiResponseEmpty>(
      '/usuarios/reenviar-notificacion/',
      { usuario_id: usuarioId }
    )

    return response.data
  },

  /**
   * Edita la información de un usuario
   */
  async editarUsuario(
    usuarioId: number,
    datos: {
      first_name?: string
      last_name?: string
      telefono?: string
      rol?: number
    }
  ): Promise<ApiResponseWithData<DetalleUsuarioResponse>> {
    const response = await api.put<ApiResponseWithData<DetalleUsuarioResponse>>(
      `/usuarios/${usuarioId}/editar/`,
      datos
    )

    return response.data
  },

  /**
   * Cambia el email de un usuario
   */
  async cambiarEmailUsuario(
    usuarioId: number,
    nuevoEmail: string
  ): Promise<ApiResponseWithData<{ email: string }>> {
    const response = await api.put<ApiResponseWithData<{ email: string }>>(
      `/usuarios/${usuarioId}/cambiar-email/`,
      { nuevo_email: nuevoEmail }
    )

    return response.data
  }
}

// ============================================================================
// GESTIÓN DE ROLES
// ============================================================================

export const rolesService = {
  /**
   * Lista todos los roles disponibles que el admin puede asignar
   */
  async listarRoles(): Promise<ListarRolesResponse> {
    const response = await api.get<ListarRolesResponse>(
      '/usuarios/roles/'
    )

    return response.data
  }
}

// ============================================================================
// GESTIÓN DE PERMISOS
// ============================================================================

export const permisosUsuarioService = {
  /**
   * Lista todos los permisos disponibles en el sistema
   */
  async listarPermisosDisponibles(): Promise<MisPermisosResponse> {
    const response = await api.get<ApiResponseWithData<Record<string, unknown>>>(
      '/usuarios/permisos/disponibles/'
    )

    // Convertir formato del backend a formato esperado
    return {
      permisos: response.data.data,
      es_superadmin: false,
      es_admin_empresa: false,
      rol: null
    }
  },

  /**
   * Obtiene los permisos asignados a un usuario específico
   */
  async obtenerPermisosUsuario(usuarioId: number): Promise<PermisosUsuarioResponse> {
    const response = await api.get<PermisosUsuarioResponse>(
      `/usuarios/${usuarioId}/permisos/`
    )

    return response.data
  },

  /**
   * Asigna permisos a un usuario (reemplaza los existentes)
   */
  async asignarPermisos(usuarioId: number, datos: AsignarPermisosDTO): Promise<AsignarPermisosResponse> {
    const response = await api.post<AsignarPermisosResponse>(
      `/usuarios/${usuarioId}/permisos/asignar/`,
      datos
    )

    return response.data
  },

  /**
   * Remueve permisos específicos de un usuario
   */
  async removerPermisos(
    usuarioId: number,
    permisos: string[]
  ): Promise<ApiResponseWithData<{ permisos_removidos: number }>> {
    const response = await api.delete<ApiResponseWithData<{ permisos_removidos: number }>>(
      `/usuarios/${usuarioId}/permisos/remover/`,
      {
        data: { permisos }
      }
    )

    return response.data
  },

  /**
   * Remueve TODOS los permisos de un usuario
   */
  async removerTodosPermisos(usuarioId: number): Promise<ApiResponseWithData<{ permisos_removidos: number }>> {
    const response = await api.delete<ApiResponseWithData<{ permisos_removidos: number }>>(
      `/usuarios/${usuarioId}/permisos/remover/`,
      {
        data: { permisos: [] }  // Array vacío remueve todos
      }
    )

    return response.data
  }
}
