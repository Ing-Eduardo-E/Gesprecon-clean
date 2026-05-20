/**
 * Hook para gestión de subida de logo de empresa
 * Sistema GESPRECON - Clean Architecture
 *
 * Responsabilidades:
 * - Validar archivos de imagen
 * - Gestionar progreso de subida
 * - Manejar errores de subida
 *
 * Principios aplicados:
 * - Single Responsibility: Solo maneja subida de logos
 * - Composition: Usa el contexto de empresa
 */

import { useState, useCallback } from 'react'
import { useEmpresaContext } from '../context/EmpresaContext'
import { logger } from '@/utils/logger'

// ============================================================================
// TIPOS
// ============================================================================

export interface UseLogoUploadReturn {
  /**
   * Subir archivo de logo
   */
  uploadLogo: (file: File) => Promise<void>

  /**
   * Estado de carga durante subida
   */
  isUploading: boolean

  /**
   * Progreso de subida (0-100)
   */
  progress: number

  /**
   * Error durante subida (si existe)
   */
  uploadError: string | null

  /**
   * Limpiar errores
   */
  clearError: () => void

  /**
   * Validar archivo antes de subir
   */
  validateFile: (file: File) => { valid: boolean; error?: string }
}

// ============================================================================
// CONSTANTES
// ============================================================================

/**
 * Tamaño máximo de archivo (2MB)
 */
const MAX_FILE_SIZE = 2 * 1024 * 1024 // 2MB en bytes

/**
 * Tipos MIME permitidos para logos
 */
const ALLOWED_TYPES = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif']

// ============================================================================
// HOOK
// ============================================================================

/**
 * Hook para gestión de subida de logos
 *
 * @example
 * ```tsx
 * const { uploadLogo, isUploading, progress, validateFile } = useLogoUpload()
 *
 * const handleFileSelect = async (file: File) => {
 *   const { valid, error } = validateFile(file)
 *   if (!valid) {
 *     alert(error)
 *     return
 *   }
 *   await uploadLogo(file)
 * }
 * ```
 */
export function useLogoUpload(): UseLogoUploadReturn {
  const { uploadLogo: uploadLogoService, refetch } = useEmpresaContext()

  // Estados locales
  const [isUploading, setIsUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [uploadError, setUploadError] = useState<string | null>(null)

  /**
   * Validar archivo antes de subir
   */
  const validateFile = useCallback((file: File): { valid: boolean; error?: string } => {
    // Validar tipo de archivo
    if (!ALLOWED_TYPES.includes(file.type)) {
      return {
        valid: false,
        error: `Tipo de archivo no permitido. Use: JPG, PNG o GIF`
      }
    }

    // Validar tamaño
    if (file.size > MAX_FILE_SIZE) {
      const maxSizeMB = MAX_FILE_SIZE / (1024 * 1024)
      return {
        valid: false,
        error: `El archivo excede el tamaño máximo permitido de ${maxSizeMB}MB`
      }
    }

    return { valid: true }
  }, [])

  /**
   * Subir logo al servidor
   */
  const uploadLogo = useCallback(
    async (file: File) => {
      // Validar archivo
      const validation = validateFile(file)
      if (!validation.valid) {
        setUploadError(validation.error || 'Archivo no válido')
        return
      }

      setUploadError(null)
      setIsUploading(true)
      setProgress(0)

      try {
        // Simular progreso (el servicio real debería proporcionar esto)
        const progressInterval = setInterval(() => {
          setProgress((prev) => {
            if (prev >= 90) {
              clearInterval(progressInterval)
              return 90
            }
            return prev + 10
          })
        }, 200)

        // Subir archivo
        await uploadLogoService(file)

        // Completar progreso
        clearInterval(progressInterval)
        setProgress(100)

        // Refrescar datos de empresa para mostrar nuevo logo
        await refetch()

        // Resetear progreso después de un momento
        setTimeout(() => {
          setProgress(0)
        }, 1000)
      } catch (error) {
        const errorMessage =
          error instanceof Error ? error.message : 'Error al subir el logo'
        setUploadError(errorMessage)
        logger.error('Error al subir logo:', error)
      } finally {
        setIsUploading(false)
      }
    },
    [validateFile, uploadLogoService, refetch]
  )

  /**
   * Limpiar errores manualmente
   */
  const clearError = useCallback(() => {
    setUploadError(null)
  }, [])

  return {
    uploadLogo,
    isUploading,
    progress,
    uploadError,
    clearError,
    validateFile
  }
}
