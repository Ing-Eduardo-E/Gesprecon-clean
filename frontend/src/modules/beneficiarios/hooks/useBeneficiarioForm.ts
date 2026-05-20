/**
 * Hook para gestión de formularios de Beneficiarios
 * Sistema GESPRECON - Clean Architecture
 *
 * Responsabilidades:
 * - Gestionar estado del formulario con react-hook-form
 * - Integrar validaciones Zod
 * - Manejar creación y actualización de beneficiarios
 * - Gestionar estados de carga y errores
 *
 * Principios aplicados:
 * - Single Responsibility: Solo gestiona formularios de beneficiarios
 * - DRY: Reutilizable para create y edit
 *
 * @example
 * ```tsx
 * const { form, onSubmit, isSubmitting } = useBeneficiarioForm({
 *   mode: 'create',
 *   onSuccess: () => toast.success('Beneficiario creado')
 * })
 * ```
 */

import { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import type { Resolver } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { toast } from 'sonner'
import { beneficiarioSchema, type BeneficiarioFormData } from '../validators/beneficiario.validators'
import { useCrearBeneficiario, useActualizarBeneficiario } from './useBeneficiarios'
import type { Beneficiario, BeneficiarioCreate, BeneficiarioUpdate } from '../types/beneficiarios.types'
import { logger } from '@/utils/logger'

// ============================================================================
// TIPOS
// ============================================================================

export interface UseBeneficiarioFormOptions {
  /**
   * Modo del formulario
   */
  mode: 'create' | 'edit'

  /**
   * Beneficiario a editar (requerido en modo edit)
   */
  beneficiario?: Beneficiario

  /**
   * Callback al completar exitosamente
   */
  onSuccess?: () => void

  /**
   * Callback al cancelar
   */
  onCancel?: () => void
}

export interface UseBeneficiarioFormReturn {
  /**
   * Instancia de react-hook-form
   */
  form: ReturnType<typeof useForm<BeneficiarioFormData>>

  /**
   * Handler para submit del formulario
   */
  onSubmit: (data: BeneficiarioFormData) => Promise<void>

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
// HELPERS
// ============================================================================

/**
 * Convierte Beneficiario a FormData
 */
function beneficiarioToFormData(beneficiario: Beneficiario): BeneficiarioFormData {
  return {
    tipo_beneficiario: beneficiario.tipo_beneficiario,
    tipo_persona: beneficiario.tipo_persona,
    tipo_identificacion: beneficiario.tipo_identificacion,
    numero_identificacion: beneficiario.numero_identificacion,
    primer_nombre: beneficiario.primer_nombre || '',
    segundo_nombre: beneficiario.segundo_nombre || '',
    primer_apellido: beneficiario.primer_apellido || '',
    segundo_apellido: beneficiario.segundo_apellido || '',
    razon_social: beneficiario.razon_social || '',
    direccion: beneficiario.direccion,
    ciudad: beneficiario.ciudad || '',
    departamento: beneficiario.departamento || '',
    telefono: beneficiario.telefono || '',
    email: beneficiario.email || '',
    cargo: beneficiario.cargo || '',
    clase_empleado: beneficiario.clase_empleado || undefined,
    fecha_nacimiento: beneficiario.fecha_nacimiento || '',
    estado: beneficiario.estado
  }
}

/**
 * Convierte FormData a BeneficiarioCreate
 */
function formDataToCreate(data: BeneficiarioFormData): BeneficiarioCreate {
  return {
    tipo_beneficiario: data.tipo_beneficiario,
    tipo_persona: data.tipo_persona,
    tipo_identificacion: data.tipo_identificacion,
    numero_identificacion: data.numero_identificacion.trim(),
    primer_nombre: data.primer_nombre?.trim() || undefined,
    segundo_nombre: data.segundo_nombre?.trim() || undefined,
    primer_apellido: data.primer_apellido?.trim() || undefined,
    segundo_apellido: data.segundo_apellido?.trim() || undefined,
    razon_social: data.razon_social?.trim() || undefined,
    direccion: data.direccion.trim(),
    ciudad: data.ciudad?.trim() || undefined,
    departamento: data.departamento?.trim() || undefined,
    telefono: data.telefono?.trim() || undefined,
    email: data.email?.trim() || undefined,
    cargo: data.cargo?.trim() || undefined,
    clase_empleado: data.clase_empleado || undefined,
    fecha_nacimiento: data.fecha_nacimiento?.trim() || undefined,
    estado: data.estado
  }
}

/**
 * Convierte FormData a BeneficiarioUpdate
 * IMPORTANTE: En update, enviamos cadenas vacías en lugar de undefined
 * para permitir borrar campos opcionales
 */
function formDataToUpdate(data: BeneficiarioFormData): BeneficiarioUpdate {
  return {
    tipo_beneficiario: data.tipo_beneficiario,
    tipo_persona: data.tipo_persona,
    tipo_identificacion: data.tipo_identificacion,
    numero_identificacion: data.numero_identificacion.trim(),
    // Campos que pueden ser borrados: enviar '' en lugar de undefined
    primer_nombre: data.primer_nombre?.trim() || '',
    segundo_nombre: data.segundo_nombre?.trim() || '',
    primer_apellido: data.primer_apellido?.trim() || '',
    segundo_apellido: data.segundo_apellido?.trim() || '',
    razon_social: data.razon_social?.trim() || '',
    direccion: data.direccion.trim(),
    ciudad: data.ciudad?.trim() || '',
    departamento: data.departamento?.trim() || '',
    telefono: data.telefono?.trim() || '',
    email: data.email?.trim() || '',
    cargo: data.cargo?.trim() || '',
    clase_empleado: data.clase_empleado || undefined,
    fecha_nacimiento: data.fecha_nacimiento?.trim() || undefined,
    estado: data.estado
  }
}

// ============================================================================
// HOOK
// ============================================================================

/**
 * Hook para gestión de formularios de beneficiarios
 */
export function useBeneficiarioForm(
  options: UseBeneficiarioFormOptions
): UseBeneficiarioFormReturn {
  const { mode, beneficiario, onSuccess, onCancel } = options

  // State local
  const [submitError, setSubmitError] = useState<string | null>(null)

  // Mutations de React Query
  const { mutate: crear, isPending: isCreating } = useCrearBeneficiario()
  const { mutate: actualizar, isPending: isUpdating } = useActualizarBeneficiario()

  const isSubmitting = isCreating || isUpdating

  // Configurar react-hook-form con Zod
  const defaultValues = beneficiario
    ? beneficiarioToFormData(beneficiario)
    : {
        tipo_beneficiario: undefined,
        tipo_persona: undefined,
        tipo_identificacion: undefined,
        numero_identificacion: '',
        primer_nombre: '',
        segundo_nombre: '',
        primer_apellido: '',
        segundo_apellido: '',
        razon_social: '',
        direccion: '',
        ciudad: '',
        departamento: '',
        telefono: '',
        email: '',
        cargo: '',
        clase_empleado: undefined,
        fecha_nacimiento: '',
        estado: 'ACTIVO' as const
      }

  const form = useForm<BeneficiarioFormData>({
    resolver: zodResolver(beneficiarioSchema) as unknown as Resolver<BeneficiarioFormData, Record<string, unknown>>,
    defaultValues,
    mode: 'onChange'
  })

  // Resetear form cuando cambia beneficiario (para modo edit)
  useEffect(() => {
    if (beneficiario && mode === 'edit') {
      const formData = beneficiarioToFormData(beneficiario)
      form.reset(formData)
    }
  }, [beneficiario, mode, form])

  /**
   * Handler para submit del formulario
   */
  const onSubmit = async (data: BeneficiarioFormData) => {
    setSubmitError(null)

    if (mode === 'create') {
      // Crear nuevo beneficiario
      const createData = formDataToCreate(data)
      
  
  

      crear(createData, {
        onSuccess: () => {
          toast.success('Beneficiario creado exitosamente', {
            description: `${data.numero_identificacion} registrado correctamente`
          })
          form.reset()
          onSuccess?.()
        },
        onError: (error: Error & { response?: { data?: { error?: string; message?: string } } }) => {
          logger.error('❌ [FormularioBeneficiario] Error del servidor:', error.response?.data)
          
          const mensaje = error.response?.data?.error
            || error.response?.data?.message
            || error.message
            || 'Error al crear beneficiario'

          setSubmitError(mensaje)
          toast.error('Error al crear beneficiario', {
            description: mensaje
          })
        }
      })
    } else {
      // Actualizar beneficiario existente
      if (!beneficiario?.id) {
        setSubmitError('No se puede actualizar: ID de beneficiario no encontrado')
        return
      }

      const updateData = formDataToUpdate(data)

      actualizar(
        { id: beneficiario.id, data: updateData },
        {
          onSuccess: () => {
            toast.success('Beneficiario actualizado exitosamente', {
              description: `${data.numero_identificacion} actualizado correctamente`
            })
            onSuccess?.()
          },
          onError: (error: Error & { response?: { data?: { error?: string; message?: string } } }) => {
            const mensaje = error.response?.data?.error
              || error.response?.data?.message
              || error.message
              || 'Error al actualizar beneficiario'

            setSubmitError(mensaje)
            toast.error('Error al actualizar beneficiario', {
              description: mensaje
            })
          }
        }
      )
    }
  }

  /**
   * Cancelar formulario
   */
  const handleCancel = () => {
    form.reset()
    setSubmitError(null)
    onCancel?.()
  }

  /**
   * Limpiar error
   */
  const clearError = () => {
    setSubmitError(null)
  }

  return {
    form,
    onSubmit,
    isSubmitting,
    submitError,
    handleCancel,
    clearError
  }
}
