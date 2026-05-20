/**
 * Tipos para modificaciones presupuestales
 * Incluye adiciones, reducciones, créditos, aplazamientos y desaplazamientos
 * Soporta tanto modificaciones simples como compuestas (múltiples tipos en un acto)
 */

export const TipoModificacion = {
  ADICION: 'ADICION',
  REDUCCION: 'REDUCCION',
  CREDITO: 'CREDITO',
  CONTRACREDITO: 'CONTRACREDITO',
  APLAZAMIENTO: 'APLAZAMIENTO',
  DESAPLAZAMIENTO: 'DESAPLAZAMIENTO'
} as const

export type TipoModificacion = typeof TipoModificacion[keyof typeof TipoModificacion]

/**
 * Reglas de negocio según Decreto 111/1996 y documento de arquitectura:
 * 
 * 1. ADICION: Aumenta ingresos Y gastos simultáneamente en igual cuantía
 * 2. REDUCCION: Disminuye ingresos Y gastos simultáneamente en igual cuantía  
 * 3. CONTRACREDITO: Traslada recursos entre cuentas de gastos (no afecta ingresos)
 *    - Selecciona rubro origen → Muestra disponibilidad → Monto → Rubro destino → Valida equilibrio
 * 4. APLAZAMIENTO: Difiere ejecución presupuestal (requiere investigación adicional)
 * 5. DESAPLAZAMIENTO: Revierte aplazamiento (requiere investigación adicional)
 * 
 * INCOMPATIBILIDADES ESTRICTAS:
 * - ADICION ↔️ REDUCCION (son mutuamente excluyentes)
 * - APLAZAMIENTO ↔️ DESAPLAZAMIENTO (son mutuamente excluyentes)
 */
export const MODIFICACIONES_INCOMPATIBLES: Record<TipoModificacion, TipoModificacion[]> = {
  ADICION: ['REDUCCION'],
  REDUCCION: ['ADICION'],
  CREDITO: [],
  CONTRACREDITO: [],
  APLAZAMIENTO: ['DESAPLAZAMIENTO'],
  DESAPLAZAMIENTO: ['APLAZAMIENTO']
}

// Matriz de compatibilidad: para cada tipo, qué otros tipos son compatibles
export const MODIFICACIONES_COMPATIBLES: Record<TipoModificacion, TipoModificacion[]> = {
  ADICION: ['CREDITO', 'CONTRACREDITO', 'APLAZAMIENTO', 'DESAPLAZAMIENTO'],
  REDUCCION: ['CREDITO', 'CONTRACREDITO', 'APLAZAMIENTO', 'DESAPLAZAMIENTO'],
  CREDITO: ['ADICION', 'REDUCCION', 'CONTRACREDITO', 'APLAZAMIENTO', 'DESAPLAZAMIENTO'],
  CONTRACREDITO: ['ADICION', 'REDUCCION', 'CREDITO', 'APLAZAMIENTO', 'DESAPLAZAMIENTO'],
  APLAZAMIENTO: ['ADICION', 'REDUCCION', 'CREDITO', 'CONTRACREDITO'],
  DESAPLAZAMIENTO: ['ADICION', 'REDUCCION', 'CREDITO', 'CONTRACREDITO']
}

export const EstadoModificacion = {
  BORRADOR: 'BORRADOR',
  APROBADO: 'APROBADO',
  RECHAZADO: 'RECHAZADO',
  EJECUTADO: 'EJECUTADO',
  DEVUELTO: 'DEVUELTO'
} as const

export type EstadoModificacion = typeof EstadoModificacion[keyof typeof EstadoModificacion]

export const AmbitoAfectacion = {
  SOLO_GASTOS: 'SOLO_GASTOS',
  INGRESOS_Y_GASTOS: 'INGRESOS_Y_GASTOS'
} as const

export type AmbitoAfectacion = typeof AmbitoAfectacion[keyof typeof AmbitoAfectacion]

export interface RubroAfectado {
  rubro_id: number
  codigo_completo: string
  nombre_cuenta: string
  presupuesto_actual: number
  valor_modificacion: number
  presupuesto_nuevo: number
  justificacion: string
}

export interface ModificacionPresupuestal {
  id?: number
  // Ahora soporta múltiples tipos (modificación compuesta)
  tipos_modificacion: TipoModificacion[]
  // Mantener compatibilidad con API legacy
  tipo_modificacion?: TipoModificacion
  ambito_afectacion: AmbitoAfectacion
  vigencia_fiscal: number
  empresa_id: number
  
  // Acto administrativo (puede agrupar múltiples tipos)
  numero_acto_administrativo?: string
  tipo_acto?: 'RESOLUCION' | 'ACUERDO' | 'DECRETO'
  fecha_expedicion?: string
  
  // Información general
  objeto: string
  valor_total: number
  
  // Documento adjunto
  documento_acto?: File | string
  documento_acto_url?: string
  
  // Rubros afectados (ahora clasificados por tipo de operación)
  rubros_ingresos_afectados: RubroAfectado[]
  rubros_gastos_afectados: RubroAfectado[]
  
  // Clasificación de operaciones (para modificaciones compuestas)
  clasificacion_operaciones?: {
    adicion?: { total: number, rubros_ids: number[] }
    reduccion?: { total: number, rubros_ids: number[] }
    credito?: { total: number, rubros_ids: number[] }
    contracredito?: { total: number, rubros_ids: number[] }
  }
  
  // Detalles del backend (array de detalles para todas las operaciones)
  detalles?: DetalleModificacion[]

