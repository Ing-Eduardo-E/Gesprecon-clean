/**
 * Hook simple para obtener la vigencia fiscal actual
 * ACTUALIZADO: Ahora usa el contexto global VigenciaContext para unificar
 * el estado de vigencia en toda la aplicación.
 */

import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'

export function useVigenciaActual() {
  const { vigenciaActual, loading } = useVigenciaContext()

  return {
    // Retornar el año como número, o null si no hay vigencia
    vigenciaActual: vigenciaActual?.anio ?? null,
    loading
  }
}

export default useVigenciaActual

