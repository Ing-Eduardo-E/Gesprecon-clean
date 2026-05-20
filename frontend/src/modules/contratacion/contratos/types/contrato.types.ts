/**
 * Tipos y enums para el módulo de Contratación
 * Basado en backend: apps/contratacion/domain/enums/
 */

// ============================================================================
// ENUMS
// ============================================================================

/**
 * Tipos de contratación según Ley 80/1993
 */
export const TipoContratacion = {
  OBRA_PUBLICA: 'OBRA_PUBLICA',
  CONSULTORIA: 'CONSULTORIA',
  PRESTACION_SERVICIOS: 'PRESTACION_SERVICIOS',
  SUMINISTRO: 'SUMINISTRO',
  CONCESION: 'CONCESION',
  INTERADMINISTRATIVO: 'INTERADMINISTRATIVO',
  CONVENIO_ASOCIACION: 'CONVENIO_ASOCIACION',
  ARRENDAMIENTO: 'ARRENDAMIENTO',
  COMODATO: 'COMODATO',
  ENCARGO_FIDUCIARIO: 'ENCARGO_FIDUCIARIO',
} as const;

export type TipoContratacionType = typeof TipoContratacion[keyof typeof TipoContratacion];

export const TIPO_CONTRATACION_LABELS: Record<TipoContratacionType, string> = {
  [TipoContratacion.OBRA_PUBLICA]: 'Obra Pública',
  [TipoContratacion.CONSULTORIA]: 'Consultoría',
  [TipoContratacion.PRESTACION_SERVICIOS]: 'Prestación de Servicios',
  [TipoContratacion.SUMINISTRO]: 'Suministro',
  [TipoContratacion.CONCESION]: 'Concesión',
  [TipoContratacion.INTERADMINISTRATIVO]: 'Contrato Interadministrativo',
  [TipoContratacion.CONVENIO_ASOCIACION]: 'Convenio de Asociación',
  [TipoContratacion.ARRENDAMIENTO]: 'Arrendamiento',
  [TipoContratacion.COMODATO]: 'Comodato',
  [TipoContratacion.ENCARGO_FIDUCIARIO]: 'Encargo Fiduciario',
};

/**
 * Modalidades de selección según Ley 1150/2007
 */
export const ModalidadSeleccion = {
  LICITACION_PUBLICA: 'LICITACION_PUBLICA',
  SELECCION_ABREVIADA: 'SELECCION_ABREVIADA',
  CONCURSO_MERITOS: 'CONCURSO_MERITOS',
  MINIMA_CUANTIA: 'MINIMA_CUANTIA',
  CONTRATACION_DIRECTA: 'CONTRATACION_DIRECTA',
} as const;

export type ModalidadSeleccionType = typeof ModalidadSeleccion[keyof typeof ModalidadSeleccion];

export const MODALIDAD_SELECCION_LABELS: Record<ModalidadSeleccionType, string> = {
  [ModalidadSeleccion.LICITACION_PUBLICA]: 'Licitación Pública',
  [ModalidadSeleccion.SELECCION_ABREVIADA]: 'Selección Abreviada',
  [ModalidadSeleccion.CONCURSO_MERITOS]: 'Concurso de Méritos',
  [ModalidadSeleccion.MINIMA_CUANTIA]: 'Mínima Cuantía',
  [ModalidadSeleccion.CONTRATACION_DIRECTA]: 'Contratación Directa',
};

/**
 * Estados del contrato
 * Sincronizado con backend: apps/contratacion/domain/enums/estado_contrato.py
 */
export const EstadoContrato = {
  BORRADOR: 'BORRADOR',
  PERFECCIONADO: 'PERFECCIONADO',
  EN_EJECUCION: 'EN_EJECUCION',
  SUSPENDIDO: 'SUSPENDIDO',
  TERMINADO: 'TERMINADO',
  LIQUIDADO: 'LIQUIDADO',
  ANULADO: 'ANULADO',
} as const;

export type EstadoContratoType = typeof EstadoContrato[keyof typeof EstadoContrato];

export const ESTADO_CONTRATO_LABELS: Record<EstadoContratoType, string> = {
  [EstadoContrato.BORRADOR]: 'Borrador',
  [EstadoContrato.PERFECCIONADO]: 'Perfeccionado',
  [EstadoContrato.EN_EJECUCION]: 'En Ejecución',
  [EstadoContrato.SUSPENDIDO]: 'Suspendido',
  [EstadoContrato.TERMINADO]: 'Terminado',
  [EstadoContrato.LIQUIDADO]: 'Liquidado',
  [EstadoContrato.ANULADO]: 'Anulado',
};

