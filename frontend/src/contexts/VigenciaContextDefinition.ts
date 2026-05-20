/**
 * VigenciaContext definition
 * Sistema GESPRECON - Frontend
 *
 * Define el contexto de vigencias para que pueda ser importado desde múltiples archivos
 */

import { createContext, useContext } from 'react'
import type { VigenciaContextType } from '../modules/vigencias/types/vigencia.types'

export const VigenciaContext = createContext<VigenciaContextType | undefined>(undefined)

/**
 * Hook para usar el contexto de vigencias
 *
 * @throws Error si se usa fuera del VigenciaProvider
 * @returns {VigenciaContextType} El contexto de vigencias
 *
 * @example
 * ```tsx
 * const { vigenciaActual, cambiarVigencia } = useVigenciaContext()
 * ```
 */
export const useVigenciaContext = (): VigenciaContextType => {
  const context = useContext(VigenciaContext)
  if (context === undefined) {
    throw new Error('useVigenciaContext debe usarse dentro de un VigenciaProvider')
  }
  return context
}
