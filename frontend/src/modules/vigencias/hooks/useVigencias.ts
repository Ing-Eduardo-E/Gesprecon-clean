/**
 * Hook: useVigencias
 * Sistema GESPRECON - Frontend
 *
 * Hook para trabajar con la lista de vigencias
 */

import { useMemo } from 'react'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'

/**
 * Hook para trabajar con la lista de vigencias
 *
 * Proporciona:
 * - vigencias: Lista completa
 * - vigenciasAbiertas: Solo vigencias ABIERTA
 * - vigenciasCerradas: Solo vigencias CERRADA
 * - vigenciasFuturas: Solo vigencias FUTURA
 * - vigenciasConRezago: Vigencias cerradas con RP o CPP
 * - loading: Estado de carga
 * - error: Error si ocurrió
 * - recargar: Función para recargar
 *
 * @example
 * ```tsx
 * function ListaVigencias() {
 *   const { vigencias, vigenciasConRezago, loading } = useVigencias()
 *
 *   if (loading) return <div>Cargando...</div>
 *
 *   return (
 *     <div>
 *       <h2>Total: {vigencias.length}</h2>
 *       <p>Con rezago: {vigenciasConRezago.length}</p>
 *     </div>
 *   )
 * }
 * ```
 */
export const useVigencias = () => {
  const { vigencias, loading, error, recargarVigencias } = useVigenciaContext()

  // Filtrar vigencias por estado
  const vigenciasAbiertas = useMemo(
    () => vigencias.filter(v => v.estado === 'ABIERTA'),
    [vigencias]
  )

  const vigenciasCerradas = useMemo(
    () => vigencias.filter(v => v.estado === 'CERRADA'),
    [vigencias]
  )

  const vigenciasFuturas = useMemo(
    () => vigencias.filter(v => v.estado === 'FUTURA'),
    [vigencias]
  )

  // Vigencias con rezago presupuestal
  const vigenciasConRezago = useMemo(
    () => vigencias.filter(v => v.estado === 'CERRADA' && v.tiene_rezago),
    [vigencias]
  )

  // Estadísticas
  const estadisticas = useMemo(() => ({
    total: vigencias.length,
    abiertas: vigenciasAbiertas.length,
    cerradas: vigenciasCerradas.length,
    futuras: vigenciasFuturas.length,
    con_rezago: vigenciasConRezago.length,
    anios_cubiertos: vigencias.map(v => v.anio).sort((a, b) => b - a)
  }), [vigencias, vigenciasAbiertas, vigenciasCerradas, vigenciasFuturas, vigenciasConRezago])

  return {
    vigencias,
    vigenciasAbiertas,
    vigenciasCerradas,
    vigenciasFuturas,
    vigenciasConRezago,
    estadisticas,
    loading,
    error,
    recargar: recargarVigencias
  }
}
