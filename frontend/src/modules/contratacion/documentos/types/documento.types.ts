/**
 * Tipos para Documentos Contractuales
 * Basado en backend: apps/contratacion/domain/enums/tipo_documento_sia.py
 */

// ============================================================================
// ENUMS
// ============================================================================

/**
 * Tipos de documentos según SIA OBSERVA (Contraloría)
 */
export const TipoDocumentoSIA = {
  // Estudios Previos
  ESTUDIO_PREVIO: 'ESTUDIO_PREVIO',
  ESTUDIO_MERCADO: 'ESTUDIO_MERCADO',
  ESTUDIO_CONVENIENCIA: 'ESTUDIO_CONVENIENCIA',

  // Documentos Pre-contractuales
  PLIEGO_CONDICIONES: 'PLIEGO_CONDICIONES',
  TERMINOS_REFERENCIA: 'TERMINOS_REFERENCIA',
  INVITACION_PUBLICA: 'INVITACION_PUBLICA',
  AVISO_CONVOCATORIA: 'AVISO_CONVOCATORIA',

  // Evaluación
  INFORME_EVALUACION: 'INFORME_EVALUACION',
  ACTA_ADJUDICACION: 'ACTA_ADJUDICACION',
  RESOLUCION_ADJUDICACION: 'RESOLUCION_ADJUDICACION',

  // Contratos
  MINUTA_CONTRATO: 'MINUTA_CONTRATO',
  CONTRATO_FIRMADO: 'CONTRATO_FIRMADO',

  // Garantías
  POLIZA_CUMPLIMIENTO: 'POLIZA_CUMPLIMIENTO',
  POLIZA_CALIDAD: 'POLIZA_CALIDAD',
  POLIZA_RESPONSABILIDAD: 'POLIZA_RESPONSABILIDAD',

  // Actas
  ACTA_INICIO: 'ACTA_INICIO',
  ACTA_SUSPENSION: 'ACTA_SUSPENSION',
  ACTA_REINICIO: 'ACTA_REINICIO',
  ACTA_RECEPCION: 'ACTA_RECEPCION',
  ACTA_LIQUIDACION: 'ACTA_LIQUIDACION',

  // Modificaciones
  ADICION_CONTRATO: 'ADICION_CONTRATO',
  PRORROGA_CONTRATO: 'PRORROGA_CONTRATO',
  SUSPENSION_CONTRATO: 'SUSPENSION_CONTRATO',
  TERMINACION_CONTRATO: 'TERMINACION_CONTRATO',

  // Supervisión
  INFORME_SUPERVISION: 'INFORME_SUPERVISION',
  INFORME_INTERVENTORIA: 'INFORME_INTERVENTORIA',

  // Certificaciones
  CERTIFICACION_CDP: 'CERTIFICACION_CDP',
  CERTIFICACION_RP: 'CERTIFICACION_RP',
  PAZ_SALVO: 'PAZ_SALVO',

  // Otros
  DOCUMENTO_GENERICO: 'DOCUMENTO_GENERICO',
} as const;

export type TipoDocumentoSIAType = typeof TipoDocumentoSIA[keyof typeof TipoDocumentoSIA];

