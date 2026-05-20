/**
 * Hook para crear Obligaciones Presupuestales
 */
import { useState } from 'react'
import { toast } from 'sonner'
import { opService } from '../services/op.service'
import type { CrearOPDTO, ObligacionPresupuestal } from '../types/op.types'

export const useCrearOP = () => {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const crearOP = async (dto: CrearOPDTO): Promise<ObligacionPresupuestal | null> => {
    setLoading(true)
    setError(null)

    try {
      const op = await opService.crear(dto)
      
      toast.success('OP Creada Exitosamente', {
        description: `Obligación Presupuestal ${op.numero_op} creada correctamente. Valor: $${op.valor_total.toLocaleString('es-CO')}`,
      })

      return op
    } catch (err) {
      const errorMsg = err instanceof Error 
        ? err.message 
        : 'Error al crear la Obligación Presupuestal'
      
      setError(errorMsg)
      
      toast.error('Error al Crear OP', {
        description: errorMsg
      })

      return null
    } finally {
      setLoading(false)
    }
  }

  return {
    crearOP,
    loading,
    error
  }
}

export default useCrearOP
