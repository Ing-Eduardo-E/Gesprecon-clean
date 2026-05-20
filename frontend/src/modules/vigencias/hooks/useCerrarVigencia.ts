/**
 * Hook: useCerrarVigencia
 * Sistema GESPRECON - Frontend
 *
 * Hook para cerrar vigencias con wizard multi-paso y constitución automática
 * de Reservas Presupuestales y Cuentas por Pagar (Art. 89 D.111/96).
 */

import { useState, useCallback } from 'react'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { vigenciaService } from '../services/vigenciaService'
import type {
  CerrarVigenciaDTO,
  Vigencia,
  CerrarVigenciaWizardState,
  PreviewCierreData
} from '../types/vigencia.types'

interface UseCerrarVigenciaReturn {
  cerrar: (vigenciaId: number, dto: CerrarVigenciaDTO) => Promise<Vigencia | null>
  cargarPreview: (vigenciaId: number) => Promise<void>
  previewData: PreviewCierreData | null
  previewLoading: boolean
  wizardState: CerrarVigenciaWizardState
  setPaso: (paso: number) => void
  setVigenciaNuevaId: (id: number | null) => void
  setNotasCierre: (notas: string) => void
  siguientePaso: () => void
  pasoAnterior: () => void
  loading: boolean
  error: Error | null
  success: boolean
  successMessage: string
  reset: () => void
}

/**
 * Hook para cerrar vigencia con wizard y constitución automática
 *
 * Wizard de 4 pasos:
 * 1. Confirmación
 * 2. Preview automático (RPs/OPs pendientes) + selección vigencia destino
 * 3. Notas de cierre
 * 4. Resumen + confirmación
 */
export const useCerrarVigencia = (): UseCerrarVigenciaReturn => {
  const { cerrarVigencia } = useVigenciaContext()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<Error | null>(null)
  const [success, setSuccess] = useState(false)
  const [successMessage, setSuccessMessage] = useState('')
  const [previewData, setPreviewData] = useState<PreviewCierreData | null>(null)
  const [previewLoading, setPreviewLoading] = useState(false)

  // Estado del wizard
  const [wizardState, setWizardState] = useState<CerrarVigenciaWizardState>({
    paso: 1,
    vigencia_nueva_id: null,
    notas_cierre: ''
  })

  const setPaso = useCallback((paso: number) => {
    setWizardState(prev => ({ ...prev, paso }))
  }, [])

  const setVigenciaNuevaId = useCallback((id: number | null) => {
    setWizardState(prev => ({ ...prev, vigencia_nueva_id: id }))
  }, [])

  const setNotasCierre = useCallback((notas: string) => {
    setWizardState(prev => ({ ...prev, notas_cierre: notas }))
  }, [])

  const siguientePaso = useCallback(() => {
    setWizardState(prev => ({
      ...prev,
      paso: Math.min(prev.paso + 1, 4)
    }))
  }, [])

  const pasoAnterior = useCallback(() => {
    setWizardState(prev => ({
      ...prev,
      paso: Math.max(prev.paso - 1, 1)
    }))
  }, [])

  const cargarPreview = useCallback(async (vigenciaId: number) => {
    try {
      setPreviewLoading(true)
      setError(null)
      const response = await vigenciaService.previewCierre(vigenciaId)
      setPreviewData(response.data)

      // Auto-seleccionar la primera vigencia destino disponible
      if (response.data.vigencias_destino.length > 0 && !wizardState.vigencia_nueva_id) {
        setWizardState(prev => ({
          ...prev,
          vigencia_nueva_id: response.data.vigencias_destino[0].id
        }))
      }
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Error al cargar preview')
      setError(error)
    } finally {
      setPreviewLoading(false)
    }
  }, [wizardState.vigencia_nueva_id])

  const cerrar = useCallback(async (vigenciaId: number, dto: CerrarVigenciaDTO): Promise<Vigencia | null> => {
    try {
      setLoading(true)
      setError(null)
      setSuccess(false)

      const vigencia = await cerrarVigencia(vigenciaId, dto)

      setSuccess(true)
      const r = previewData?.reservas.cantidad ?? 0
      const c = previewData?.cuentas_por_pagar.cantidad ?? 0
      if (r > 0 || c > 0) {
        setSuccessMessage(
          `Vigencia cerrada. Se constituyeron ${r} reservas y ${c} cuentas por pagar.`
        )
      } else {
        setSuccessMessage('Vigencia cerrada exitosamente.')
      }
      return vigencia
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Error al cerrar vigencia')
      setError(error)
      return null
    } finally {
      setLoading(false)
    }
  }, [cerrarVigencia, previewData])

  const reset = useCallback(() => {
    setLoading(false)
    setError(null)
    setSuccess(false)
    setSuccessMessage('')
    setPreviewData(null)
    setPreviewLoading(false)
    setWizardState({
      paso: 1,
      vigencia_nueva_id: null,
      notas_cierre: ''
    })
  }, [])

  return {
    cerrar,
    cargarPreview,
    previewData,
    previewLoading,
    wizardState,
    setPaso,
    setVigenciaNuevaId,
    setNotasCierre,
    siguientePaso,
    pasoAnterior,
    loading,
    error,
    success,
    successMessage,
    reset
  }
}
