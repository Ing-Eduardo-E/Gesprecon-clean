/**
 * Tipos del Comprobante de Egreso Universal
 *
 * Estructura genérica que soporta:
 * - Egresos de nómina (sueldos individuales)
 * - Aportes de seguridad social (ASOPAGOS, ARL, etc.)
 * - Pagos a contratistas (CPS, obra, consultoría)
 * - Gastos generales (bancarios, servicios públicos)
 * - Retenciones y estampillas (DIAN, UDENAR, Alcaldía)
 * - Cualquier otro compromiso presupuestal o no presupuestal
 */

/** Información de la entidad que emite el comprobante */
export type DatosEntidad = {
  razon_social: string
  nit: string
  direccion: string
  telefono: string
  codigo_postal?: string
  logotipo_url?: string | null
}

/** Datos del tercero/beneficiario del pago */
export type DatosTercero = {
  nombre: string
  identificacion: string
  direccion?: string
  telefono?: string
}

/** Línea de detalle presupuestal (rubro afectado) */
export type ItemEgresoPresupuestal = {
  codigo: string
  nombre: string
  doc_afectado?: string  // "Obligación Pptal", "Resolución", etc.
  numero_doc?: string     // Número del documento afectado
  credito: number
  contracredito: number
}

/** Descuento o retención aplicada al pago */
export type DescuentoRetencion = {
  concepto: string
  base?: number
  porcentaje?: number
  valor: number
}

/** Persona firmante del comprobante */
export type Firmante = {
  nombre: string
  cargo: string
}

/** Referencia a un documento presupuestal en la cadena CDP→RP→OP→PP */
export type DocPresupuestalRef = {
  numero: string
  fecha?: string
}

/** Cadena de trazabilidad presupuestal CDP→RP→OP→PP */
export type CadenaPresupuestal = {
  cdp?: DocPresupuestalRef
  rp?: DocPresupuestalRef
  op?: DocPresupuestalRef
  pp?: DocPresupuestalRef
}

/** Fila de afectación presupuestal (formato SICAP: CDP + RP + Rubro + Valor) */
export type AfectacionPresupuestalItem = {
  cdp_numero: string
  rp_numero: string
  rubro_codigo: string
  rubro_nombre: string
  valor: number
}

/** Línea de movimiento contable (débito/crédito) */
export type MovimientoContableItem = {
  cuenta: string
  nombre_cuenta: string
  debito: number
  credito: number
}

/** Modalidad de pago del egreso */
export type MedioPago = 'TRANSFERENCIA' | 'CHEQUE' | 'CONSIGNACION' | 'EFECTIVO' | 'NOTA_CREDITO'

/** Información del medio de pago (datos bancarios, cheque, etc.) */
export type InfoPago = {
  /** Modalidad de pago */
  medio_pago: MedioPago
  /** Etiqueta legible del medio de pago */
  medio_pago_display: string
  /** Nombre del banco */
  banco?: string
  /** Tipo de cuenta: Ahorros o Corriente */
  tipo_cuenta?: 'AHORROS' | 'CORRIENTE'
  /** Número de la cuenta bancaria */
  numero_cuenta?: string
  /** Titular de la cuenta */
  titular_cuenta?: string
  /** Número de cheque (solo para pago con cheque) */
  numero_cheque?: string
  /** Número de referencia / comprobante de tesorería */
  numero_referencia?: string
}

/** Tipo de sección de descuentos */
export type TipoDescuentos = 'RETENCIONES' | 'APORTES_EMPLEADOS' | 'DESCUENTOS' | 'NINGUNO'

/** Tipo de comprobante de nómina */
export type TipoComprobanteNomina = 'empleado' | 'planilla'

/** Info de quién generó el comprobante (grabada para siempre) */
export type GeneradoPor = {
  nombre: string
  email: string
  fecha_generacion: string
}

/** Datos completos para renderizar el comprobante */
export type ComprobanteEgresoData = {
  /** Información de la entidad emisora */
  entidad: DatosEntidad

  /** Número del comprobante de egreso */
  numero_comprobante: string

  /** Fecha del comprobante */
  fecha: string | Date

  /** Datos del tercero / beneficiario */
  tercero: DatosTercero

  /** Número del egreso presupuestal vinculado (puede ser igual al comprobante) */
  numero_egreso_presupuestal?: string

  /** Tipo de comprobante (solo nómina): 'empleado' | 'planilla' */
  tipo_comprobante?: TipoComprobanteNomina

  /** ID del empleado (solo para tipo 'empleado') */
  empleado_id?: number

  /** Código del empleado (solo para tipo 'empleado') */
  empleado_codigo?: string

  /** Cargo del empleado (solo para tipo 'empleado') */
  empleado_cargo?: string

  /** Ítems del egreso presupuestal (rubros afectados) */
  items: ItemEgresoPresupuestal[]

  /** Total crédito de los ítems */
  total_credito: number

  /** Total contracrédito de los ítems */
  total_contracredito: number

  /** Tipo de sección de descuentos/retenciones */
  tipo_descuentos: TipoDescuentos

  /** Descuentos, retenciones o aportes del empleado */
  descuentos: DescuentoRetencion[]

  /** Valor neto a pagar al beneficiario */
  neto_pagar: number

  /** Firmantes del comprobante (mínimo 1, máximo 3) */
  firmantes: Firmante[]

  /** Información del medio de pago (omit = sin datos de pago) */
  info_pago?: InfoPago

  /** Quién generó el comprobante (solo en comprobantes inmutables) */
  generado_por?: GeneradoPor

  /** Concepto textual del pago (ej: "PAGO NÓMINA MES DE ENERO 2025 - MENSUAL") */
  concepto?: string

  /** Cadena de documentos presupuestales (trazabilidad CDP→RP→OP→PP) */
  cadena_presupuestal?: CadenaPresupuestal

  /** Afectación presupuestal detallada (tabla al estilo SICAP: CDP+RP por rubro) */
  afectacion_presupuestal?: AfectacionPresupuestalItem[]

  /** Movimiento contable (débitos y créditos por cuenta, solo si hay datos contables) */
  movimientos_contables?: MovimientoContableItem[]
}

/** Props del componente de vista previa + impresión */
export type ComprobanteEgresoProps = {
  /** Datos del comprobante */
  data: ComprobanteEgresoData
  /** Es un comprobante inmutable (ya confirmado pago) vs vista previa */
  inmutable?: boolean
  /** Callback al cerrar la vista previa */
  onCerrar: () => void
}