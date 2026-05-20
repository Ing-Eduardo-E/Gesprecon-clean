export type ModalidadContratacion = 
  | 'LICITACION_PUBLICA'
  | 'SELECCION_ABREVIADA_MENOR_CUANTIA'
  | 'SELECCION_ABREVIADA_SUBASTA'
  | 'CONCURSO_MERITOS'
  | 'CONTRATACION_DIRECTA'
  | 'MINIMA_CUANTIA';

export type TipoContrato =
  | 'OBRA'
  | 'CONSULTORIA'
  | 'PRESTACION_SERVICIOS'
  | 'SUMINISTRO'
  | 'COMPRAVENTA'
  | 'ARRENDAMIENTO'
  | 'INTERVENTORIA'
  | 'INTERADMINISTRATIVO';

export type EtapaProceso = 
  | 'PLANEACION'
  | 'PRECONTRACTUAL'
  | 'CONTRACTUAL'
  | 'POSTCONTRACTUAL';

export type EstadoProceso =
  | 'BORRADOR'
  | 'EN_ESTUDIOS_PREVIOS'
  | 'EN_PROCESO_SELECCION'
  | 'ADJUDICADO'
  | 'EN_EJECUCION'
  | 'SUSPENDIDO'
  | 'TERMINADO'
  | 'LIQUIDADO'
  | 'CANCELADO';

export type TipoDocumento = 
  | 'SOLICITUD_CONTRATACION'
  | 'ESTUDIOS_PREVIOS'
  | 'CERTIFICADO_INEXISTENCIA'
  | 'ANALISIS_SECTOR'
  | 'MATRIZ_RIESGOS'
  | 'CDP'
  | 'IDONEIDAD_CONTRATISTA'
  | 'MINUTA_CONTRATO'
  | 'REGISTRO_PRESUPUESTAL'
  | 'APROBACION_POLIZAS'
  | 'DESIGNACION_SUPERVISOR'
  | 'AFILIACION_ARL'
  | 'ACTA_INICIO'
  | 'INFORME_SUPERVISION_MENSUAL'
  | 'CERTIFICACION_CUMPLIMIENTO'
  | 'INFORME_FINAL_CONTRATISTA'
  | 'INFORME_FINAL_SUPERVISION'
  | 'ACTA_LIQUIDACION'
  | 'INVITACION_PUBLICA'
  | 'CUADRO_COMPARATIVO'
  | 'ACEPTACION_OFERTA';

export interface ProcesoContratacion {
  id: number;
  numero: string;                    // Ej: "MC-001-2025"
  vigencia: number;
  modalidad: ModalidadContratacion;
  tipoContrato: TipoContrato;
  etapaActual: EtapaProceso;
  estadoActual: EstadoProceso;
  
  // Información general
  objeto: string;
  justificacion: string;
  valorEstimado: number;
  valorContratado?: number;
  plazoEjecucion: number;           // En días
  unidadPlazo: 'DIAS' | 'MESES';
  
  // Fechas
  fechaCreacion: string;
  fechaApertura?: string;
  fechaCierre?: string;
  fechaAdjudicacion?: string;
  fechaInicio?: string;
  fechaTerminacion?: string;
  fechaLiquidacion?: string;
  
  // Relaciones
  cdpId?: number;
  rpId?: number;
  contratoId?: number;
  supervisorId?: number;
  
  // Relacionados
  empresa: Empresa;
  
  // Documentos generados
  documentos: DocumentoProceso[];
  
  // Auditoría
  creadoPor: number;
  fechaModificacion: string;
}

export interface Empresa {
  nit: string;
  nombre: string;
  representanteLegal: string;
  cargoRepresentante: string;
}

export interface DocumentoProceso {
  id: number;
  procesoId: number;
  tipoDocumento: TipoDocumento;
  nombre: string;
  version: number;
  estado: 'BORRADOR' | 'GENERADO' | 'APROBADO' | 'ANULADO';
  rutaArchivo?: string;
  fechaGeneracion: string;
  generadoPor: number;
  normativaAplicable: ReferenciaLegal[];
}

export interface ReferenciaLegal {
  norma: string;           // Ej: "Ley 80 de 1993"
  articulo: string;        // Ej: "Artículo 25"
  descripcion: string;     // Ej: "Del principio de economía"
  vigente: boolean;
}
