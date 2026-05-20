/**
 * Hook: useCrearVigenciaFutura
 * Sistema GESPRECON - Frontend
 *
 * Hook para crear vigencias futuras con validaciones y estado
 */

import { useState, useCallback } from 'react'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import type { CrearVigenciaFuturaDTO, Vigencia } from '../types/vigencia.types'

interface UseCrearVigenciaFuturaReturn {
  crear: (dto: CrearVigenciaFuturaDTO) => Promise<Vigencia | null>
  loading: boolean
  error: Error | null
  success: boolean
  reset: () => void
}

/**
 * Hook para crear vigencia futura
 *
 * Maneja el estado de la creación, validaciones y errores
 *
 * @example
 * ```tsx
 * function FormCrearFutura() {
 *   const { crear, loading, error, success } = useCrearVigenciaFutura()
 *
 *   const handleSubmit = async () => {
 *     const vigencia = await crear({
 *       anio: 2026,
 *       tipo_periodo: 'TRIMESTRAL'
 *     })
 *
 *     if (vigencia) {
 *       console.log('Vigencia creada:', vigencia)
 *     }
 *   }
 *
 *   return (
 *     <div>
 *       <button onClick={handleSubmit} disabled={loading}>
 *         Crear
 *       </button>
 *       {error && <p>{error.message}</p>}
 *       {success && <p>¡Vigencia creada!</p>}
 *     </div>
 *   )
 * }
 * ```
 */
export const useCrearVigenciaFutura = (): UseCrearVigenciaFuturaReturn => {
  const { crearVigenciaFutura } = useVigenciaContext()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<Error | null>(null)
  const [success, setSuccess] = useState(false)

  const crear = useCallback(async (dto: CrearVigenciaFuturaDTO): Promise<Vigencia | null> => {
    try {
      setLoading(true)
      setError(null)
      setSuccess(false)

      const vigencia = await crearVigenciaFutura(dto)

      setSuccess(true)
      return vigencia
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Error al crear vigencia futura')
      setError(error)
      return null
    } finally {
      setLoading(false)
    }
  }, [crearVigenciaFutura])

  const reset = useCallback(() => {
    setLoading(false)
    setError(null)
    setSuccess(false)
  }, [])

  return {
    crear,
    loading,
    error,
    success,
    reset
  }
}
