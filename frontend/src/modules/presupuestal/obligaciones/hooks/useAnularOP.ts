/**
 * Hook para anular Obligaciones Presupuestales
 */
import { useState } from 'react'
import { toast } from 'sonner'
import { opService } from '../services/op.service'
import type { AnularOPDTO, ObligacionPresupuestal } from '../types/op.types'

export const useAnularOP = () => {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const anularOP = async (dto: AnularOPDTO): Promise<ObligacionPresupuestal | null> => {
    setLoading(true)
    setError(null)

    try {
      const op = await opService.anular(dto)
      
      toast.success('OP Anulada Exitosamente', {
        description: `Obligación ${op.numero_op} ha sido anulada. Motivo: ${dto.motivo_anulacion.substring(0, 50)}...`,
      })

      return op
    } catch (err) {
      const errorMsg = err instanceof Error 
        ? err.message 
        : 'Error al anular la Obligación Presupuestal'
      
      setError(errorMsg)
      
      toast.error('Error al Anular OP', {
        description: errorMsg
      })

      return null
    } finally {
      setLoading(false)
    }
  }

  return {
    anularOP,
    loading,
    error
  }
}

export default useAnularOP