export const TIPO_DOCUMENTO_LABELS: Record<TipoDocumentoSIAType, string> = {
  [TipoDocumentoSIA.ESTUDIO_PREVIO]: 'Estudio Previo',
  [TipoDocumentoSIA.ESTUDIO_MERCADO]: 'Estudio de Mercado',
  [TipoDocumentoSIA.ESTUDIO_CONVENIENCIA]: 'Estudio de Conveniencia',
  [TipoDocumentoSIA.PLIEGO_CONDICIONES]: 'Pliego de Condiciones',
  [TipoDocumentoSIA.TERMINOS_REFERENCIA]: 'Términos de Referencia',
  [TipoDocumentoSIA.INVITACION_PUBLICA]: 'Invitación Pública',
  [TipoDocumentoSIA.AVISO_CONVOCATORIA]: 'Aviso de Convocatoria',
  [TipoDocumentoSIA.INFORME_EVALUACION]: 'Informe de Evaluación',
  [TipoDocumentoSIA.ACTA_ADJUDICACION]: 'Acta de Adjudicación',
  [TipoDocumentoSIA.RESOLUCION_ADJUDICACION]: 'Resolución de Adjudicación',
  [TipoDocumentoSIA.MINUTA_CONTRATO]: 'Minuta de Contrato',
  [TipoDocumentoSIA.CONTRATO_FIRMADO]: 'Contrato Firmado',
  [TipoDocumentoSIA.POLIZA_CUMPLIMIENTO]: 'Póliza de Cumplimiento',
  [TipoDocumentoSIA.POLIZA_CALIDAD]: 'Póliza de Calidad',
  [TipoDocumentoSIA.POLIZA_RESPONSABILIDAD]: 'Póliza de Responsabilidad',
  [TipoDocumentoSIA.ACTA_INICIO]: 'Acta de Inicio',
  [TipoDocumentoSIA.ACTA_SUSPENSION]: 'Acta de Suspensión',
  [TipoDocumentoSIA.ACTA_REINICIO]: 'Acta de Reinicio',
  [TipoDocumentoSIA.ACTA_RECEPCION]: 'Acta de Recepción',
  [TipoDocumentoSIA.ACTA_LIQUIDACION]: 'Acta de Liquidación',
  [TipoDocumentoSIA.ADICION_CONTRATO]: 'Adición de Contrato',
  [TipoDocumentoSIA.PRORROGA_CONTRATO]: 'Prórroga de Contrato',
  [TipoDocumentoSIA.SUSPENSION_CONTRATO]: 'Suspensión de Contrato',
  [TipoDocumentoSIA.TERMINACION_CONTRATO]: 'Terminación de Contrato',
  [TipoDocumentoSIA.INFORME_SUPERVISION]: 'Informe de Supervisión',
  [TipoDocumentoSIA.INFORME_INTERVENTORIA]: 'Informe de Interventoría',
  [TipoDocumentoSIA.CERTIFICACION_CDP]: 'Certificación CDP',
  [TipoDocumentoSIA.CERTIFICACION_RP]: 'Certificación RP',
  [TipoDocumentoSIA.PAZ_SALVO]: 'Paz y Salvo',
  [TipoDocumentoSIA.DOCUMENTO_GENERICO]: 'Documento Genérico',
};

/**
 * Estados del documento
 */
export const EstadoDocumento = {
  BORRADOR: 'BORRADOR',
  EN_REVISION: 'EN_REVISION',
  APROBADO: 'APROBADO',
  FIRMADO: 'FIRMADO',
  PUBLICADO: 'PUBLICADO',
  ANULADO: 'ANULADO',
} as const;

export type EstadoDocumentoType = typeof EstadoDocumento[keyof typeof EstadoDocumento];

export const ESTADO_DOCUMENTO_LABELS: Record<EstadoDocumentoType, string> = {
  [EstadoDocumento.BORRADOR]: 'Borrador',
  [EstadoDocumento.EN_REVISION]: 'En Revisión',
  [EstadoDocumento.APROBADO]: 'Aprobado',
  [EstadoDocumento.FIRMADO]: 'Firmado',
  [EstadoDocumento.PUBLICADO]: 'Publicado',
  [EstadoDocumento.ANULADO]: 'Anulado',
};

export const ESTADO_DOCUMENTO_COLORS: Record<EstadoDocumentoType, string> = {
  [EstadoDocumento.BORRADOR]: 'gray',
  [EstadoDocumento.EN_REVISION]: 'yellow',
  [EstadoDocumento.APROBADO]: 'blue',
  [EstadoDocumento.FIRMADO]: 'green',
  [EstadoDocumento.PUBLICADO]: 'purple',
  [EstadoDocumento.ANULADO]: 'red',
};

