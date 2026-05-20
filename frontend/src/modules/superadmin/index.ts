/**
 * Módulo SuperAdmin
 * Sistema GESPRECON - Clean Architecture
 *
 * Exportaciones públicas del módulo de gestión de empresas para SuperAdmin
 */

// ============================================================================
// PAGES - Páginas principales
// ============================================================================

export { SuperAdminEmpresas } from './pages/SuperAdminEmpresas'
export { SuperAdminUsuarios } from './pages/SuperAdminUsuarios'

// ============================================================================
// COMPONENTS - Componentes reutilizables
// ============================================================================

export { EmpresasTable } from './components/EmpresasTable'
export { FiltrosEmpresas } from './components/FiltrosEmpresas'
export { CrearEmpresaDialog } from './components/CrearEmpresaDialog'
export { EditarEmpresaDialog } from './components/EditarEmpresaDialog'
export { EstadisticasGlobales } from './components/EstadisticasGlobales'

// ============================================================================
// HOOKS - Lógica de negocio
// ============================================================================

export { useSuperAdminEmpresas } from './hooks/useSuperAdminEmpresas'
export { useCrearEmpresaSuperAdmin } from './hooks/useCrearEmpresaSuperAdmin'
export { useEditarEmpresaSuperAdmin } from './hooks/useEditarEmpresaSuperAdmin'

// ============================================================================
// SERVICES - Comunicación con API
// ============================================================================

export { superAdminEmpresaService } from './services/superadminEmpresa.service'
export type { SuperAdminEmpresaService } from './services/superadminEmpresa.service'

// ============================================================================
// TYPES - Tipos y contratos
// ============================================================================

export type {
  EmpresaConEstadisticas,
  EstadisticasGlobales as EstadisticasGlobalesData,
  EmpresasFiltros,
  EmpresasOrdenamiento,
  PaginacionParams,
  PaginatedResponse,
  CrearEmpresaSuperAdminDTO,
  EditarEmpresaSuperAdminDTO,
  ToggleEstadoEmpresaDTO,
  ListarEmpresasResponse,
  CrearEmpresaResponse,
  EstadisticasGlobalesResponse,
  ToggleEstadoResponse,
  SuperAdminError,
  SuperAdminErrorCode
} from './types/superadmin.types'

// Type guards
export {
  isSuccessResponse,
  isErrorResponse,
  esEmpresaConEstadisticas
} from './types/superadmin.types'
