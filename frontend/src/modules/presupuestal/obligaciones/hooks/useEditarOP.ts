/**
 * Hook para editar Obligaciones Presupuestales
 * Solo permite editar OPs en estado ELABORADA
 */
import { useState } from 'react'
import { toast } from 'sonner'
import { opService } from '../services/op.service'
import type { EditarOPDTO, ObligacionPresupuestal } from '../types/op.types'

export const useEditarOP = () => {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const editarOP = async (dto: EditarOPDTO): Promise<ObligacionPresupuestal | null> => {
    setLoading(true)
    setError(null)

    try {
      const op = await opService.editar(dto)
      
      toast.success('OP Actualizada', {
        description: `Obligación Presupuestal ${op.numero_op} actualizada correctamente`,
      })

      return op
    } catch (err) {
      const errorMsg = err instanceof Error 
        ? err.message 
        : 'Error al actualizar la Obligación Presupuestal'
      
      setError(errorMsg)
      
      toast.error('Error al Actualizar OP', {
        description: errorMsg
      })

      return null
    } finally {
      setLoading(false)
    }
  }

  return {
    editarOP,
    loading,
    error
  }
}

export default useEditarOP