/**
 * Categorías de documentos (para agrupación en UI)
 */
export const CategoriaDocumento = {
  ESTUDIOS: 'ESTUDIOS',
  PRECONTRACTUALES: 'PRECONTRACTUALES',
  EVALUACION: 'EVALUACION',
  CONTRATOS: 'CONTRATOS',
  GARANTIAS: 'GARANTIAS',
  ACTAS: 'ACTAS',
  MODIFICACIONES: 'MODIFICACIONES',
  SUPERVISION: 'SUPERVISION',
  CERTIFICACIONES: 'CERTIFICACIONES',
  OTROS: 'OTROS',
} as const;

export type CategoriaDocumentoType = typeof CategoriaDocumento[keyof typeof CategoriaDocumento];

/**
 * Mapeo de tipo de documento a categoría
 */
export const DOCUMENTO_CATEGORIA_MAP: Record<TipoDocumentoSIAType, CategoriaDocumentoType> = {
  [TipoDocumentoSIA.ESTUDIO_PREVIO]: CategoriaDocumento.ESTUDIOS,
  [TipoDocumentoSIA.ESTUDIO_MERCADO]: CategoriaDocumento.ESTUDIOS,
  [TipoDocumentoSIA.ESTUDIO_CONVENIENCIA]: CategoriaDocumento.ESTUDIOS,
  [TipoDocumentoSIA.PLIEGO_CONDICIONES]: CategoriaDocumento.PRECONTRACTUALES,
  [TipoDocumentoSIA.TERMINOS_REFERENCIA]: CategoriaDocumento.PRECONTRACTUALES,
  [TipoDocumentoSIA.INVITACION_PUBLICA]: CategoriaDocumento.PRECONTRACTUALES,
  [TipoDocumentoSIA.AVISO_CONVOCATORIA]: CategoriaDocumento.PRECONTRACTUALES,
  [TipoDocumentoSIA.INFORME_EVALUACION]: CategoriaDocumento.EVALUACION,
  [TipoDocumentoSIA.ACTA_ADJUDICACION]: CategoriaDocumento.EVALUACION,
  [TipoDocumentoSIA.RESOLUCION_ADJUDICACION]: CategoriaDocumento.EVALUACION,
  [TipoDocumentoSIA.MINUTA_CONTRATO]: CategoriaDocumento.CONTRATOS,
  [TipoDocumentoSIA.CONTRATO_FIRMADO]: CategoriaDocumento.CONTRATOS,
  [TipoDocumentoSIA.POLIZA_CUMPLIMIENTO]: CategoriaDocumento.GARANTIAS,
  [TipoDocumentoSIA.POLIZA_CALIDAD]: CategoriaDocumento.GARANTIAS,
  [TipoDocumentoSIA.POLIZA_RESPONSABILIDAD]: CategoriaDocumento.GARANTIAS,
  [TipoDocumentoSIA.ACTA_INICIO]: CategoriaDocumento.ACTAS,
  [TipoDocumentoSIA.ACTA_SUSPENSION]: CategoriaDocumento.ACTAS,
  [TipoDocumentoSIA.ACTA_REINICIO]: CategoriaDocumento.ACTAS,
  [TipoDocumentoSIA.ACTA_RECEPCION]: CategoriaDocumento.ACTAS,
  [TipoDocumentoSIA.ACTA_LIQUIDACION]: CategoriaDocumento.ACTAS,
  [TipoDocumentoSIA.ADICION_CONTRATO]: CategoriaDocumento.MODIFICACIONES,
  [TipoDocumentoSIA.PRORROGA_CONTRATO]: CategoriaDocumento.MODIFICACIONES,
  [TipoDocumentoSIA.SUSPENSION_CONTRATO]: CategoriaDocumento.MODIFICACIONES,
  [TipoDocumentoSIA.TERMINACION_CONTRATO]: CategoriaDocumento.MODIFICACIONES,
  [TipoDocumentoSIA.INFORME_SUPERVISION]: CategoriaDocumento.SUPERVISION,
  [TipoDocumentoSIA.INFORME_INTERVENTORIA]: CategoriaDocumento.SUPERVISION,
  [TipoDocumentoSIA.CERTIFICACION_CDP]: CategoriaDocumento.CERTIFICACIONES,
  [TipoDocumentoSIA.CERTIFICACION_RP]: CategoriaDocumento.CERTIFICACIONES,
  [TipoDocumentoSIA.PAZ_SALVO]: CategoriaDocumento.CERTIFICACIONES,
  [TipoDocumentoSIA.DOCUMENTO_GENERICO]: CategoriaDocumento.OTROS,
};

