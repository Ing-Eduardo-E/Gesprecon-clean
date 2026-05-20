export interface ResponsableLista {
  id: number
  tipo_responsable: string
  tipo_responsable_display?: string
  nombre_manual?: string | null
  cargo_manual?: string | null
  beneficiario?: { id: number; nombre_completo: string } | null
  nombre_completo?: string
  cargo?: string

  // Presupuestal
  rol_en_cdp?: string | null
  rol_en_cdp_display?: string | null
  rol_en_rp?: string | null
  rol_en_rp_display?: string | null
  rol_en_obligacion?: string | null
  rol_en_obligacion_display?: string | null
  rol_en_pago?: string | null
  rol_en_pago_display?: string | null

  // Contabilidad
  rol_en_comprobante_egreso?: string | null
  rol_en_comprobante_egreso_display?: string | null
  rol_en_comprobante_pila?: string | null
  rol_en_comprobante_pila_display?: string | null

  // Nómina
  rol_en_nomina?: string | null
  rol_en_nomina_display?: string | null
  rol_en_liquidacion_laboral?: string | null
  rol_en_liquidacion_laboral_display?: string | null
  rol_en_prima_cesantias?: string | null
  rol_en_prima_cesantias_display?: string | null

  // Contratación
  rol_en_estudio_previo?: string | null
  rol_en_estudio_previo_display?: string | null
  rol_en_contrato?: string | null
  rol_en_contrato_display?: string | null
  rol_en_acta_inicio?: string | null
  rol_en_acta_inicio_display?: string | null
  rol_en_informe_supervision?: string | null
  rol_en_informe_supervision_display?: string | null
  rol_en_acta_liquidacion_contrato?: string | null
  rol_en_acta_liquidacion_contrato_display?: string | null

  // Comercial
  rol_en_factura_comercial?: string | null
  rol_en_factura_comercial_display?: string | null
  rol_en_acuerdo_pago?: string | null
  rol_en_acuerdo_pago_display?: string | null

  es_activo: boolean
  orden_visualizacion?: number
  observaciones?: string | null
}

export interface ResponsableCreateUpdate {
  tipo_responsable: string
  nombre_manual?: string
  cargo_manual?: string
  beneficiario?: number | null

  // Presupuestal — un solo valor por documento (radio button)
  roles_cdp?: string | null
  roles_rp?: string | null
  roles_obligacion?: string | null
  roles_pago?: string | null

  // Contabilidad
  roles_comprobante_egreso?: string | null
  roles_comprobante_pila?: string | null

  // Nómina
  roles_nomina?: string | null
  roles_liquidacion_laboral?: string | null
  roles_prima_cesantias?: string | null

  // Contratación
  roles_estudio_previo?: string | null
  roles_contrato?: string | null
  roles_acta_inicio?: string | null
  roles_informe_supervision?: string | null
  roles_acta_liquidacion_contrato?: string | null

  // Comercial
  roles_factura_comercial?: string | null
  roles_acuerdo_pago?: string | null

  es_activo?: boolean
  orden_visualizacion?: number
  observaciones?: string
}

export interface TipoResponsableOption {
  value: string
  label: string
}

export interface RolFirmaOption {
  value: string
  label: string
}

/** Estructura de un grupo de documentos para el formulario */
export interface GrupoDocumentos {
  modulo: string
  label: string
  color: string
  documentos: {
    key: keyof ResponsableCreateUpdate
    label: string
    descripcion: string
  }[]
}

