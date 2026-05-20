/**
 * Tipos y definiciones para el Sistema de Permisos Granulares
 * Sistema GESPRECON - Frontend
 */

// ============================================================================
// MÓDULOS DEL SISTEMA
// ============================================================================

export type ModuloSistema = 
  | 'VIGENCIAS'
  | 'PRESUPUESTO'
  | 'CONTABLE'
  | 'COMERCIAL'
  | 'CONTRATACION'

// ============================================================================
// PERMISOS
// ============================================================================

/**
 * Estructura de un permiso individual
 */
export interface Permiso {
  codigo: string
  nombre: string
  descripcion: string
}

/**
 * Permisos agrupados por módulo
 * 
 * @example
 * {
 *   "VIGENCIAS": [
 *     { codigo: "vigencias.ver_todas", nombre: "Ver Todas las Vigencias", ... },
 *     { codigo: "vigencias.crear_futura", nombre: "Crear Vigencia Futura", ... }
 *   ],
 *   "PRESUPUESTO": [...]
 * }
 */
export type PermisosMap = Record<ModuloSistema, Permiso[]>

/**
 * Información del rol del usuario
 */
export interface RolInfo {
  codigo: string
  nombre: string
}

/**
 * Response del endpoint /auth/mis-permisos/
 */
export interface MisPermisosResponse {
  permisos: PermisosMap
  es_superadmin: boolean
  es_admin_empresa: boolean
  rol: RolInfo | null
}

// ============================================================================
// CÓDIGOS DE PERMISOS (para type safety)
// ============================================================================

/**
 * Códigos de permisos de VIGENCIAS
 * NOTA: La creación de vigencias futuras requiere permiso de presupuesto.crear
 */
export const PERMISOS_VIGENCIAS = {
  VER_TODAS: 'vigencias.ver_todas',
  CAMBIAR_CONTEXTO: 'vigencias.cambiar_contexto',
  CERRAR: 'vigencias.cerrar',
  REABRIR_REZAGO: 'vigencias.reabrir_rezago',
} as const

/**
 * Códigos de permisos de PRESUPUESTO
 */
export const PERMISOS_PRESUPUESTO = {
  VER: 'presupuesto.ver',
  CREAR: 'presupuesto.crear',        // Incluye crear vigencias futuras
  MODIFICAR: 'presupuesto.modificar',
  APROBAR: 'presupuesto.aprobar',
} as const

/**
 * Códigos de permisos de CONTABLE
 */
export const PERMISOS_CONTABLE = {
  VER: 'contable.ver',
  REGISTRAR: 'contable.registrar',
  REVISAR: 'contable.revisar',
  REPORTES: 'contable.reportes',
} as const

/**
 * Códigos de permisos de COMERCIAL
 */
export const PERMISOS_COMERCIAL = {
  VER: 'comercial.ver',
  FACTURAR: 'comercial.facturar',
  RECAUDAR: 'comercial.recaudar',
  REPORTES: 'comercial.reportes',
} as const

/**
 * Códigos de permisos de CONTRATACION
 */
export const PERMISOS_CONTRATACION = {
  VER: 'contratacion.ver',
  CREAR: 'contratacion.crear',
  APROBAR: 'contratacion.aprobar',
  SUPERVISAR: 'contratacion.supervisar',
} as const

/**
 * Todos los códigos de permisos
 */
export const TODOS_LOS_PERMISOS = {
  VIGENCIAS: PERMISOS_VIGENCIAS,
  PRESUPUESTO: PERMISOS_PRESUPUESTO,
  CONTABLE: PERMISOS_CONTABLE,
  COMERCIAL: PERMISOS_COMERCIAL,
  CONTRATACION: PERMISOS_CONTRATACION,
} as const

/**
 * Tipo para cualquier código de permiso válido
 */
export type CodigoPermiso = 
  | typeof PERMISOS_VIGENCIAS[keyof typeof PERMISOS_VIGENCIAS]
  | typeof PERMISOS_PRESUPUESTO[keyof typeof PERMISOS_PRESUPUESTO]
  | typeof PERMISOS_CONTABLE[keyof typeof PERMISOS_CONTABLE]
  | typeof PERMISOS_COMERCIAL[keyof typeof PERMISOS_COMERCIAL]
  | typeof PERMISOS_CONTRATACION[keyof typeof PERMISOS_CONTRATACION]