// ============================================================================
// INTERFACES
// ============================================================================

/**
 * Documento Contractual
 */
export interface DocumentoContractual {
  id: number;
  numero_documento: string;
  nombre_documento: string;
  empresa: number;

  // Clasificación
  tipo_documento: TipoDocumentoSIAType;
  categoria?: CategoriaDocumentoType;

  // Relaciones
  proceso_contratacion: number | null;
  estudio_previo: number | null;
  contrato: number | null;
  garantia: number | null;

  // Contenido
  contenido_json: Record<string, unknown> | null;
  contenido_html: string | null;
  plantilla_usada: string | null;

  // Archivos
  ruta_archivo: string | null; // PDF
  ruta_archivo_word: string | null; // DOCX
  tamano_archivo: number | null;
  tamano_archivo_word: number | null;
  hash_archivo: string | null;

  // Fechas de exportación
  fecha_exportacion_pdf: string | null;
  fecha_exportacion_word: string | null;

  // Versionamiento
  version: number;
  documento_original: number | null;
  es_version_actual: boolean;

  // Publicación
  publicado_sec: boolean;
  numero_publicacion_sec: string | null;
  fecha_publicacion_sec: string | null;

  // Estado
  estado: EstadoDocumentoType;
  observaciones: string | null;

  // Auditoría
  creado_por: number;
  fecha_creacion: string;
  aprobado_por: number | null;
  fecha_aprobacion: string | null;

  // URLs de descarga
  url_pdf?: string;
  url_word?: string;
  url_preview?: string;
}

// ============================================================================
// DTOs
// ============================================================================

/**
 * DTO para generar documento
 */
export interface GenerarDocumentoData {
  tipo_documento: TipoDocumentoSIAType;
  proceso_contratacion_id?: number;
  contrato_id?: number;
  estudio_previo_id?: number;
  datos_adicionales?: Record<string, unknown>;
  numero_documento?: string;
}

/**
 * Respuesta de generar documento
 */
export interface GenerarDocumentoResponse {
  success: boolean;
  message: string;
  data: DocumentoContractual;
}

/**
 * DTO para exportar a PDF
 */
export interface ExportarPDFData {
  watermark?: string;
  save_to_storage?: boolean;
}

/**
 * DTO para exportar a Word
 */
export interface ExportarWordData {
  save_to_storage?: boolean;
  use_context?: boolean;
}

/**
 * Filtros para búsqueda de documentos
 */
export interface DocumentosFilters {
  tipo_documento?: TipoDocumentoSIAType | TipoDocumentoSIAType[];
  categoria?: CategoriaDocumentoType;
  estado?: EstadoDocumentoType | EstadoDocumentoType[];
  es_version_actual?: boolean;
  publicado_sec?: boolean;
  proceso_contratacion?: number;
  contrato?: number;
  estudio_previo?: number;
  search?: string;
  ordering?: string;
  page?: number;
  page_size?: number;
}

/**
 * Respuesta paginada de documentos
 */
export interface DocumentosPaginatedResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: DocumentoContractual[];
}