  // Flag para modificaciones compuestas
  es_modificacion_compuesta?: boolean

  // Control y seguimiento (calculado automáticamente)
  estado: EstadoModificacion
  created_at?: string
  created_by?: string
  updated_at?: string
}

export interface FuenteFinanciacion {
  id: number
  nombre: string
  codigo: string
  descripcion: string
}

export interface DocumentoSoporte {
  id: number
  nombre_archivo: string
  url: string
  tipo_documento: string
  fecha_subida: string
}

// Datos para crear un rubro nuevo
export interface DatosRubroNuevo {
  codigo_rubro_nuevo: string
  nombre_rubro_nuevo: string
  nivel_rubro_nuevo: number
  tipo_cuenta_nuevo: 'A' | 'C'
}

// Item de rubro en el formulario - puede ser existente o nuevo
export interface RubroFormulario {
  // Opción 1: Rubro existente
  rubro_id?: number
  
  // Opción 2: Crear rubro nuevo
  es_rubro_nuevo?: boolean
  datos_rubro_nuevo?: DatosRubroNuevo
  
  // Comunes a ambos
  valor_modificacion: number
  justificacion: string
}

// Para el formulario
export interface FormularioModificacion {
  // Información básica - Soporta modo simple O compuesto
  tipos_modificacion: TipoModificacion[]
  tipo_modificacion?: TipoModificacion // Compatibilidad legacy
  es_modificacion_compuesta: boolean // Flag para UI
  vigencia_fiscal: number
  
  // Acto administrativo
  numero_acto_administrativo?: string
  tipo_acto?: 'RESOLUCION' | 'ACUERDO' | 'DECRETO'
  fecha_expedicion?: string
  
  // Descripción
  objeto: string
  
  // Documento soporte
  documento_acto?: File
  
  // Rubros (se agregan dinámicamente) - ahora soportan rubros nuevos
  rubros_ingresos: RubroFormulario[]
  rubros_gastos: RubroFormulario[]
  
  // Rubros para traslados (CONTRACREDITO/CREDITO)
  rubros_contracredito: RubroFormulario[]  // Rubros origen (disminuyen)
  rubros_credito: RubroFormulario[]        // Rubros destino (aumentan)
  
  // Rubros para aplazamientos/desaplazamientos
  rubros_aplazamiento: RubroFormulario[]   // Rubros a congelar/descongelar
}

// Respuestas de validación
export interface ValidacionEquilibrio {
  equilibrado: boolean
  total_creditos: number
  total_contracreditos: number
  diferencia: number
  mensaje: string
  // Para modificaciones compuestas: validación por cada tipo
  validaciones_por_tipo?: Record<TipoModificacion, {
    equilibrado: boolean
    total: number
    mensaje: string
  }>
}

export interface ValidacionModificacion {
  valida: boolean
  errores: string[]
  advertencias: string[]
}

// DTOs para comunicación con backend
export interface DetalleModificacion {
  id?: number
  rubro?: number
  rubro_id?: number
  rubro_codigo?: string
  rubro_nombre?: string
  rubro_obj?: { id: number; codigo_completo: string; nombre_cuenta: string }
  tipo_movimiento: 'AUMENTO' | 'DISMINUCION' | 'CONTRACREDITO' | 'CREDITO' | 'APLAZAMIENTO' | 'DESAPLAZAMIENTO'
  presupuesto_afectado: 'INGRESO' | 'INGRESOS' | 'GASTO' | 'GASTOS'
  monto: number
  saldo_anterior?: number
  saldo_posterior?: number
  justificacion: string
  // Para rubros nuevos
  codigo_rubro_nuevo?: string
  nombre_rubro_nuevo?: string
  nivel_rubro_nuevo?: number
  tipo_cuenta_nuevo?: 'A' | 'B' | 'C'
  // Para modificaciones compuestas: clasificar cada detalle
  tipo_operacion?: TipoModificacion
}

export interface CrearSolicitudDTO {
  vigencia_fiscal: number
  // Soporta ambos modos: simple y compuesto
  tipos_modificacion?: TipoModificacion[]
  tipo_modificacion?: string // Compatibilidad legacy
  justificacion: string
  detalles: DetalleModificacion[]
}

export interface AprobarSolicitudDTO {
  concepto: 'APROBADO' | 'RECHAZADO'
  observaciones?: string
}

// Respuesta de estadísticas del dashboard
export interface EstadoPorEstado {
  estado: string
  total: number
}

export interface TipoPorTipo {
  tipo_modificacion: string
  total: number
  valor_total: string
}

export interface EstadisticasModificaciones {
  total_solicitudes: number
  por_estado: EstadoPorEstado[]
  por_tipo: TipoPorTipo[]
  valor_adiciones: string
  valor_reducciones: string
}

// ===============================================================
// VALIDACIÓN DE COMPATIBILIDAD ENTRE TIPOS DE MODIFICACIONES
// ===============================================================

export interface ValidacionCompatibilidad {
  es_compatible: boolean
  tipos_validados: TipoModificacion[]
  incompatibilidades: Array<{
    tipo1: TipoModificacion
    tipo2: TipoModificacion
    razon: string
  }>
  advertencias: string[]
  sugerencias: string[]
}

export interface ResultadoValidacionTipo {
  tipo: TipoModificacion
  valido: boolean
  errores: string[]
  total_operaciones: number
  equilibrio_requerido: boolean
  equilibrio_cumplido: boolean
}
