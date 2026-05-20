/**
 * Tipos para Nómina Electrónica Colombia - DIAN
 * Resolución DIAN 000013 de 2021
 * Anexo Técnico de Nómina Electrónica v1.0
 */

// ============================================
// ENUMS: Estados y Tipos de Documentos
// ============================================

export type EstadoDIAN =
  | 'pendiente'      // Pendiente de generar XML
  | 'generado'       // XML generado, pendiente envío
  | 'enviado'        // Enviado a DIAN, esperando respuesta
  | 'procesando'     // DIAN procesando
  | 'aceptado'       // Aceptado por DIAN
  | 'rechazado'      // Rechazado por DIAN
  | 'error';         // Error técnico

export type TipoDocumentoNE =
  | 'NOM'   // Nómina Individual
  | 'NOA';  // Nota de Ajuste

export type AmbienteNE = 'produccion' | 'pruebas';
export type ProveedorNE = 'dian' | 'cadena' | 'gosocket' | 'factureya';

// ============================================
// INTERFACES: Documentos de Nómina Electrónica
// ============================================

/**
 * Documento de Nómina Electrónica (lista)
 */
export interface DocumentoNEListItem {
  id: number;
  numero_completo: string;
  tipo_documento: TipoDocumentoNE;
  tipo_documento_display: string;
  empleado_codigo: string;
  empleado_nombre: string;
  periodo_codigo: string;
  fecha_generacion: string | null;
  fecha_emision: string | null;
  devengados: number;
  deducciones: number;
  total_pagar: number;
  estado_dian: EstadoDIAN;
  estado_dian_display: string;
  cune: string | null;
  intentos_envio: number;
  created_at: string;
}

/**
 * Información del empleado en documento
 */
export interface EmpleadoDocumentoNE {
  id: number;
  codigo: string;
  nombre_completo: string;
  tipo_identificacion: string;
  numero_identificacion: string;
  cargo: string;
}

/**
 * Información del periodo en documento
 */
export interface PeriodoDocumentoNE {
  id: number;
  codigo: string;
  anio: number;
  mes: number;
  tipo_periodo: string;
  fecha_inicio: string;
  fecha_fin: string;
}

/**
 * Documento de Nómina Electrónica (detalle)
 */
export interface DocumentoNEDetail {
  id: number;
  numero_completo: string;
  prefijo: string;
  numero: number;
  tipo_documento: TipoDocumentoNE;
  tipo_documento_display: string;
  empleado: EmpleadoDocumentoNE | null;
  periodo: PeriodoDocumentoNE | null;
  fecha_generacion: string | null;
  fecha_emision: string | null;
  fecha_inicio_pago: string | null;
  fecha_fin_pago: string | null;
  fecha_pago: string | null;
  devengados: number;
  deducciones: number;
  total_pagar: number;
  cune: string | null;
  estado_dian: EstadoDIAN;
  estado_dian_display: string;
  fecha_envio: string | null;
  fecha_respuesta: string | null;
  track_id: string | null;
  codigo_respuesta: string | null;
  mensaje_respuesta: string | null;
  errores: string | null;
  intentos_envio: number;
  ultimo_error: string | null;
  documento_referencia: number | null;
  documento_referencia_numero: string | null;
  observaciones: string | null;
  created_at: string;
  updated_at: string;
}

// ============================================
// INTERFACES: Configuración
// ============================================

/**
 * Configuración de Nómina Electrónica
 */
