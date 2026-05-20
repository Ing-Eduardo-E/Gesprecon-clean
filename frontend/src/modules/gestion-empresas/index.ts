/**
 * Módulo de Gestión de Empresas
 * Sistema GESPRECON - Clean Architecture
 *
 * Exportaciones públicas del módulo
 * Organizado por capas de Clean Architecture
 */

// ============================================================================
// PÁGINAS - Presentation Layer
// ============================================================================

export { EmpresaManagement } from './pages/EmpresaManagement'

// ============================================================================
// COMPONENTES - Presentation Layer
// ============================================================================

export { EmpresaCard } from './components/EmpresaCard'
export { EmpresaForm } from './components/EmpresaForm'
export { LogoUploader } from './components/LogoUploader'
export { EmpresaStats } from './components/EmpresaStats'

// ============================================================================
// CONTEXT - Presentation Layer
// ============================================================================

export {
  EmpresaProvider,
  useEmpresaContext,
  useEmpresaData,
  useEmpresaLoadingState,
  useEmpresaActions,
  useEmpresaPermissions
} from './context/EmpresaContext'

// ============================================================================
// HOOKS - Application Layer
// ============================================================================

export { useEmpresa, useEmpresaData as useEmpresaDataHook } from './hooks/useEmpresa'
export { useEmpresaForm } from './hooks/useEmpresaForm'
export { useLogoUpload } from './hooks/useLogoUpload'
export { useEmpresaStats } from './hooks/useEmpresaStats'

// ============================================================================
// SERVICIOS - Infrastructure Layer
// ============================================================================

export {
  empresaService,
  EmpresaApiService,
  type ApiError,
  type AuthenticationError,
  type PermissionError,
  type InactiveEmpresaError
} from './services/empresa.service'

// ============================================================================
// ENTIDADES - Domain Layer
// ============================================================================

export { EmpresaEntity } from './domain/entities/Empresa.entity'

// ============================================================================
// VALIDADORES - Domain Layer
// ============================================================================

export {
  validateCreateEmpresa,
  validateUpdateEmpresa,
  validateLogoFile,
  ValidationStrategyFactory,
  createEmpresaFormSchema,
  updateEmpresaFormSchema,
  logoFileSchema
} from './domain/validators/empresa.validators'

// ============================================================================
// MAPPERS - Domain Layer
// ============================================================================

export {
  mapApiResponseToEntity,
  mapApiDataToEntity,
  mapApiDataArrayToEntities,
  mapEntityToUpdateDTO,
  mapEntityToApiData,
  mapCreateFormToDTO,
  mapUpdateFormToDTO,
  mapEntityToFormData,
  sanitizeFormData,
  hasChanges,
  getModifiedFields,
  type CreateEmpresaFormData,
  type UpdateEmpresaFormData
} from './domain/mappers/empresa.mapper'

// ============================================================================
// TIPOS - Types Layer
// ============================================================================

export {
  TipoEmpresa,
  SectorEmpresa,
  type Empresa,
  type CreateEmpresaDTO,
  type UpdateEmpresaDTO,
  type EmpresaEstadisticas,
  type ApiSuccessResponse,
  type ApiErrorResponse,
  type ApiResponse,
  type IEmpresaReader,
  type IEmpresaWriter,
  type IEmpresaService,
  type LoadingState,
  type DataState,
  type EmpresaState,
  type ValidationResult,
  type IValidationStrategy,
  isSuccessResponse,
  isErrorResponse,
  isEmpresaPublica,
  isEmpresaPrivada
} from './types/empresa.types'