export const ESTADO_CONTRATO_COLORS: Record<EstadoContratoType, string> = {
  [EstadoContrato.BORRADOR]: 'gray',
  [EstadoContrato.PERFECCIONADO]: 'indigo',
  [EstadoContrato.EN_EJECUCION]: 'green',
  [EstadoContrato.SUSPENDIDO]: 'orange',
  [EstadoContrato.TERMINADO]: 'purple',
  [EstadoContrato.LIQUIDADO]: 'cyan',
  [EstadoContrato.ANULADO]: 'red',
};

/**
 * Estados del estudio previo
 */
export const EstadoEstudio = {
  BORRADOR: 'BORRADOR',
  EN_REVISION: 'EN_REVISION',
  APROBADO: 'APROBADO',
  RECHAZADO: 'RECHAZADO',
} as const;

export type EstadoEstudioType = typeof EstadoEstudio[keyof typeof EstadoEstudio];

export const ESTADO_ESTUDIO_LABELS: Record<EstadoEstudioType, string> = {
  [EstadoEstudio.BORRADOR]: 'Borrador',
  [EstadoEstudio.EN_REVISION]: 'En Revisión',
  [EstadoEstudio.APROBADO]: 'Aprobado',
  [EstadoEstudio.RECHAZADO]: 'Rechazado',
};

/**
 * Estados del proceso de contratación
 */
export const EstadoProceso = {
  EN_ESTRUCTURACION: 'EN_ESTRUCTURACION',
  EN_EVALUACION: 'EN_EVALUACION',
  ADJUDICADO: 'ADJUDICADO',
  CONTRATADO: 'CONTRATADO',
  DESIERTO: 'DESIERTO',
  CANCELADO: 'CANCELADO',
} as const;

export type EstadoProcesoType = typeof EstadoProceso[keyof typeof EstadoProceso];

export const ESTADO_PROCESO_LABELS: Record<EstadoProcesoType, string> = {
  [EstadoProceso.EN_ESTRUCTURACION]: 'En Estructuración',
  [EstadoProceso.EN_EVALUACION]: 'En Evaluación',
  [EstadoProceso.ADJUDICADO]: 'Adjudicado',
  [EstadoProceso.CONTRATADO]: 'Contratado',
  [EstadoProceso.DESIERTO]: 'Desierto',
  [EstadoProceso.CANCELADO]: 'Cancelado',
};

// ============================================================================
// INTERFACES PRINCIPALES
// ============================================================================

/**
 * Contrato
 */
export interface Contrato {
  id: number;
  numero_contrato: string;
  empresa: number;
  proceso_contratacion: number | null;
  registro_presupuestal: number | null;

  // Información básica
  tipo_contratacion: TipoContratacionType;
  modalidad_seleccion: ModalidadSeleccionType;
  objeto_contractual: string;
  alcance_objeto?: string;

  // Partes
  contratista: number;
  contratista_data?: {
    id: number;
    tipo_persona: string;
    identificacion: string;
    nombre_completo: string;
    email: string;
    telefono: string;
  };
  supervisor: number | null;
  supervisor_data?: {
    id: number;
    nombre_completo: string;
    cargo: string;
    email: string;
  };

  // Valores
  valor_total: string;
  valor_adiciones: string;
  valor_final: string;

  // Plazos
  plazo_dias: number;
  plazo_meses: number;
  fecha_suscripcion: string;
  fecha_inicio: string;
  fecha_terminacion: string;

  // Ejecución
  lugar_ejecucion: string;
  forma_pago?: string;

  // Estado
  estado: EstadoContratoType;
  observaciones?: string;

  // Relaciones
  garantias_count?: number;
  modificaciones_count?: number;
  documentos_count?: number;

  // Auditoría
  creado_por: number;
  fecha_creacion: string;
  modificado_por: number | null;
  fecha_modificacion: string | null;
}

/**
 * Proceso de Contratación
 */
export interface ProcesoContratacion {
  id: number;
  numero_proceso: string;
  empresa: number;

  nombre_proceso: string;
  tipo_contratacion: TipoContratacionType;
  modalidad_seleccion: ModalidadSeleccionType;
  objeto_proceso: string;

  valor_estimado: string;
  plazo_estimado?: number;

  estado: EstadoProcesoType;
  fecha_inicio_proceso: string;
  fecha_fin_proceso: string | null;

  creado_por: number;
  fecha_creacion: string;
}

/**
 * Estudio Previo
 */
export interface EstudioPrevio {
  id: number;
  numero_estudio: string;
  empresa: number;
  proceso_contratacion: number;
  registro_presupuestal: number | null;

  tipo_contratacion: TipoContratacionType;
  modalidad_seleccion: ModalidadSeleccionType;
  objeto_estudio: string;

  // Justificación
  descripcion_necesidad: string;
  justificacion_tecnica?: string;
  justificacion_legal?: string;
  justificacion_economica?: string;

  // Valores
  valor_estimado: string;
  plazo_dias: number;
  plazo_meses: number;

