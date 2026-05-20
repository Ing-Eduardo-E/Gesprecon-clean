/**
 * LogoUploader.tsx
 * Sistema GESPRECON - Clean Architecture
 *
 * Componente para subir logo de empresa con drag & drop
 *
 * Principios aplicados:
 * - Single Responsibility: Solo gestiona UI de subida de logo
 * - Composition: Usa useLogoUpload hook
 * - Separation of Concerns: UI separada de lógica
 *
 * Responsabilidades:
 * - Zona drag & drop
 * - Preview de imagen
 * - Barra de progreso
 * - Validación visual de errores
 */

import { useState, useRef } from 'react'
import type { DragEvent, ChangeEvent } from 'react'
import { Upload, X, CheckCircle, AlertCircle, Image as ImageIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { useLogoUpload } from '../hooks/useLogoUpload'
import { logger } from '@/utils/logger'

// ============================================================================
// TYPES
// ============================================================================

interface LogoUploaderProps {
  /**
   * Callback cuando se sube exitosamente
   */
  onSuccess?: () => void

  /**
   * Callback para cancelar
   */
  onCancel?: () => void

  /**
   * URL actual del logo (opcional)
   */
  currentLogoUrl?: string | null
}

// ============================================================================
// CONSTANTS
// ============================================================================

const ACCEPTED_FORMATS = ['JPG', 'PNG', 'GIF']
const MAX_SIZE_MB = 2

// ============================================================================
// COMPONENT
// ============================================================================

export function LogoUploader({
  onSuccess,
  onCancel,
  currentLogoUrl
}: LogoUploaderProps) {
  // ---------------------------------------------------------------------------
  // Hooks
  // ---------------------------------------------------------------------------

  const { uploadLogo, isUploading, progress, uploadError, clearError } = useLogoUpload()

  // ---------------------------------------------------------------------------
  // State
  // ---------------------------------------------------------------------------

  const [isDragging, setIsDragging] = useState(false)
  const [previewUrl, setPreviewUrl] = useState<string | null>(currentLogoUrl || null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploadSuccess, setUploadSuccess] = useState(false)

  // ---------------------------------------------------------------------------
  // Refs
  // ---------------------------------------------------------------------------

  const fileInputRef = useRef<HTMLInputElement>(null)

  // ---------------------------------------------------------------------------
  // Handlers - Drag & Drop
  // ---------------------------------------------------------------------------

  const handleDragEnter = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(true)
  }

  const handleDragLeave = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(false)
  }

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    e.stopPropagation()
  }

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(false)

    const files = e.dataTransfer.files
    if (files.length > 0) {
      handleFileSelected(files[0])
    }
  }

  // ---------------------------------------------------------------------------
  // Handlers - File Selection
  // ---------------------------------------------------------------------------

  const handleFileInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files
    if (files && files.length > 0) {
      handleFileSelected(files[0])
    }
  }

  const handleFileSelected = (file: File) => {
    clearError()
    setUploadSuccess(false)

    // Crear preview
    const reader = new FileReader()
    reader.onloadend = () => {
      setPreviewUrl(reader.result as string)
    }
    reader.readAsDataURL(file)

    setSelectedFile(file)
  }

  const handleSelectFile = () => {
    fileInputRef.current?.click()
  }

  const handleRemoveFile = () => {
    setSelectedFile(null)
    setPreviewUrl(currentLogoUrl || null)
    clearError()
    setUploadSuccess(false)

    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  // ---------------------------------------------------------------------------
  // Handlers - Upload
  // ---------------------------------------------------------------------------

  const handleUpload = async () => {
    if (!selectedFile) return

    try {
      await uploadLogo(selectedFile)
      setUploadSuccess(true)

      // Esperar 1.5 segundos y llamar onSuccess
      setTimeout(() => {
        onSuccess?.()
      }, 1500)
    } catch (err) {
      // Error ya manejado por el hook
      logger.error('Error al subir logo:', err)
    }
  }

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  return (
    <div className="space-y-4">
      {/* Zona de Drag & Drop */}
      <div
        className={`
          relative border-2 border-dashed rounded-lg p-8
          transition-all duration-200
          ${isDragging ? 'border-gesprecon-primary-500 bg-gesprecon-primary-50' : 'border-gesprecon-neutral-300'}
          ${selectedFile ? 'border-gesprecon-success-500' : ''}
        `}
        onDragEnter={handleDragEnter}
        onDragLeave={handleDragLeave}
        onDragOver={handleDragOver}
        onDrop={handleDrop}
      >
        {/* Preview de imagen */}
        {previewUrl ? (
          <div className="flex flex-col items-center gap-4">
            <div className="relative w-32 h-32">
              <img
                src={previewUrl}
                alt="Preview"
                className="w-full h-full object-contain rounded-lg"
              />
              {selectedFile && !isUploading && (
                <button
                  type="button"
                  onClick={handleRemoveFile}
                  className="absolute -top-2 -right-2 p-1 bg-red-500 text-white rounded-full hover:bg-red-600 transition-colors"
                  aria-label="Eliminar archivo"
                  title="Eliminar archivo seleccionado"
                >
                  <X className="w-4 h-4" />
                </button>
              )}
            </div>
            {selectedFile ? (
              <p className="text-sm text-gesprecon-neutral-600">
                {selectedFile.name} ({(selectedFile.size / 1024 / 1024).toFixed(2)} MB)
              </p>
            ) : (
              <p className="text-sm text-gesprecon-neutral-600">
                Logo actual
              </p>
            )}
            {/* Botón para cambiar logo */}
            {!selectedFile && !isUploading && (
              <Button
                type="button"
                variant="outline"
                onClick={handleSelectFile}
                className="gap-2"
              >
                <Upload className="w-4 h-4" />
                Cambiar Logo
              </Button>
            )}
          </div>
        ) : (
          // Estado inicial - sin archivo
          <div className="flex flex-col items-center gap-4 text-center">
            <div className="p-4 bg-gesprecon-neutral-100 rounded-full">
              <ImageIcon className="w-8 h-8 text-gesprecon-neutral-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-gesprecon-neutral-700">
                Arrastra y suelta tu logo aquí
              </p>
              <p className="text-xs text-gesprecon-neutral-500 mt-1">
                o haz click para seleccionar
              </p>
            </div>
            <Button
              type="button"
              variant="outline"
              onClick={handleSelectFile}
              disabled={isUploading}
            >
              <Upload className="w-4 h-4 mr-2" />
              Seleccionar archivo
            </Button>
          </div>
        )}

        {/* Input oculto */}
        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/gif"
          onChange={handleFileInputChange}
          className="hidden"
          aria-label="Seleccionar archivo de logo"
          title="Seleccionar archivo de logo"
        />
      </div>

      {/* Información de formatos aceptados */}
      <div className="text-xs text-gesprecon-neutral-500 text-center">
        Formatos aceptados: {ACCEPTED_FORMATS.join(', ')} • Tamaño máximo: {MAX_SIZE_MB}MB
      </div>

      {/* Barra de progreso */}
      {isUploading && (
        <div className="space-y-2">
          <div className="w-full h-2 bg-gesprecon-neutral-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-gesprecon-primary-500 transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="text-xs text-gesprecon-neutral-600 text-center">
            Subiendo... {progress}%
          </p>
        </div>
      )}

      {/* Mensaje de éxito */}
      {uploadSuccess && (
        <Alert className="bg-green-50 border-green-200">
          <CheckCircle className="w-4 h-4 text-green-600" />
          <AlertDescription className="text-green-800">
            Logo subido exitosamente
          </AlertDescription>
        </Alert>
      )}

      {/* Mensaje de error */}
      {uploadError && (
        <Alert className="bg-red-50 border-red-200">
          <AlertCircle className="w-4 h-4 text-red-600" />
          <AlertDescription className="text-red-800">{uploadError}</AlertDescription>
        </Alert>
      )}

      {/* Botones de acción */}
      <div className="flex gap-2 justify-end">
        <Button
          type="button"
          variant="outline"
          onClick={onCancel}
          disabled={isUploading}
        >
          Cancelar
        </Button>
        <Button
          type="button"
          onClick={handleUpload}
          disabled={!selectedFile || isUploading || uploadSuccess}
        >
          {isUploading ? 'Subiendo...' : 'Subir Logo'}
        </Button>
      </div>
    </div>
  )
}