export interface ConfigNominaElectronica {
  habilitado: boolean;
  ambiente: AmbienteNE;
  ambiente_display: string;
  proveedor: ProveedorNE;
  proveedor_display: string;
  numero_resolucion: string | null;
  fecha_resolucion: string | null;
  prefijo: string;
  rango_desde: number;
  rango_hasta: number;
  software_id: string | null;
  software_pin?: string; // write-only
  certificado_url: string | null;
  certificado_password?: string; // write-only
  test_set_id: string | null;
  fecha_habilitacion: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConfigNEUpdateData {
  habilitado?: boolean;
  ambiente?: AmbienteNE;
  proveedor?: ProveedorNE;
  numero_resolucion?: string;
  fecha_resolucion?: string;
  prefijo?: string;
  rango_desde?: number;
  rango_hasta?: number;
  software_id?: string;
  software_pin?: string;
  certificado_url?: string;
  certificado_password?: string;
  test_set_id?: string;
}

/**
 * Datos para generar una nota de ajuste
 */
export type TipoNotaAjuste = 'reemplazo' | 'eliminacion';

export interface NotaAjusteRequest {
  documento_original_id: number;
  nomina_empleado_id: number;
  tipo_nota?: TipoNotaAjuste;
  observaciones?: string;
}

// ============================================
// INTERFACES: Resultados de Operaciones
// ============================================

/**
 * Resultado de generación de documento
 */
export interface ResultadoGeneracion {
  exitoso: boolean;
  documento_id: number | null;
  numero_documento: string;
  cune: string;
  mensaje: string;
  errores: string[];
}

/**
 * Resultado de envío a DIAN
 */
export interface ResultadoEnvio {
  exitoso: boolean;
  documento_id: number;
  numero_documento: string;
  cune: string;
  track_id: string;
  estado_dian: EstadoDIAN;
  mensaje: string;
  errores: string[];
  tiempo_ms: number;
}

/**
 * Resumen de generación masiva
 */
export interface ResumenGeneracion {
  total_procesados: number;
  exitosos: number;
  fallidos: number;
  resultados: ResultadoGeneracion[];
}

/**
 * Resumen de envío masivo
 */
export interface ResumenEnvio {
  mensaje: string;
  total: number;
  exitosos: number;
  fallidos: number;
  resultados: Array<{
    documento_id: number;
    numero_documento: string;
    exitoso: boolean;
    estado_dian: EstadoDIAN;
    mensaje: string;
  }>;
}

// ============================================
// INTERFACES: Estadísticas
// ============================================

/**
 * Estadísticas de Nómina Electrónica por periodo
 */
export interface EstadisticasNE {
  total_nominas: number;
  total_documentos: number;
  pendientes_generar: number;
  por_estado: {
    pendiente: number;
    generado: number;
    enviado: number;
    procesando: number;
    aceptado: number;
    rechazado: number;
    error: number;
  };
  totales: {
    devengados: number;
    deducciones: number;
    total_pagar: number;
  };
}

/**
 * Validación de configuración
 */
export interface ValidacionConfig {
  valido: boolean;
  errores: string[];
}

// ============================================
// INTERFACES: Filtros y Paginación
// ============================================

export interface DocumentoNEFilters {
  estado_dian?: EstadoDIAN;
  tipo_documento?: TipoDocumentoNE;
  periodo?: number;
  search?: string;
  ordering?: string;
  page?: number;
  page_size?: number;
}

export interface PaginatedDocumentosNE {
  count: number;
  next: string | null;
  previous: string | null;
  results: DocumentoNEListItem[];
}

// ============================================
// CONSTANTES: Opciones de Formularios
// ============================================

export const ESTADOS_DIAN = [
  { value: 'pendiente', label: 'Pendiente', color: 'gray' },
  { value: 'generado', label: 'Generado', color: 'blue' },
  { value: 'enviado', label: 'Enviado', color: 'yellow' },
  { value: 'procesando', label: 'Procesando', color: 'orange' },
  { value: 'aceptado', label: 'Aceptado', color: 'green' },
  { value: 'rechazado', label: 'Rechazado', color: 'red' },
  { value: 'error', label: 'Error', color: 'red' },
] as const;

export const TIPOS_DOCUMENTO_NE = [
  { value: 'NOM', label: 'Nómina Individual' },
  { value: 'NOA', label: 'Nota de Ajuste' },
] as const;

export const AMBIENTES_NE = [
  { value: 'produccion', label: 'Producción' },
  { value: 'pruebas', label: 'Pruebas (Habilitación)' },
] as const;

export const PROVEEDORES_NE = [
  { value: 'dian', label: 'DIAN Directo' },
  { value: 'cadena', label: 'Cadena' },
  { value: 'gosocket', label: 'GoSocket' },
  { value: 'factureya', label: 'Facture Ya' },
] as const;

/**
 * Helper para obtener color de badge según estado
 */
export const getEstadoDIANColor = (estado: EstadoDIAN): string => {
  const estadoConfig = ESTADOS_DIAN.find(e => e.value === estado);
  return estadoConfig?.color || 'gray';
};

/**
 * Helper para obtener variante de badge según estado
 */
export const getEstadoDIANVariant = (estado: EstadoDIAN): 'default' | 'secondary' | 'destructive' | 'outline' => {
  switch (estado) {
    case 'aceptado':
      return 'default';
    case 'rechazado':
    case 'error':
      return 'destructive';
    case 'generado':
    case 'enviado':
    case 'procesando':
      return 'secondary';
    default:
      return 'outline';
  }
};