// ============================================================================
// UTILIDADES
// ============================================================================

/**
 * Opciones de tipos de documento agrupadas por categoría
 */
export const TIPO_DOCUMENTO_OPTIONS_BY_CATEGORY = {
  [CategoriaDocumento.ESTUDIOS]: [
    { value: TipoDocumentoSIA.ESTUDIO_PREVIO, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.ESTUDIO_PREVIO] },
    { value: TipoDocumentoSIA.ESTUDIO_MERCADO, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.ESTUDIO_MERCADO] },
    { value: TipoDocumentoSIA.ESTUDIO_CONVENIENCIA, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.ESTUDIO_CONVENIENCIA] },
  ],
  [CategoriaDocumento.PRECONTRACTUALES]: [
    { value: TipoDocumentoSIA.PLIEGO_CONDICIONES, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.PLIEGO_CONDICIONES] },
    { value: TipoDocumentoSIA.TERMINOS_REFERENCIA, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.TERMINOS_REFERENCIA] },
    { value: TipoDocumentoSIA.INVITACION_PUBLICA, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.INVITACION_PUBLICA] },
    { value: TipoDocumentoSIA.AVISO_CONVOCATORIA, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.AVISO_CONVOCATORIA] },
  ],
  [CategoriaDocumento.CONTRATOS]: [
    { value: TipoDocumentoSIA.MINUTA_CONTRATO, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.MINUTA_CONTRATO] },
    { value: TipoDocumentoSIA.CONTRATO_FIRMADO, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.CONTRATO_FIRMADO] },
  ],
  [CategoriaDocumento.ACTAS]: [
    { value: TipoDocumentoSIA.ACTA_INICIO, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.ACTA_INICIO] },
    { value: TipoDocumentoSIA.ACTA_SUSPENSION, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.ACTA_SUSPENSION] },
    { value: TipoDocumentoSIA.ACTA_REINICIO, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.ACTA_REINICIO] },
    { value: TipoDocumentoSIA.ACTA_RECEPCION, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.ACTA_RECEPCION] },
    { value: TipoDocumentoSIA.ACTA_LIQUIDACION, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.ACTA_LIQUIDACION] },
  ],
  [CategoriaDocumento.MODIFICACIONES]: [
    { value: TipoDocumentoSIA.ADICION_CONTRATO, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.ADICION_CONTRATO] },
    { value: TipoDocumentoSIA.PRORROGA_CONTRATO, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.PRORROGA_CONTRATO] },
    { value: TipoDocumentoSIA.SUSPENSION_CONTRATO, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.SUSPENSION_CONTRATO] },
    { value: TipoDocumentoSIA.TERMINACION_CONTRATO, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.TERMINACION_CONTRATO] },
  ],
  [CategoriaDocumento.CERTIFICACIONES]: [
    { value: TipoDocumentoSIA.CERTIFICACION_CDP, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.CERTIFICACION_CDP] },
    { value: TipoDocumentoSIA.CERTIFICACION_RP, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.CERTIFICACION_RP] },
    { value: TipoDocumentoSIA.PAZ_SALVO, label: TIPO_DOCUMENTO_LABELS[TipoDocumentoSIA.PAZ_SALVO] },
  ],
};

export const TIPO_DOCUMENTO_OPTIONS = Object.entries(TIPO_DOCUMENTO_LABELS).map(
  ([value, label]) => ({ value, label })
);

export const ESTADO_DOCUMENTO_OPTIONS = Object.entries(ESTADO_DOCUMENTO_LABELS).map(
  ([value, label]) => ({ value, label })
);

/**
 * Obtiene la categoría de un tipo de documento
 */
export function getCategoriaDocumento(tipoDocumento: TipoDocumentoSIAType): CategoriaDocumentoType {
  return DOCUMENTO_CATEGORIA_MAP[tipoDocumento] || CategoriaDocumento.OTROS;
}
