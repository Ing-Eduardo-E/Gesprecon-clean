/**
 * vigenciaPermissions.ts
 * Sistema GESPRECON - Permisos de Vigencia
 * 
 * Sistema de permisos basado en el estado de la vigencia fiscal
 */

// ============================================================================
// TYPES
// ============================================================================

/**
 * Estados posibles de una vigencia
 */
export type EstadoVigencia = 'ABIERTA' | 'CERRADA' | 'FUTURA' | 'EN_CIERRE'

/**
 * Modos de trabajo según el estado de la vigencia
 */
export type ModoTrabajo = 'operacion' | 'planificacion' | 'consulta'

/**
 * Acciones presupuestales que requieren permisos
 */
export type AccionPresupuestal =
  | 'crear_cdp'
  | 'anular_cdp'
  | 'modificar_cdp'
  | 'crear_rp'
  | 'anular_rp'
  | 'modificar_rp'
  | 'crear_obligacion'
  | 'anular_obligacion'
  | 'crear_pago'
  | 'anular_pago'
  | 'crear_modificacion'
  | 'aprobar_modificacion'
  | 'crear_adicion'
  | 'crear_reduccion'
  | 'crear_traslado'
  | 'crear_presupuesto_inicial'
  | 'modificar_presupuesto'
  | 'cerrar_vigencia'
  | 'reabrir_vigencia'
  | 'consultar'
  | 'exportar'

// ============================================================================
// MATRICES DE PERMISOS
// ============================================================================

/**
 * Permisos por modo de trabajo
 */
const permisosPorModo: Record<ModoTrabajo, AccionPresupuestal[]> = {
  operacion: [
    'crear_cdp',
    'anular_cdp',
    'modificar_cdp',
    'crear_rp',
    'anular_rp',
    'modificar_rp',
    'crear_obligacion',
    'anular_obligacion',
    'crear_pago',
    'anular_pago',
    'crear_modificacion',
    'aprobar_modificacion',
    'crear_adicion',
    'crear_reduccion',
    'crear_traslado',
    'cerrar_vigencia',
    'consultar',
    'exportar',
  ],
  planificacion: [
    'crear_presupuesto_inicial',
    'modificar_presupuesto',
    'crear_modificacion',
    'aprobar_modificacion',
    'crear_adicion',
    'crear_reduccion',
    'crear_traslado',
    'consultar',
    'exportar',
  ],
  consulta: [
    'consultar',
    'exportar',
    'reabrir_vigencia',
  ],
}

/**
 * Mapeo de estado de vigencia a modo de trabajo
 */
const estadoAModo: Record<EstadoVigencia, ModoTrabajo> = {
  ABIERTA: 'operacion',
  FUTURA: 'planificacion',
  CERRADA: 'consulta',
  EN_CIERRE: 'consulta',
}

// ============================================================================
// FUNCIONES DE PERMISOS
// ============================================================================

/**
 * Obtiene el modo de trabajo según el estado de la vigencia
 */
export function getModoTrabajo(estado: EstadoVigencia | null | undefined): ModoTrabajo {
  if (!estado) return 'consulta'
  return estadoAModo[estado] || 'consulta'
}

/**
 * Verifica si tiene permiso para realizar una acción según el estado de la vigencia
 */
export function tienePermiso(
  estado: EstadoVigencia | null | undefined,
  accion: AccionPresupuestal
): boolean {
  const modo = getModoTrabajo(estado)
  const permisosDelModo = permisosPorModo[modo]
  return permisosDelModo.includes(accion)
}

/**
 * Obtiene la descripción del modo de trabajo
 */
export function getDescripcionModo(modo: ModoTrabajo): string {
  const descripciones: Record<ModoTrabajo, string> = {
    operacion: 'Modo Operación - Vigencia Activa',
    planificacion: 'Modo Planificación - Vigencia Futura',
    consulta: 'Modo Consulta - Solo Lectura',
  }
  return descripciones[modo]
}

/**
 * Obtiene el mensaje de error cuando no tiene permiso
 */
export function getMensajeErrorPermiso(
  estado: EstadoVigencia | null | undefined,
  accion: AccionPresupuestal
): string {
  const modo = getModoTrabajo(estado)
  
  const mensajes: Record<ModoTrabajo, string> = {
    operacion: 'Esta acción no está disponible en el modo de operación.',
    planificacion: 'Esta acción solo está disponible cuando la vigencia esté abierta.',
    consulta: 'La vigencia está cerrada. Solo puede consultar información.',
  }
  
  return mensajes[modo]
}

/**
 * Obtiene todas las acciones disponibles para un estado de vigencia
 */
export function getAccionesDisponibles(estado: EstadoVigencia | null | undefined): AccionPresupuestal[] {
  const modo = getModoTrabajo(estado)
  return permisosPorModo[modo]
}

/**
 * Verifica si la vigencia permite operaciones de escritura
 */
export function puedeEscribir(estado: EstadoVigencia | null | undefined): boolean {
  const modo = getModoTrabajo(estado)
  return modo === 'operacion' || modo === 'planificacion'
}

/**
 * Verifica si está en modo solo lectura
 */
export function esSoloLectura(estado: EstadoVigencia | null | undefined): boolean {
  return getModoTrabajo(estado) === 'consulta'
}