  // JSON fields
  especificaciones_tecnicas?: Record<string, unknown>;
  criterios_evaluacion?: Record<string, unknown>;
  analisis_riesgos?: Record<string, unknown>;

  // Estado
  estado: EstadoEstudioType;
  fecha_elaboracion: string;
  fecha_aprobacion: string | null;

  elaborado_por: number;
  aprobado_por: number | null;
}

/**
 * Garantía
 */
export interface Garantia {
  id: number;
  contrato: number;

  tipo_garantia: string;
  numero_poliza: string;
  aseguradora: string;

  valor_asegurado: string;
  porcentaje: number;

  fecha_expedicion: string;
  fecha_vencimiento: string;

  estado: string;
  archivo_poliza?: string;

  observaciones?: string;
}

/**
 * Modificación de Contrato
 */
export interface ModificacionContrato {
  id: number;
  contrato: number;

  tipo_modificacion: string; // ADICION, PRORROGA, SUSPENSION, etc.
  numero_modificacion: string;

  fecha_modificacion: string;
  justificacion: string;

  // Para adiciones
  valor_adicion?: string;

  // Para prórrogas
  dias_prorroga?: number;
  nueva_fecha_terminacion?: string;

  // Para suspensiones
  fecha_inicio_suspension?: string;
  fecha_fin_suspension?: string;
  dias_suspension?: number;

  estado: string;
  documento_soporte?: string;
}

// ============================================================================
// DTOs PARA CREACIÓN/ACTUALIZACIÓN
// ============================================================================

/**
 * DTO para crear contrato desde RP
 */
export interface CrearDesdeRPData {
  rp_id: number;
  supervisor_id?: number;
  datos_adicionales?: {
    plazo_dias?: number;
    plazo_meses?: number;
    lugar_ejecucion?: string;
    descripcion_necesidad?: string;
    justificacion_tecnica?: string;
    justificacion_legal?: string;
    justificacion_economica?: string;
    fecha_inicio?: string;
  };
  generar_documentos?: boolean;
}

/**
 * Respuesta de crear desde RP
 */
export interface CrearDesdeRPResponse {
  success: boolean;
  message: string;
  data: {
    contrato: Contrato;
    proceso: {
      id: number;
      numero_proceso: string;
    };
    estudio: {
      id: number;
      numero_estudio: string;
    };
    documentos_generados: Array<{
      id: number;
      tipo: string;
      numero: string;
    }>;
  };
}

/**
 * DTO para crear contrato manual
 */
export interface CrearContratoData {
  // Identificación
  numero_contrato?: string;

  // Información básica
  tipo_contratacion: TipoContratacionType;
  modalidad_seleccion: ModalidadSeleccionType;
  objeto_contractual: string;
  alcance_objeto?: string;

  // Partes
  contratista: number;
  supervisor?: number;

  // Valores
  valor_total: string | number;

  // Plazos
  plazo_dias: number;
  plazo_meses: number;
  fecha_suscripcion: string;
  fecha_inicio: string;
  fecha_terminacion: string;

  // Ejecución
  lugar_ejecucion: string;
  forma_pago?: string;

  // Opcional
  proceso_contratacion?: number;
  registro_presupuestal?: number;
  observaciones?: string;
}

/**
 * DTO para actualizar contrato
 */
export interface ActualizarContratoData extends Partial<CrearContratoData> {
  estado?: EstadoContratoType;
}

/**
 * Filtros para búsqueda de contratos
 */
export interface ContratosFilters {
  estado?: EstadoContratoType | EstadoContratoType[];
  tipo_contratacion?: TipoContratacionType;
  modalidad_seleccion?: ModalidadSeleccionType;
  contratista?: number;
  supervisor?: number;
  fecha_desde?: string;
  fecha_hasta?: string;
  search?: string;
  ordering?: string;
  page?: number;
  page_size?: number;
}

/**
 * Respuesta paginada de contratos
 */
export interface ContratosPaginatedResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: Contrato[];
}

// ============================================================================
// UTILIDADES
// ============================================================================

/**
 * Opciones para selectores
 */
export const TIPO_CONTRATACION_OPTIONS = Object.entries(TIPO_CONTRATACION_LABELS).map(
  ([value, label]) => ({ value, label })
);

export const MODALIDAD_SELECCION_OPTIONS = Object.entries(MODALIDAD_SELECCION_LABELS).map(
  ([value, label]) => ({ value, label })
);

export const ESTADO_CONTRATO_OPTIONS = Object.entries(ESTADO_CONTRATO_LABELS).map(
  ([value, label]) => ({ value, label })
);

export const ESTADO_ESTUDIO_OPTIONS = Object.entries(ESTADO_ESTUDIO_LABELS).map(
  ([value, label]) => ({ value, label })
);

export const ESTADO_PROCESO_OPTIONS = Object.entries(ESTADO_PROCESO_LABELS).map(
  ([value, label]) => ({ value, label })
);
