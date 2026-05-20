/**
 * Tipos TypeScript para Catálogos Contables
 */

export type TipoEntidadContable = 'PUBLICA' | 'EICE'

export type ModoImportacionContable = 'AGREGAR_NUEVOS' | 'AGREGAR'

export type NaturalezaContable = 'DEBITO' | 'CREDITO'

export interface CatalogoContable {
  id: number
  codigo: string
  denominacion: string
  tipo_entidad: TipoEntidadContable
  clase_contable: number
  nivel: number
  naturaleza: NaturalezaContable
  created_at: string
  updated_at: string
}

export interface EstadisticasContable {
  tipo_entidad: TipoEntidadContable
  total_cuentas: number
  por_clase: Record<string, number>
  cuentas_debito: number
  cuentas_credito: number
}

export interface ResultadoImportacionContable {
  tipo_entidad: TipoEntidadContable
  modo: ModoImportacionContable
  total_filas: number
  exitosos: number
  omitidos: number
  errores: number
  validacion_solo: boolean
  detalles_errores?: Array<{
    fila: number
    codigo: string
    error: string
  }>
  mensaje: string
}

export interface ImportarContablesParams {
  tipo_entidad: TipoEntidadContable
  modo: ModoImportacionContable
  archivo_csv: File
  validar_solo?: boolean
}

export interface EliminarCatalogoParams {
  tipo_entidad: TipoEntidadContable
  confirmar: boolean
}

export interface AutocompletadoParams {
  tipo_presupuesto: 'INGRESO' | 'GASTO'
  campo: 'contabilidad_1' | 'contabilidad_2'
  busqueda?: string
}

export interface OpcionAutocompletado {
  codigo: string
  nombre: string
  label: string
}
