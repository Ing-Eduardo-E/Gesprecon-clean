/**
 * Hook para gestión de formularios de empresa
 * Sistema GESPRECON - Clean Architecture
 *
 * Responsabilidades:
 * - Gestionar estado del formulario con react-hook-form
 * - Integrar validaciones Zod
 * - Manejar creación y actualización de empresas
 * - Gestionar estados de carga y errores
 *
 * Principios aplicados:
 * - Single Responsibility: Solo gestiona formularios de empresa
 * - DRY: Reutilizable para create y edit
 */

import { useState } from 'react'
import { useForm } from 'react-hook-form'
import type { UpdateEmpresaDTO } from '../types/empresa.types'
import { useEmpresaContext } from '../context/EmpresaContext'
import { logger } from '@/utils/logger'

// ============================================================================
// TIPOS
// ============================================================================

export interface UseEmpresaFormOptions {
  /**
   * Modo del formulario
   */
  mode: 'create' | 'edit'

  /**
   * Datos iniciales para edición
   */
  initialData?: UpdateEmpresaDTO

  /**
   * Callback al completar exitosamente
   */
  onSuccess?: () => void

  /**
   * Callback al cancelar
   */
  onCancel?: () => void
}

export interface UseEmpresaFormReturn {
  /**
   * Instancia de react-hook-form
   */
  form: ReturnType<typeof useForm<UpdateEmpresaDTO>>

  /**
   * Handler para submit del formulario
   */
  onSubmit: (data: UpdateEmpresaDTO) => Promise<void>

  /**
   * Estado de carga durante submit
   */
  isSubmitting: boolean

  /**
   * Error durante submit (si existe)
   */
  submitError: string | null

  /**
   * Cancelar formulario y resetear
   */
  handleCancel: () => void

  /**
   * Limpiar errores
   */
  clearError: () => void
}

// ============================================================================
// HOOK
// ============================================================================

/**
 * Hook para gestión de formularios de empresa
 *
 * @example
 * ```tsx
 * const { form, onSubmit, isSubmitting } = useEmpresaForm({
 *   mode: 'edit',
 *   initialData: empresa,
 *   onSuccess: () => toast.success('Empresa actualizada')
 * })
 *
 * <form onSubmit={form.handleSubmit(onSubmit)}>
 *   <Input {...form.register('nombre')} />
 *   <Button type="submit" disabled={isSubmitting}>Guardar</Button>
 * </form>
 * ```
 */
export function useEmpresaForm(options: UseEmpresaFormOptions): UseEmpresaFormReturn {
  const { mode, initialData, onSuccess, onCancel } = options
  const { updateEmpresa, loading } = useEmpresaContext()

  // Estados locales
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState<string | null>(null)

  // Configurar react-hook-form
  const form = useForm<UpdateEmpresaDTO>({
    defaultValues: initialData || {},
    mode: 'onChange' // Validar en tiempo real
  })

  /**
   * Handler para submit del formulario
   */
  const onSubmit = async (data: UpdateEmpresaDTO) => {
    setSubmitError(null)
    setIsSubmitting(true)

    try {
      if (mode === 'edit') {
        // Actualizar empresa existente
        await updateEmpresa(data)
      } else {
        // TODO: Implementar creación cuando backend esté listo
        throw new Error('Creación de empresas aún no implementada')
      }

      // Éxito
      onSuccess?.()
    } catch (error) {
      // Manejar error
      const errorMessage =
        error instanceof Error ? error.message : 'Error al guardar la empresa'
      setSubmitError(errorMessage)
      logger.error('Error en formulario de empresa:', error)
    } finally {
      setIsSubmitting(false)
    }
  }

  /**
   * Cancelar y resetear formulario
   */
  const handleCancel = () => {
    form.reset()
    setSubmitError(null)
    onCancel?.()
  }

  /**
   * Limpiar errores manualmente
   */
  const clearError = () => {
    setSubmitError(null)
  }

  return {
    form,
    onSubmit,
    isSubmitting: isSubmitting || loading,
    submitError,
    handleCancel,
    clearError
  }
}
