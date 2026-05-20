/**
 * Context para gestión de estado de Empresa
 * Sistema GESPRECON - Clean Architecture
 *
 * Principios aplicados:
 * - Single Responsibility: Solo maneja estado global de empresa
 * - Provider Pattern: Provee datos a componentes hijos
 * - Separation of Concerns: Separa lógica de estado de componentes
 *
 * Responsabilidades:
 * - Proveer estado de empresa a componentes hijos
 * - Evitar prop drilling
 * - Centralizar operaciones de actualización
 */

import {
  createContext,
  useContext,
  useCallback,
  useMemo
} from 'react'
import type { ReactNode } from 'react'
import type { UpdateEmpresaDTO } from '../types/empresa.types'
import { useEmpresa } from '../hooks/useEmpresa'
import { empresaService } from '../services/empresa.service'
import { EmpresaEntity } from '../domain/entities/Empresa.entity'

// ============================================================================
// TIPOS
// ============================================================================

/**
 * Contexto de empresa
 */
interface EmpresaContextValue {
  // Estado
  empresa: EmpresaEntity | null
  loading: boolean
  error: string | null
  isInactive: boolean
  supportEmail: string | null

  // Acciones
  refetch: () => Promise<void>
  updateEmpresa: (data: UpdateEmpresaDTO) => Promise<void>
  uploadLogo: (file: File) => Promise<void>
  clear: () => void

  // Utilidades
  hasData: boolean
  canEdit: boolean
}

// ============================================================================
// CONTEXT
// ============================================================================

/**
 * Context de empresa
 */
const EmpresaContext = createContext<EmpresaContextValue | undefined>(
  undefined
)

// ============================================================================
// PROVIDER
// ============================================================================

/**
 * Props del provider
 */
interface EmpresaProviderProps {
  children: ReactNode
  /**
   * Auto-cargar datos al montar
   * @default true
   */
  autoLoad?: boolean
}

/**
 * Provider de context de empresa
 *
 * Provee acceso centralizado a datos y operaciones de empresa
 *
 * @example
 * ```tsx
 * function App() {
 *   return (
 *     <EmpresaProvider>
 *       <MyComponents />
 *     </EmpresaProvider>
 *   )
 * }
 * ```
 */
export function EmpresaProvider({
  children,
  autoLoad = true
}: EmpresaProviderProps) {
  // --------------------------------------------------------------------------
  // ESTADO BASE
  // --------------------------------------------------------------------------

  const {
    empresa,
    loading,
    error,
    isInactive,
    supportEmail,
    refetch,
    clear,
    hasData
  } = useEmpresa({
    autoLoad
  })

  // --------------------------------------------------------------------------
  // ACCIONES
  // --------------------------------------------------------------------------

  /**
   * Actualizar empresa
   */
  const updateEmpresa = useCallback(
    async (data: UpdateEmpresaDTO) => {
      await empresaService.updateEmpresa(data)
      // Refrescar datos después de actualizar
      await refetch()
    },
    [refetch]
  )

  /**
   * Subir logo
   */
  const uploadLogo = useCallback(
    async (file: File) => {
      await empresaService.uploadLogo(file)
      // Refrescar datos para obtener nueva URL del logo
      await refetch()
    },
    [refetch]
  )

  // --------------------------------------------------------------------------
  // VALORES COMPUTADOS
  // --------------------------------------------------------------------------

  /**
   * Verificar si se puede editar
   * Solo si hay empresa y está activa
   */
  const canEdit = useMemo(() => {
    return empresa ? empresa.canBeEdited() : false
  }, [empresa])

  // --------------------------------------------------------------------------
  // VALOR DEL CONTEXT
  // --------------------------------------------------------------------------

  const value: EmpresaContextValue = useMemo(
    () => ({
      // Estado
      empresa,
      loading,
      error,
      isInactive,
      supportEmail,

      // Acciones
      refetch,
      updateEmpresa,
      uploadLogo,
      clear,

      // Utilidades
      hasData,
      canEdit
    }),
    [
      empresa,
      loading,
      error,
      isInactive,
      supportEmail,
      refetch,
      updateEmpresa,
      uploadLogo,
      clear,
      hasData,
      canEdit
    ]
  )

  return (
    <EmpresaContext.Provider value={value}>{children}</EmpresaContext.Provider>
  )
}

// ============================================================================
// HOOK PERSONALIZADO
// ============================================================================

/**
 * Hook para usar el context de empresa
 *
 * @throws Error si se usa fuera del provider
 *
 * @example
 * ```tsx
 * function MyComponent() {
 *   const { empresa, loading, updateEmpresa } = useEmpresaContext()
 *
 *   if (loading) return <Loading />
 *   if (!empresa) return null
 *
 *   return <div>{empresa.nombre}</div>
 * }
 * ```
 */
// eslint-disable-next-line react-refresh/only-export-components
export function useEmpresaContext(): EmpresaContextValue {
  const context = useContext(EmpresaContext)

  if (context === undefined) {
    throw new Error(
      'useEmpresaContext debe usarse dentro de un EmpresaProvider'
    )
  }

  return context
}

// ============================================================================
// HOOKS DERIVADOS
// ============================================================================

/**
 * Hook para obtener solo la empresa (sin operaciones)
 *
 * @example
 * ```tsx
 * function DisplayName() {
 *   const empresa = useEmpresaData()
 *   return <div>{empresa?.nombre}</div>
 * }
 * ```
 */
// eslint-disable-next-line react-refresh/only-export-components
export function useEmpresaData(): EmpresaEntity | null {
  const { empresa } = useEmpresaContext()
  return empresa
}

/**
 * Hook para obtener solo el estado de carga
 *
 * @example
 * ```tsx
 * function LoadingIndicator() {
 *   const { loading, error } = useEmpresaLoadingState()
 *   if (loading) return <Spinner />
 *   if (error) return <Alert>{error}</Alert>
 *   return null
 * }
 * ```
 */
// eslint-disable-next-line react-refresh/only-export-components
export function useEmpresaLoadingState(): Pick<
  EmpresaContextValue,
  'loading' | 'error'
> {
  const { loading, error } = useEmpresaContext()
  return { loading, error }
}

/**
 * Hook para obtener solo las acciones
 *
 * @example
 * ```tsx
 * function EditButton() {
 *   const { updateEmpresa } = useEmpresaActions()
 *
 *   const handleUpdate = async () => {
 *     await updateEmpresa({ nombre: 'Nuevo nombre' })
 *   }
 *
 *   return <button onClick={handleUpdate}>Actualizar</button>
 * }
 * ```
 */
// eslint-disable-next-line react-refresh/only-export-components
export function useEmpresaActions(): Pick<
  EmpresaContextValue,
  'updateEmpresa' | 'uploadLogo' | 'refetch' | 'clear'
> {
  const { updateEmpresa, uploadLogo, refetch, clear } = useEmpresaContext()
  return { updateEmpresa, uploadLogo, refetch, clear }
}

/**
 * Hook para verificar permisos
 *
 * @example
 * ```tsx
 * function EditForm() {
 *   const { canEdit } = useEmpresaPermissions()
 *
 *   if (!canEdit) {
 *     return <div>No tiene permisos para editar</div>
 *   }
 *
 *   return <Form />
 * }
 * ```
 */
// eslint-disable-next-line react-refresh/only-export-components
export function useEmpresaPermissions(): Pick<EmpresaContextValue, 'canEdit'> {
  const { canEdit } = useEmpresaContext()
  return { canEdit }
}
