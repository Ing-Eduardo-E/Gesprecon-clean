/**
 * Constantes para departamentos de Colombia
 */

import { DepartamentoColombia, DEPARTAMENTO_LABELS } from '../types/empresa.types'

/**
 * Array de departamentos para usar en selects
 */
export const DEPARTAMENTOS_COLOMBIA = Object.entries(DEPARTAMENTO_LABELS).map(([key, label]) => ({
  value: key as DepartamentoColombia,
  label
}))

/**
 * Objeto con todos los departamentos
 */
export { DepartamentoColombia, DEPARTAMENTO_LABELS }
