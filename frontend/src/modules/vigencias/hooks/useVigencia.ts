/**
 * Hook: useVigencia
 * Sistema GESPRECON - Frontend
 *
 * Hook principal para acceder al estado y funciones de vigencias
 */

import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'

/**
 * Hook para acceder al contexto de vigencias
 *
 * Proporciona acceso a:
 * - vigenciaActual: Vigencia seleccionada actualmente
 * - vigencias: Lista completa de vigencias
 * - modoConsulta: true si está consultando una vigencia anterior
 * - loading: true mientras carga datos
 * - error: Error si ocurrió alguno
 * - cambiarVigencia: Función para cambiar de vigencia
 * - volverVigenciaActual: Función para volver a la vigencia activa
 * - recargarVigencias: Función para recargar lista
 * - crearVigenciaFutura: Función para crear vigencia futura
 * - crearVigenciaHistorica: Función para crear vigencia histórica
 * - cerrarVigencia: Función para cerrar vigencia
 * - activarVigencia: Función para activar vigencia futura
 *
 * @throws Error si se usa fuera del VigenciaProvider
 *
 * @example
 * ```tsx
 * function MiComponente() {
 *   const { vigenciaActual, modoConsulta, cambiarVigencia } = useVigencia()
 *
 *   if (!vigenciaActual) return <div>No hay vigencia activa</div>
 *
 *   return (
 *     <div>
 *       <h2>Vigencia {vigenciaActual.anio}</h2>
 *       {modoConsulta && <p>Modo solo lectura</p>}
 *     </div>
 *   )
 * }
 * ```
 */
export const useVigencia = () => {
  return useVigenciaContext()
}
