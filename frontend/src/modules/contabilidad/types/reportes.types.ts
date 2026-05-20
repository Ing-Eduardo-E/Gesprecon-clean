/**
 * Tipos para el módulo de Exportación de Reportes Contables
 */

// ── Plataformas y Estados ──

export type PlataformaReporte =
  | 'CHIP_ICPC' | 'CHIP_BDME' | 'CHIP_ECIC' | 'CHIP_CUIPO'
  | 'SIA'
  | 'SUI_ANUAL' | 'SUI_IFE' | 'SUI_FC'
  | 'WEB'

export type EstadoReporte = 'PENDIENTE' | 'GENERADO' | 'ENVIADO' | 'ACEPTADO' | 'RECHAZADO' | 'ERROR'
export type FormatoArchivo = 'TXT' | 'CSV' | 'XBRL' | 'PDF' | 'XLSX'
export type EstadoAlerta = 'critico' | 'urgente' | 'proximo' | 'normal' | 'completado'

// ── Respuestas de generación ──

export interface ResultadoExportacion {
  success: boolean
  archivo?: string
  nombre_archivo?: string
  registros_count?: number
  valido_tamano?: boolean
  errores?: string[]
  message?: string
}

// ── Reporte Generado ──

export interface ReporteGenerado {
  id: number
  empresa: number
  plataforma: PlataformaReporte
  plataforma_display: string
  categoria: string
  periodo: string
  estado: EstadoReporte
  estado_display: string
  nombre_archivo: string
  ruta_archivo: string
  formato_archivo: FormatoArchivo
  formato_display: string
  tamano_bytes: number
  fecha_generacion: string | null
  fecha_envio: string | null
  observaciones: string
  errores: string
  generado_por: string
  created_at: string
  updated_at: string
}

// ── Calendario de Reportes ──

export interface CalendarioReporte {
  id: number
  empresa: number
  plataforma: string
  categoria: string
  periodo: string
  fecha_corte: string
  fecha_limite: string
  completado: boolean
  reporte_detalle: ReporteGenerado | null
  dias_restantes: number
  estado_alerta: EstadoAlerta
  created_at: string
  updated_at: string
}

// ── Dashboard ──

export interface ResumenPlataforma {
  plataforma: string
  total: number
  generados: number
  enviados: number
  aceptados: number
  errores: number
}

export interface DashboardReportes {
  resumen_plataformas: ResumenPlataforma[]
  proximos_vencimientos: CalendarioReporte[]
  reportes_con_error: ReporteGenerado[]
  ultimo_generado: ReporteGenerado | null
  total_reportes: number
}

// ── Parámetros de generación ──

export interface ParamsCHIPICPC {
  vigencia: number
  formulario: 'CGN2015_001' | 'CGN2015_002' | 'CGN2016C01'
}

export interface ParamsCHIPBDME {
  vigencia: number
  semestre: 1 | 2
  smmlv?: number
}

export interface ParamsCHIPECIC {
  vigencia: number
}

export interface ParamsSIA {
  vigencia: number
  mes?: number
}

export interface ParamsSUI {
  fecha_inicio: string
  fecha_fin: string
}

export interface ParamsSUIVigencia {
  vigencia: number
}

// ── Definiciones de formularios disponibles ──

export interface FormularioDisponible {
  id: string
  nombre: string
  plataforma: PlataformaReporte
  formato: FormatoArchivo
  descripcion: string
  icono: string
  frecuencia: string  // 'Anual', 'Semestral', 'Trimestral', 'Mensual'
  obligatorio: boolean
}
