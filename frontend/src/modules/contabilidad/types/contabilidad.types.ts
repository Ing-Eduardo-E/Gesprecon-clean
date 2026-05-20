/**
 * Tipos base para el módulo de contabilidad
 */

// Tipos base para respuestas de API
export interface ApiResponse<T> {
  data: T
  message?: string
  status: number
  success: boolean
}

export interface PaginatedResponse<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

// Tipos para filtros y búsqueda
export interface FiltrosBase {
  page?: number
  page_size?: number
  ordering?: string
  search?: string
}

export interface FiltrosFecha {
  fecha_inicio?: string
  fecha_fin?: string
}

// Tipos para moneda y valores
export interface ValorMonetario {
  valor: number
  moneda: string
  tasa_cambio?: number
}

// Tipos para auditoría
export interface CamposAuditoria {
  id: string
  creado_en: string
  modificado_en: string
  creado_por?: string
  modificado_por?: string
  activo: boolean
}

// Tipos para empresa
export interface EmpresaBase {
  id: string
  nombre: string
  nit: string
}

// Enumeraciones comunes
export const EstadoRegistro = {
  ACTIVO: 'ACTIVO',
  INACTIVO: 'INACTIVO'
} as const

export type EstadoRegistroType = typeof EstadoRegistro[keyof typeof EstadoRegistro]

export const Moneda = {
  COP: 'COP',
  USD: 'USD',
  EUR: 'EUR'
} as const

export type MonedaType = typeof Moneda[keyof typeof Moneda]

// Tipos para exportación
export interface OpcionesExportacion {
  formato: 'excel' | 'pdf' | 'csv'
  incluir_encabezados: boolean
  incluir_totales: boolean
  filtros?: Record<string, unknown>
}

// Tipos para validación
export interface ErrorValidacion {
  campo: string
  mensaje: string
  valor?: unknown
}

export interface ResultadoValidacion {
  valido: boolean
  errores: ErrorValidacion[]
  advertencias: string[]
}

// Tipos para acciones del módulo
export type AccionModulo =
  | 'crear'
  | 'editar'
  | 'eliminar'
  | 'aprobar'
  | 'rechazar'
  | 'anular'
  | 'contabilizar'
  | 'exportar'
  | 'imprimir'

// Tipos para permisos
export interface PermisoModulo {
  modulo: string
  acciones: AccionModulo[]
}

// Tipos para notificaciones
export interface NotificacionContable {
  id: string
  tipo: 'info' | 'warning' | 'error' | 'success'
  titulo: string
  mensaje: string
  fecha: string
  leida: boolean
}

// Tipos para resúmenes y métricas
export interface MetricaContable {
  etiqueta: string
  valor: number | string
  formato?: 'moneda' | 'porcentaje' | 'numero' | 'texto'
  tendencia?: {
    valor: number
    direccion: 'up' | 'down' | 'stable'
  }
}

export interface ResumenPeriodo {
  periodo: string
  total_debitos: number
  total_creditos: number
  saldo: number
  numero_asientos: number
  asientos_pendientes: number
}

// Tipo para Centro de Costo (Frontend)
export interface CentroCosto {
  id: string
  codigo: string
  nombre: string
  descripcion?: string
  activo: boolean
  empresa: string
}

// Tipos para Taxonomía SUI y XBRL
export interface TaxonomiaSUI {
  id: string
  codigo: string
  nombre: string
  descripcion?: string
  version: string
  activo: boolean
}

export interface MapeoTaxonomiaSUI {
  id: string
  cuenta_contable: string
  concepto_sui: string
  empresa: string
  cuenta_detalle?: { id: string; codigo: string; nombre_cuenta: string; codigo_completo?: string }
  concepto_detalle?: TaxonomiaSUI
}

export interface ResultadoXBRL {
  data: Array<{
    codigo: string
    nombre: string
    saldo_inicial: number
    debito: number
    credito: number
    saldo_final: number
  }>
  xml: string
  metadata: {
    empresa: string
    periodo: string
    formato: string
  }
}

// ── Nuevos tipos RCP-CGN ────────────────────────────────────────────

export type EstadoPeriodo = 'ABIERTO' | 'CERRADO' | 'PENDIENTE'

export interface PeriodoContable {
  id: number
  empresa: number
  vigencia: number
  mes: number
  estado: EstadoPeriodo
  fecha_apertura: string | null
  fecha_cierre: string | null
  notas_cierre: string | null
  esta_abierto: boolean
  esta_cerrado: boolean
  nombre_mes: string
  codigo_periodo: string
  created_at: string
}

export interface SoporteContable {
  id: number
  empresa: number
  vigencia: number
  tipo: string
  tipo_display?: string
  numero: string
  fecha: string
  descripcion: string
  descripcion_tercero: string
  valor_total: string
  comprobante: number | null
  archivo: string | null
  dependencia: string
  created_at: string
}

export interface PoliticaContable {
  id: number
  empresa: number
  vigencia: number
  tipo: string
  tipo_display?: string
  categoria: string
  categoria_display?: string
  titulo: string
  contenido: string
  referencia_normativa: string
  activa: boolean
  version: number
  aprobado_por: string
  fecha_aprobacion: string | null
  created_at: string
}

export interface NotaEstadosFinancieros {
  id: number
  empresa: number
  vigencia: number
  numero_nota: number
  orden: number
  titulo: string
  estado_financiero: string
  estado_financiero_display?: string
  contenido: string
  publicada: boolean
  fecha_corte: string | null
  created_at: string
}

export interface ParametrizacionEntidad {
  id: number
  empresa: number
  marco_normativo: string
  marco_normativo_display?: string
  codigo_chip: string
  municipio: string
  departamento: string
  representante_legal: string
  cargo_representante: string
  contador: string
  tarjeta_profesional_contador: string
  mes_inicio_vigencia: number
  updated_at: string
  created_at: string
}

export interface FiltrosVigencia extends FiltrosBase {
  vigencia?: number
}
