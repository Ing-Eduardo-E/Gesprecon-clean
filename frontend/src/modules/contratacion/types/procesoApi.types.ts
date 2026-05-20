/**
 * Tipos que reflejan las respuestas de la API del módulo de contratación
 * (distintos de los tipos de dominio en proceso.types.ts que son para el flujo de documentos)
 */

/** CDP disponible para iniciar un proceso contractual */
export interface CDPDisponible {
    id: number;
    numero_cdp: string;
    disponible: string;        // Decimal como string (backend envía strings para decimales)
    objeto_gasto: string;
    tipo_operacion: string;
    vigencia?: number;
}

/** RP disponible para perfeccionar un contrato */
export interface RPDisponible {
    id: number;
    numero_rp: string;
    disponible: string;
    objeto_gasto: string;
    vigencia?: number;
}

/** Resumen de proceso para la tabla del dashboard */
export interface ProcesoResumen {
    id: number;
    numero_proceso: string | null;
    objeto_contrato: string;
    estado: string;
    etapa_actual: string;
    tipo_contratacion: string;
    modalidad_seleccion: string;
    fecha_creacion: string;
}

/** Respuesta paginada de la API de procesos */
export interface ProcesosPaginatedResponse {
    count: number;
    next: string | null;
    previous: string | null;
    results: ProcesoResumen[];
}

/** Datos para crear un proceso de contratación desde un CDP */
export interface CrearProcesoDesdeCDPData {
    cdp_id: number;
    datos_proceso: {
        tipo_contratacion?: string;
        modalidad_seleccion?: string;
        objeto_contrato: string;
    };
    datos_estudio?: Record<string, any>;
    generar_documentos: boolean;
}

/** Plantilla de proceso reutilizable */
export interface PlantillaProcesoResumen {
    id: number;
    nombre: string;
    tipo_contratacion: string;
    tipo_contratacion_display: string;
    modalidad_seleccion: string;
    objeto_template: string;
    plazo_dias: number;
    forma_pago: string;
    activa: boolean;
    plazo_meses_aproximado: number;
    obligaciones_contratista: string[];
    obligaciones_contratante: string[];
    fecha_creacion?: string;
}

/** Datos para crear/actualizar una plantilla de proceso */
export interface PlantillaProcesoData {
    nombre: string;
    tipo_contratacion: string;
    modalidad_seleccion: string;
    objeto_template: string;
    plazo_dias?: number;
    forma_pago?: string;
    activa?: boolean;
    obligaciones_contratista?: string[];
    obligaciones_contratante?: string[];
}

/** Detalle completo de un proceso de contratación */
export interface ProcesoDetalle {
    id: number;
    numero_proceso: string | null;
    objeto_contrato: string;
    descripcion: string | null;
    // CDP
    cdp: number | null;
    cdp_numero: string | null;
    cdp_objeto: string | null;
    cdp_valor: string | null;
    // Clasificación
    tipo_contratacion: string;
    tipo_contratacion_display: string;
    modalidad_seleccion: string;
    modalidad_seleccion_display: string;
    estado: string;
    estado_display: string;
    // Fechas
    fecha_creacion: string;
    fecha_publicacion: string | null;
    fecha_adjudicacion: string | null;
    fecha_actualizacion: string;
    // Valores
    valor_presupuesto: string | null;
    // SEC
    publicado_sec: boolean;
    numero_publicacion_sec: string | null;
    // Meta
    empresa: number;
    creado_por: number | null;
    creado_por_nombre: string | null;
    actualizado_por: number | null;
    actualizado_por_nombre: string | null;
    // Documentos (cargados por separado)
    documentos?: DocumentoContratacion[];
}

/** Documento asociado a un proceso */
export interface DocumentoContratacion {
    id: number;
    tipo_documento: string;
    tipo_documento_display: string;
    nombre_archivo: string | null;
    archivo_url: string | null;
    generado_automaticamente: boolean;
    fecha_creacion: string;
}

/** Respuesta de la validación del CDP */
export interface ValidacionCDPResponse {
    valido: boolean;
    cdp?: {
        id: number;
        numero_cdp: string;
        objeto_gasto: string;
        valor_total: string;
        disponible: string;
        estado: string;
        tipo_operacion: string;
        vigencia_fiscal: number;
    };
    errores?: string[];
    proceso_existente?: {
        id: number;
        numero_proceso: string;
        estado: string;
    };
}
