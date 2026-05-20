/**
 * Hook de auto-guardado para formularios CDP
 * Guarda automáticamente los cambios cada X segundos
 */

import { useEffect, useRef, useCallback } from 'react'
import type { CDPFormData } from '../types/cdp.types'
import { toast } from 'sonner'
import { logger } from '@/utils/logger'

interface UseAutoSaveOptions {
  /** Datos del formulario a guardar */
  formData: Partial<CDPFormData>
  /** Función de guardado que retorna Promise */
  onSave: (data: Partial<CDPFormData>) => Promise<void>
  /** Intervalo de guardado en milisegundos (default: 30000 = 30s) */
  interval?: number
  /** Si el auto-guardado está habilitado */
  enabled?: boolean
  /** Si hay cambios pendientes por guardar */
  hasChanges?: boolean
}

interface UseAutoSaveReturn {
  /** Fuerza un guardado inmediato */
  saveNow: () => Promise<void>
  /** Función para marcar que hay cambios */
  markAsChanged: () => void
  /** Si hay guardado en proceso */
  isSaving: boolean
  /** Timestamp del último guardado exitoso */
  lastSaved: Date | null
}

export const useAutoSave = ({
  formData,
  onSave,
  interval = 30000, // 30 segundos por defecto
  enabled = true,
  hasChanges = false
}: UseAutoSaveOptions): UseAutoSaveReturn => {
  
  const intervalRef = useRef<NodeJS.Timeout | null>(null)
  const lastDataRef = useRef<string>('')
  const isSavingRef = useRef<boolean>(false)
  const lastSavedRef = useRef<Date | null>(null)
  const hasChangesRef = useRef<boolean>(hasChanges)

  // Actualizar ref de cambios
  useEffect(() => {
    hasChangesRef.current = hasChanges
  }, [hasChanges])

  const saveNow = useCallback(async () => {
    if (isSavingRef.current || !hasChangesRef.current) return

    try {
      isSavingRef.current = true
      
      // Mostrar toast de guardado
      const toastId = toast.loading('Guardando borrador...', {
        duration: 10000
      })

      await onSave(formData)
      
      // Actualizar referencias
      lastDataRef.current = JSON.stringify(formData)
      lastSavedRef.current = new Date()
      hasChangesRef.current = false

      // Mostrar éxito
      toast.success('Borrador guardado automáticamente', {
        id: toastId,
        duration: 3000,
        description: `Guardado a las ${lastSavedRef.current.toLocaleTimeString('es-CO', {
          hour: '2-digit',
          minute: '2-digit'
        })}`
      })

    } catch (error) {
      logger.error('Error en auto-guardado:', error)
      
      toast.error('Error al guardar borrador', {
        duration: 5000,
        description: 'Los cambios no se han guardado. Inténtalo de nuevo.'
      })
    } finally {
      isSavingRef.current = false
    }
  }, [formData, onSave])

  const markAsChanged = useCallback(() => {
    hasChangesRef.current = true
  }, [])

  // Configurar auto-guardado
  useEffect(() => {
    if (!enabled) {
      if (intervalRef.current) {
        clearInterval(intervalRef.current)
        intervalRef.current = null
      }
      return
    }

    // Función de guardado periódico
    const autoSave = async () => {
      const currentData = JSON.stringify(formData)
      
      // Solo guardar si hay cambios reales
      if (currentData !== lastDataRef.current && hasChangesRef.current && !isSavingRef.current) {
        await saveNow()
      }
    }

    // Configurar intervalo
    intervalRef.current = setInterval(autoSave, interval)

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current)
        intervalRef.current = null
      }
    }
  }, [formData, interval, enabled, saveNow])

  // Guardado al desmontar componente (si hay cambios)
  useEffect(() => {
    return () => {
      if (hasChangesRef.current && !isSavingRef.current) {
        // Guardado síncrono de emergencia al cerrar
        saveNow().catch(console.error)
      }
    }
  }, [saveNow])

  return {
    saveNow,
    markAsChanged,
    isSaving: isSavingRef.current,
    lastSaved: lastSavedRef.current
  }
}