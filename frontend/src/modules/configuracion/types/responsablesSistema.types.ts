/**
 * Tipos del cliente frontend para ResponsableSistema (Etapa E4 frontend).
 *
 * Espejo del modelo backend `apps.configuracion.models.ResponsableSistema`,
 * expuesto en `/api/configuracion/responsables-sistema/`.
 */

// ---- Choices (espejo de TextChoices del backend) ----

export type TipoResponsable =
  | 'REPRESENTANTE_LEGAL'
  | 'ORDENADOR_GASTO'
  | 'ORDENADOR_DELEGADO'
  | 'JEFE_PRESUPUESTO'
  | 'CONTADOR'
  | 'TESORERO'
  | 'REVISOR_FISCAL'
  | 'JEFE_NOMINA'
  | 'GERENTE'
  | 'SUBGERENTE'
  | 'JEFE_CONTRATACION'
  | 'SUPERVISOR_CONTRATOS'
  | 'INTERVENTOR'
  | 'PROFESIONAL_UNIVERSITARIO'
  | 'TECNICO'
  | 'AUXILIAR'
  | 'OTRO'

export type TipoVinculo =
  | 'PLANTA'
  | 'PROVISIONAL'
  | 'TRABAJADOR_OFICIAL'
  | 'OPS'
  | 'COMISION'
  | 'OTRO'

export type TipoDocumentoFirmable =
  | 'CDP'
  | 'RP'
  | 'OBLIGACION'
  | 'PAGO'
  | 'COMPROBANTE_EGRESO'
  | 'NOMINA'
  | 'LIQUIDACION_LABORAL'
  | 'CONTRATO'
  | 'ACTA'
  | 'INFORME'

export type RolEnDocumento =
  | 'ELABORO'
  | 'REVISO'
  | 'APROBO'
  | 'AUTORIZO'
  | 'CERTIFICO'
  | 'FIRMA'
  | 'VISTO_BUENO'

// ---- Entidades ----

export interface ResponsableRolDocumento {
  tipo_documento: TipoDocumentoFirmable
  rol: RolEnDocumento
  orden: number
}

export interface ResponsableSistemaListItem {
  id: number
  tipo_responsable: TipoResponsable
  tipo_responsable_display: string
  tipo_vinculo: TipoVinculo
  tipo_vinculo_display: string
  beneficiario: number | null
  nombre_manual: string
  cargo_manual: string
  nombre_completo: string
  cargo: string
  es_activo: boolean
  orden_visualizacion: number
  contrato_ops_vigente: boolean
}

export interface ResponsableSistemaDetail extends ResponsableSistemaListItem {
  empresa: number
  numero_tarjeta_profesional: string  // Puede llegar como '***' si el usuario no tiene permiso PII
  numero_contrato_ops: string
  fecha_inicio_ops: string | null
  fecha_fin_ops: string | null
  observaciones: string
  roles_documento: ResponsableRolDocumento[]
  created_at: string
  updated_at: string
}

export interface ResponsableSistemaPayload {
  tipo_responsable: TipoResponsable
  tipo_vinculo: TipoVinculo
  beneficiario?: number | null
  nombre_manual?: string
  cargo_manual?: string
  numero_tarjeta_profesional?: string
  numero_contrato_ops?: string
  fecha_inicio_ops?: string | null
  fecha_fin_ops?: string | null
  es_activo?: boolean
  orden_visualizacion?: number
  observaciones?: string
  roles_documento?: ResponsableRolDocumento[]
}

// ---- Acciones extra ----

export interface FirmantePreview {
  nombre: string
  cargo: string
}

export interface FirmantesPreviewResponse {
  tipo_documento: TipoDocumentoFirmable | null
  firmantes: FirmantePreview[]
}

export interface OpcionChoice<T extends string = string> {
  value: T
  label: string
}

export interface OpcionesResponsablesResponse {
  tipos_responsable: OpcionChoice<TipoResponsable>[]
  tipos_vinculo: OpcionChoice<TipoVinculo>[]
  tipos_documento: OpcionChoice<TipoDocumentoFirmable>[]
  roles_documento: OpcionChoice<RolEnDocumento>[]
}
