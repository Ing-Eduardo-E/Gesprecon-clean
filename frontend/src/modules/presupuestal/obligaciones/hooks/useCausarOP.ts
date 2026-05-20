/**
 * Hook para causar Obligaciones Presupuestales (ELABORADA → CAUSADA)
 */
import { useState } from 'react'
import { toast } from 'sonner'
import { opService } from '../services/op.service'
import type { CausarOPDTO, ObligacionPresupuestal } from '../types/op.types'

export const useCausarOP = () => {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const causarOP = async (dto: CausarOPDTO): Promise<ObligacionPresupuestal | null> => {
    setLoading(true)
    setError(null)

    try {
      const op = await opService.causar(dto)
      
      toast.success('OP Causada Exitosamente', {
        description: `Obligación ${op.numero_op} ha sido causada contablemente. Ahora está lista para el proceso de pago.`,
      })

      return op
    } catch (err) {
      const errorMsg = err instanceof Error 
        ? err.message 
        : 'Error al causar la Obligación Presupuestal'
      
      setError(errorMsg)
      
      toast.error('Error al Causar OP', {
        description: errorMsg
      })

      return null
    } finally {
      setLoading(false)
    }
  }

  return {
    causarOP,
    loading,
    error
  }
}

export default useCausarOP
