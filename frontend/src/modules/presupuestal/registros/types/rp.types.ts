/**
 * Tipos TypeScript para el módulo RP (Registro Presupuestal)
 * Basado en Decreto 111 de 1996 - Artículos 76-80
 * Conforme a normatividad presupuestal colombiana
 * 
 * ⚠️ GESTIÓN DE DIFERENCIAS CDP vs CONTRATO:
 * En los procesos de contratación (licitación, concurso, etc.),
 * el valor final del contrato puede ser menor al CDP inicial.
 * 
 * Ejemplo:
 * - CDP: $4,500,000 (reserva inicial)
 * - Contrato adjudicado: $4,200,000 (propuesta ganadora)  
 * - Diferencia a liberar: $300,000 (vuelve al presupuesto disponible)
 */

import type { Beneficiario } from '@/modules/beneficiarios/types/beneficiarios.types'

export const EstadoRP = {
  BORRADOR: 'BORRADOR',
  EXPEDIDO: 'EXPEDIDO',
  ANULADO: 'ANULADO',
  EJECUTADO: 'EJECUTADO',
  PARCIALMENTE_EJECUTADO: 'PARCIALMENTE_EJECUTADO'
} as const

export type EstadoRP = typeof EstadoRP[keyof typeof EstadoRP]

// Tipos de contrato según normativa colombiana (Ley 80 de 1993)
// Incluye tipos no contractuales para gastos recurrentes
export const TipoContrato = {
  // Tipos Contractuales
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
  FIDUCIA_PUBLICA: 'FIDUCIA_PUBLICA',
  EMPRESTITO: 'EMPRESTITO',

  // Tipos No Contractuales (Gastos Recurrentes)
  NOMINA: 'NOMINA',
  SEGURIDAD_SOCIAL: 'SEGURIDAD_SOCIAL',
  SERVICIOS_PUBLICOS: 'SERVICIOS_PUBLICOS',
  VIATICOS: 'VIATICOS',
  GASTOS_GENERALES: 'GASTOS_GENERALES',
  TRANSFERENCIAS: 'TRANSFERENCIAS',
  SENTENCIAS: 'SENTENCIAS',
  OTROS_NO_CONTRACTUALES: 'OTROS_NO_CONTRACTUALES'
} as const

export type TipoContrato = typeof TipoContrato[keyof typeof TipoContrato]

// Modalidades de selección según Ley 1150 de 2007
export const ModalidadSeleccion = {
  LICITACION_PUBLICA: 'LICITACION_PUBLICA',
  SELECCION_ABREVIADA: 'SELECCION_ABREVIADA',
  CONCURSO_MERITOS: 'CONCURSO_MERITOS',
  CONTRATACION_DIRECTA: 'CONTRATACION_DIRECTA',
  MINIMA_CUANTIA: 'MINIMA_CUANTIA',
  SUBASTA_INVERSA: 'SUBASTA_INVERSA',
  REGIMEN_ESPECIAL: 'REGIMEN_ESPECIAL',
  OTRA_MODALIDAD: 'OTRA_MODALIDAD'
} as const

export type ModalidadSeleccion = typeof ModalidadSeleccion[keyof typeof ModalidadSeleccion]

// Etiquetas de Modalidad de Selección para UI
export const MODALIDAD_SELECCION_LABELS: Record<ModalidadSeleccion, string> = {
  [ModalidadSeleccion.LICITACION_PUBLICA]: 'Licitación Pública',
  [ModalidadSeleccion.SELECCION_ABREVIADA]: 'Selección Abreviada',
  [ModalidadSeleccion.CONCURSO_MERITOS]: 'Concurso de Méritos',
  [ModalidadSeleccion.CONTRATACION_DIRECTA]: 'Contratación Directa',
  [ModalidadSeleccion.MINIMA_CUANTIA]: 'Mínima Cuantía',
  [ModalidadSeleccion.SUBASTA_INVERSA]: 'Subasta Inversa',
  [ModalidadSeleccion.REGIMEN_ESPECIAL]: 'Régimen Especial',
  [ModalidadSeleccion.OTRA_MODALIDAD]: 'Otra Modalidad'
}

// Etiquetas de Tipos de Contrato para UI
export const TIPO_CONTRATO_LABELS: Record<TipoContrato, string> = {
  // Tipos Contractuales
  [TipoContrato.OBRA_PUBLICA]: 'Obra Pública',
  [TipoContrato.CONSULTORIA]: 'Consultoría',
  [TipoContrato.PRESTACION_SERVICIOS]: 'Prestación de Servicios',
  [TipoContrato.SUMINISTRO]: 'Suministro',
  [TipoContrato.CONCESION]: 'Concesión',
  [TipoContrato.INTERADMINISTRATIVO]: 'Interadministrativo',
  [TipoContrato.CONVENIO_ASOCIACION]: 'Convenio de Asociación',
  [TipoContrato.ARRENDAMIENTO]: 'Arrendamiento',
  [TipoContrato.COMODATO]: 'Comodato',
  [TipoContrato.ENCARGO_FIDUCIARIO]: 'Encargo Fiduciario',
  [TipoContrato.FIDUCIA_PUBLICA]: 'Fiducia Pública',
  [TipoContrato.EMPRESTITO]: 'Empréstito',

  // Tipos No Contractuales
  [TipoContrato.NOMINA]: 'Nómina',
  [TipoContrato.SEGURIDAD_SOCIAL]: 'Seguridad Social',
  [TipoContrato.SERVICIOS_PUBLICOS]: 'Servicios Públicos',
  [TipoContrato.VIATICOS]: 'Viáticos',
  [TipoContrato.GASTOS_GENERALES]: 'Gastos Generales',
  [TipoContrato.TRANSFERENCIAS]: 'Transferencias',
  [TipoContrato.SENTENCIAS]: 'Sentencias Judiciales',
  [TipoContrato.OTROS_NO_CONTRACTUALES]: 'Otros Gastos No Contractuales'
}

// Tipos de Pago según códigos oficiales Contraloría General de la República
export const TipoPagoContraloria = {
  // Tipos de Pago No Contractuales
  TP1: 'TP1', // Nómina
  TP2: 'TP2', // Contribuciones Inherentes a la Nómina
  TP3: 'TP3', // Prestaciones Sociales
  TP4: 'TP4', // Viáticos y Gastos de Transporte
  TP5: 'TP5', // Servicio de la Deuda

  // Tipos Contractuales
  C1: 'C1',   // Contratos de Prestación de Servicios
  C2: 'C2',   // Consultorías
  C3: 'C3',   // Mantenimiento y Reparación
  C4: 'C4',   // Obra Pública
  C5: 'C5',   // Compra Ventas y Suministro
  C6: 'C6',   // Concesión
  C7: 'C7',   // Comodatos
  C8: 'C8',   // Arrendamientos
  C9: 'C9',   // Seguros
  C10: 'C10', // Convenios
  C11: 'C11', // Empréstitos
  C12: 'C12'  // Otros
} as const

export type TipoPagoContraloria = typeof TipoPagoContraloria[keyof typeof TipoPagoContraloria]

// Etiquetas de Tipos de Pago para UI
export const TIPO_PAGO_CONTRALORIA_LABELS: Record<TipoPagoContraloria, string> = {
  // No Contractuales
  [TipoPagoContraloria.TP1]: '(TP1) Nómina',
  [TipoPagoContraloria.TP2]: '(TP2) Contribuciones Inherentes a la Nómina',
  [TipoPagoContraloria.TP3]: '(TP3) Prestaciones Sociales',
  [TipoPagoContraloria.TP4]: '(TP4) Viáticos y Gastos de Transporte',
  [TipoPagoContraloria.TP5]: '(TP5) Servicio de la Deuda',

  // Contractuales
  [TipoPagoContraloria.C1]: '(C1) Contratos de Prestación de Servicios',
  [TipoPagoContraloria.C2]: '(C2) Consultorías',
  [TipoPagoContraloria.C3]: '(C3) Mantenimiento y Reparación',
  [TipoPagoContraloria.C4]: '(C4) Obra Pública',
  [TipoPagoContraloria.C5]: '(C5) Compra Ventas y Suministro',
  [TipoPagoContraloria.C6]: '(C6) Concesión',
  [TipoPagoContraloria.C7]: '(C7) Comodatos',
  [TipoPagoContraloria.C8]: '(C8) Arrendamientos',
  [TipoPagoContraloria.C9]: '(C9) Seguros',
  [TipoPagoContraloria.C10]: '(C10) Convenios',
  [TipoPagoContraloria.C11]: '(C11) Empréstitos',
  [TipoPagoContraloria.C12]: '(C12) Otros'
}

// Fuentes de Financiación según códigos oficiales Contraloría General de la República
export const FuenteFinanciacion = {
  FF1: 'FF1',   // Recursos Propios
  FF2: 'FF2',   // SGP Sector Educación
  FF3: 'FF3',   // SGP Sector Salud
  FF4: 'FF4',   // SGP Agua Potable y Saneamiento Básico
  FF5: 'FF5',   // SGP Recreación y Deporte
  FF6: 'FF6',   // SGP Cultura
  FF7: 'FF7',   // Convenios
  FF8: 'FF8',   // Asignaciones Especiales
  FF9: 'FF9',   // Créditos
  FF10: 'FF10', // Otros
  FF11: 'FF11'  // Regalías
} as const

export type FuenteFinanciacion = typeof FuenteFinanciacion[keyof typeof FuenteFinanciacion]

// Etiquetas de Fuentes de Financiación para UI
export const FUENTE_FINANCIACION_LABELS: Record<FuenteFinanciacion, string> = {
  [FuenteFinanciacion.FF1]: '(FF1) Recursos Propios',
  [FuenteFinanciacion.FF2]: '(FF2) SGP Sector Educación',
  [FuenteFinanciacion.FF3]: '(FF3) SGP Sector Salud',
  [FuenteFinanciacion.FF4]: '(FF4) SGP Agua Potable y Saneamiento Básico',
  [FuenteFinanciacion.FF5]: '(FF5) SGP Recreación y Deporte',
  [FuenteFinanciacion.FF6]: '(FF6) SGP Cultura',
  [FuenteFinanciacion.FF7]: '(FF7) Convenios',
  [FuenteFinanciacion.FF8]: '(FF8) Asignaciones Especiales',
  [FuenteFinanciacion.FF9]: '(FF9) Créditos',
  [FuenteFinanciacion.FF10]: '(FF10) Otros',
  [FuenteFinanciacion.FF11]: '(FF11) Regalías'
}

// Mapeo de tipos contractuales y no contractuales vs tipos de pago Contraloría
export const MAPEO_TIPO_CONTRATO_A_PAGO: Record<TipoContrato, TipoPagoContraloria> = {
  // Tipos Contractuales
  [TipoContrato.PRESTACION_SERVICIOS]: TipoPagoContraloria.C1,
  [TipoContrato.CONSULTORIA]: TipoPagoContraloria.C2,
  [TipoContrato.OBRA_PUBLICA]: TipoPagoContraloria.C4,
  [TipoContrato.SUMINISTRO]: TipoPagoContraloria.C5,
  [TipoContrato.CONCESION]: TipoPagoContraloria.C6,
  [TipoContrato.COMODATO]: TipoPagoContraloria.C7,
  [TipoContrato.ARRENDAMIENTO]: TipoPagoContraloria.C8,
  [TipoContrato.INTERADMINISTRATIVO]: TipoPagoContraloria.C10,
  [TipoContrato.CONVENIO_ASOCIACION]: TipoPagoContraloria.C10,
  [TipoContrato.EMPRESTITO]: TipoPagoContraloria.C11,
  [TipoContrato.ENCARGO_FIDUCIARIO]: TipoPagoContraloria.C12,
  [TipoContrato.FIDUCIA_PUBLICA]: TipoPagoContraloria.C12,

  // Tipos No Contractuales
  [TipoContrato.NOMINA]: TipoPagoContraloria.TP1,
  [TipoContrato.SEGURIDAD_SOCIAL]: TipoPagoContraloria.TP2,
  [TipoContrato.SERVICIOS_PUBLICOS]: TipoPagoContraloria.C12, // Otros
  [TipoContrato.VIATICOS]: TipoPagoContraloria.TP4,
  [TipoContrato.GASTOS_GENERALES]: TipoPagoContraloria.C12, // Otros
  [TipoContrato.TRANSFERENCIAS]: TipoPagoContraloria.C12, // Otros
  [TipoContrato.SENTENCIAS]: TipoPagoContraloria.C12, // Otros
  [TipoContrato.OTROS_NO_CONTRACTUALES]: TipoPagoContraloria.C12 // Otros
}

/**
 * Mapeo de Modalidades de Selección a Tipos de Contrato aplicables
 * Según normativa colombiana (Ley 1150/2007 y Ley 80/1993)
 * y estándares de SIA OBSERVA
 * 
 * Este mapeo define qué tipos de contrato son válidos para cada modalidad
 * de selección, permitiendo una interfaz dinámica que solo muestra las
 * opciones aplicables según el proceso de contratación seleccionado.
 */
export const MODALIDAD_TIPOS_CONTRATO_MAP: Record<ModalidadSeleccion, TipoContrato[]> = {
  // LICITACIÓN PÚBLICA - Para contratos de mayor cuantía
  // Obras, suministros y servicios de características técnicas uniformes
  [ModalidadSeleccion.LICITACION_PUBLICA]: [
    TipoContrato.OBRA_PUBLICA,
    TipoContrato.SUMINISTRO,
    TipoContrato.PRESTACION_SERVICIOS,
    TipoContrato.CONCESION
  ],

  // SELECCIÓN ABREVIADA - Menor cuantía que licitación
  // Bienes de características técnicas uniformes y menor complejidad
  [ModalidadSeleccion.SELECCION_ABREVIADA]: [
    TipoContrato.SUMINISTRO,
    TipoContrato.OBRA_PUBLICA,
    TipoContrato.PRESTACION_SERVICIOS,
    TipoContrato.ARRENDAMIENTO,
    TipoContrato.CONCESION
  ],

  // CONCURSO DE MÉRITOS - Solo para consultoría
  // Proyectos de arquitectura, estudios técnicos, asesorías especializadas
  [ModalidadSeleccion.CONCURSO_MERITOS]: [
    TipoContrato.CONSULTORIA,
    TipoContrato.PRESTACION_SERVICIOS // Servicios de consultoría
  ],

  // CONTRATACIÓN DIRECTA - Múltiples causales específicas
  // Urgencia manifiesta, contratos interadministrativos, prestación de servicios profesionales, etc.
  [ModalidadSeleccion.CONTRATACION_DIRECTA]: [
    TipoContrato.PRESTACION_SERVICIOS,
    TipoContrato.CONSULTORIA,
    TipoContrato.INTERADMINISTRATIVO,
    TipoContrato.CONVENIO_ASOCIACION,
    TipoContrato.ARRENDAMIENTO,
    TipoContrato.SUMINISTRO,
    TipoContrato.OBRA_PUBLICA,
    TipoContrato.COMODATO,
    TipoContrato.ENCARGO_FIDUCIARIO,
    TipoContrato.FIDUCIA_PUBLICA,
    TipoContrato.EMPRESTITO
  ],

  // MÍNIMA CUANTÍA - Cualquier tipo de contrato por montos menores
  // Umbral establecido anualmente (aprox. 10% de menor cuantía)
  [ModalidadSeleccion.MINIMA_CUANTIA]: [
    TipoContrato.PRESTACION_SERVICIOS,
    TipoContrato.SUMINISTRO,
    TipoContrato.OBRA_PUBLICA,
    TipoContrato.CONSULTORIA,
    TipoContrato.ARRENDAMIENTO
  ],

  // SUBASTA INVERSA - Para bienes y servicios de común utilización
  // Productos estandarizados con especificaciones técnicas homogéneas
  [ModalidadSeleccion.SUBASTA_INVERSA]: [
    TipoContrato.SUMINISTRO,
    TipoContrato.PRESTACION_SERVICIOS
  ],

  // RÉGIMEN ESPECIAL - Entidades con regímenes propios
  // Empresas industriales y comerciales del estado, sociedades de economía mixta, etc.
  [ModalidadSeleccion.REGIMEN_ESPECIAL]: [
    TipoContrato.OBRA_PUBLICA,
    TipoContrato.CONSULTORIA,
    TipoContrato.PRESTACION_SERVICIOS,
    TipoContrato.SUMINISTRO,
    TipoContrato.CONCESION,
    TipoContrato.INTERADMINISTRATIVO,
    TipoContrato.CONVENIO_ASOCIACION,
    TipoContrato.ARRENDAMIENTO,
    TipoContrato.COMODATO,
    TipoContrato.ENCARGO_FIDUCIARIO,
    TipoContrato.FIDUCIA_PUBLICA,
    TipoContrato.EMPRESTITO
  ],

  // OTRA MODALIDAD - Para contratos que no se ajustan a las modalidades estándar
  // Permite seleccionar cualquier tipo de contrato
  [ModalidadSeleccion.OTRA_MODALIDAD]: [
    TipoContrato.PRESTACION_SERVICIOS,
    TipoContrato.OBRA_PUBLICA,
    TipoContrato.CONSULTORIA,
    TipoContrato.SUMINISTRO,
    TipoContrato.CONCESION,
    TipoContrato.INTERADMINISTRATIVO,
    TipoContrato.CONVENIO_ASOCIACION,
    TipoContrato.ARRENDAMIENTO,
    TipoContrato.COMODATO,
    TipoContrato.ENCARGO_FIDUCIARIO,
    TipoContrato.FIDUCIA_PUBLICA,
    TipoContrato.EMPRESTITO
  ]
}

// Tipos de compromiso simplificados para UI (mantener compatibilidad)
export const TipoCompromiso = {
  CONTRACTUAL: 'CONTRACTUAL',
  NO_CONTRACTUAL: 'NO_CONTRACTUAL'
} as const

export type TipoCompromiso = typeof TipoCompromiso[keyof typeof TipoCompromiso]

// Etiquetas de Tipos de Compromiso para UI
export const TIPO_COMPROMISO_LABELS: Record<TipoCompromiso, string> = {
  [TipoCompromiso.CONTRACTUAL]: 'Compromiso Contractual',
  [TipoCompromiso.NO_CONTRACTUAL]: 'Compromiso No Contractual'
}

// Modalidades de pago actualizadas según nuestra conversación
export const ModalidadPago = {
  UNICO: 'UNICO',
  MENSUAL: 'MENSUAL',
  ANTICIPO_SALDOS: 'ANTICIPO_SALDOS',
  // Modalidades adicionales que estaban en useCrearRPForm
  BIMESTRAL: 'BIMESTRAL',
  TRIMESTRAL: 'TRIMESTRAL',
  SEMESTRAL: 'SEMESTRAL',
  ANUAL: 'ANUAL',
  UNICO_PAGO: 'UNICO_PAGO'
} as const

export type ModalidadPago = typeof ModalidadPago[keyof typeof ModalidadPago]

// Interfaz simplificada para generar cronograma en formulario
export interface CuotaCronograma {
  numero_cuota: number
  fecha_pago: string
  valor_cuota: number
  descripcion: string
  porcentaje: number
}

export interface CronogramaPago {
  id: string
  numero_cuota: number
  fecha_pago: string
  valor_cuota: number
  concepto: string // 'ANTICIPO', 'CUOTA_1', 'SALDO_FINAL', etc.
  descripcion?: string
  porcentaje: number
  requisitos?: string[]
  estado: 'PENDIENTE' | 'OP_GENERADA' | 'PP_GENERADA' | 'CE_GENERADO' | 'PAGADA'

  // Referencias a documentos generados
  op_id?: number
  pp_id?: number
  ce_id?: number
}

// Interface para datos de cronograma simplificada para formularios
export interface CronogramaPagoData {
  numero_cuota: number
  fecha_pago: string
  valor_cuota: number
  concepto: string
  descripcion?: string
  porcentaje: number
  requisitos?: string
}

// Interface para detalle CDP-RP en formularios
export interface RPDetalleCDPData {
  cdp_id: string
  valor_cdp_original: number // Este sí va aquí porque es específico del detalle
  valor_utilizado: number
  valor_liberado: number
  porcentaje_utilizacion: number
  observaciones?: string
}

// Interface principal del RP
export interface RP {
  // DATOS DE IDENTIFICACIÓN
  id: number
  numero_rp: string
  fecha_elaboracion: string
  fecha_expedicion?: string | null  // Puede no estar disponible según el estado del RP
  vigencia_fiscal: number
  empresa: number

  // 🆔 INFORMACIÓN DEL CDP PRINCIPAL (desde el serializer backend)
  // Nota: El RP soporta multi-CDP, por eso no hay un objeto 'cdp' completo
  // sino campos del primer CDP para referencia rápida
  cdp_id?: number  // ID del primer CDP asociado
  cdp_numero?: string  // Número del CDP principal asociado
  cdp_fecha_expedicion?: string  // Fecha de expedición del CDP principal

  // Objeto CDP opcional para compatibilidad con código de exportación existente
  cdp?: {
    numero_cdp?: string
    fecha_elaboracion?: string
    fecha_expedicion?: string
    rubro_presupuestal_codigo?: string
    rubro_codigo_completo?: string
    rubro_presupuestal_nombre?: string
    valor_solicitado?: number
    es_multirrubro?: boolean
    detalles?: unknown[]
  }

  // 💰 GESTIÓN DE VALORES CDP vs CONTRATO
  valor_total_cdps: number // Valor total de los CDPs utilizados
  valor_contrato: number // Valor real del contrato adjudicado (puede ser menor)
  valor_diferencia: number // Diferencia a liberar: CDPs - Contrato (campo del modelo backend)
  valor_diferencia_total: number // Alias del campo anterior para compatibilidad
  liberar_diferencias: boolean // Si se debe liberar la diferencia al presupuesto

  // DATOS DEL CONTRATO/CONVENIO
  objeto_contractual: string
  tipo_contrato: TipoContrato
  modalidad_seleccion: ModalidadSeleccion
  numero_contrato?: string
  fecha_contrato?: string
  fecha_inicio_contrato?: string  // Fecha de inicio del contrato
  fecha_fin_contrato?: string     // Fecha de finalización del contrato

  plazo_ejecucion: number // días

  // BENEFICIARIO OBLIGATORIO (A diferencia del CDP)
  beneficiario: Beneficiario | number  // Puede ser objeto completo o solo ID
  beneficiario_id: string
  // Campos adicionales del serializer
  beneficiario_info?: Beneficiario  // Objeto completo del beneficiario (SerializerMethodField)
  beneficiario_nombre?: string  // nombre_completo desde el serializer
  beneficiario_documento?: string  // numero_identificacion desde el serializer

  // 💰 MANEJO DE PAGOS Y ANTICIPOS (Nuevos campos definidos)
  modalidad_pago: ModalidadPago
  tiene_anticipo: boolean
  valor_anticipo?: number
  porcentaje_anticipo?: number
  valor_saldo_contrato: number // Valor total - anticipo
  duracion_meses: number // Duración en meses para cálculos automáticos
  es_nomina: boolean // Identificar si es un RP de nómina

  // CRONOGRAMA DE PAGOS AUTOMÁTICO
  cronograma_pagos: CronogramaPago[]
  valor_total_cronograma: number

  // RUBROS PRESUPUESTALES (Heredados de CDPs)
  detalles_rubro?: {
    id: number
    rubro_presupuestal: number
    rubro_codigo: string
    rubro_nombre: string
    rubro_saldo: number
    valor: number
    porcentaje: number
  }[]

  // DISTRIBUCIÓN VIGENCIAS (Si el contrato es plurianual)
  distribucion_vigencias?: {
    vigencia: number
    valor: number
    porcentaje: number
  }[]


  // INFORMACIÓN CONTRACTUAL ADICIONAL
  observaciones?: string

  // 🎯 CLASIFICACIÓN OFICIAL CONTRALORÍA (desde el backend)
  tipo_compromiso: TipoCompromiso  // CONTRACTUAL o NO_CONTRACTUAL
  tipo_pago: TipoPagoContraloria  // Código oficial (TP1-TP5, C1-C12)
  tipo_pago_contraloria: TipoPagoContraloria  // Alias de tipo_pago
  fuente_financiacion: FuenteFinanciacion  // Fuente de financiación

  // CONTROL Y AUDITORÍA
  estado: EstadoRP
  anulado: boolean               // Campo específico para RPs según reglas del proyecto
  usuario_solicita: string
  usuario_autoriza?: string
  fecha_autorizacion?: string

  // RESPONSABLES DEL CDP (para firmas en reportes)
  cdp_responsable_presupuesto?: string  // Responsable del presupuesto desde el CDP
  cdp_cargo_responsable?: string        // Cargo del responsable desde el CDP
  cdp_elaborado_por?: string           // Usuario que elaboró el CDP
  cdp_cargo_elaborador?: string        // Cargo del elaborador (siempre "Contratista")
  fecha_anulacion?: string       // Fecha cuando se anuló
  motivo_anulacion?: string

  // EJECUCIÓN
  valor_ejecutado: number
  saldo_por_ejecutar: number
  numero_obligaciones: number

  // METADATOS
  empresa_id: string
  created_at: string
  updated_at: string
  created_by: string
  updated_by?: string
}

// Datos para actualizar RP (campos editables según nivel de permisos)
export interface ActualizarRPData {
  // Campos informativos (siempre editables)
  observaciones?: string

  // Objeto contractual (IMPORTANTE: El backend espera 'objeto_contrato')
  objeto_contrato?: string  // Backend field name
  objeto_contractual?: string  // Frontend alias (se mapea a objeto_contrato)

  // Valores (necesarios para validaciones)
  valor_contrato?: number

  // Campos contractuales básicos (nivel parcial+)
  numero_contrato?: string
  fecha_contrato?: string  // Alias de fecha_inicio_contrato
  fecha_suscripcion_contrato?: string
  fecha_inicio_contrato?: string
  fecha_fin_contrato?: string

  // Campos de ejecución (solo nivel completo - regeneran cronograma)
  plazo_ejecucion?: number
  duracion_meses?: number

  // Modalidad de pagos (solo nivel completo - regeneran cronograma)
  modalidad_pago?: ModalidadPago
  tiene_anticipo?: boolean
  valor_anticipo?: number
  porcentaje_anticipo?: number

  // Información contractual adicional (solo nivel completo)
  tipo_contrato?: TipoContrato
  modalidad_seleccion?: ModalidadSeleccion

  // Clasificación
  es_nomina?: boolean
  tipo_pago?: TipoPagoContraloria  // Backend field name
  tipo_pago_contraloria?: TipoPagoContraloria  // Frontend alias
  fuente_financiacion?: FuenteFinanciacion
  tipo_compromiso?: TipoCompromiso

  // Beneficiario (solo nivel completo + validación especial)
  beneficiario?: number  // Backend field name
  beneficiario_id?: number  // Frontend alias

  // Control de cronograma
  tiene_cronograma?: boolean

  // Flags de control
  regenerar_cronograma?: boolean
  confirmar_desvinculacion?: boolean

  // Cronograma modificado para casos de edición de fechas específicas
  cronograma_modificado?: CronogramaPagoData[]

  // Rubros modificados (solo en BORRADOR)
  rubros_modificados?: {
    id: number
    rubro_presupuestal: number
    valor: number
    porcentaje: number
  }[]
}

// Enum para niveles de edición
export const NivelEdicionRP = {
  COMPLETO: 'completo',
  PARCIAL: 'parcial',
  SOLO_OBSERVACIONES: 'solo_observaciones'
} as const

export type NivelEdicionRP = typeof NivelEdicionRP[keyof typeof NivelEdicionRP]

// Interface para análisis de impacto
export interface AnalisisImpactoRP {
  requiere_desvinculacion: boolean
  documentos_afectados: string[]
  campos_cronograma: string[]
  nivel_riesgo: 'bajo' | 'medio' | 'alto'
  mensaje_usuario: string
}

// Datos para crear RP (Actualizado con nuevos campos)
export interface CrearRPData {
  // Identificación
  numero_rp?: string // Se genera automáticamente
  vigencia_fiscal?: number // Se obtiene del CDP
  fecha_expedicion?: string // Fecha de expedición del RP

  // 💰 GESTIÓN DE VALORES CDP vs CONTRATO
  valor_total_cdps: number // Suma de valores de CDPs seleccionados
  valor_contrato: number // Valor real adjudicado en el proceso
  valor_diferencia_total?: number // Se calcula automáticamente
  liberar_diferencias: boolean // Si liberar diferencia al presupuesto

  // 🎯 CLASIFICACIÓN OFICIAL CONTRALORÍA
  tipo_compromiso: TipoCompromiso // Determina si requiere información contractual
  tipo_pago_contraloria: TipoPagoContraloria // Código oficial Contraloría (TP1, C1, etc.)
  fuente_financiacion: FuenteFinanciacion // Fuente de financiación (FF1, FF2, etc.)

  objeto_contractual: string
  // CAMPOS CONTRACTUALES (Solo para tipo_compromiso = CONTRACTUAL)
  tipo_contrato?: TipoContrato
  modalidad_seleccion?: ModalidadSeleccion
  numero_contrato?: string
  fecha_contrato?: string

  plazo_ejecucion: number
  duracion_meses: number
  beneficiario?: number // ID del beneficiario (ForeignKey en backend)
  beneficiario_id?: number // Campo interno del formulario (equivale a beneficiario)

  // Campos de pagos y anticipos
  modalidad_pago: ModalidadPago
  tiene_anticipo: boolean
  valor_anticipo: number
  porcentaje_anticipo: number
  valor_saldo_contrato?: number // Se calcula automáticamente
  es_nomina: boolean

  // Cronograma (se puede generar automáticamente o definir manual)
  cronograma_pagos: Omit<CronogramaPago, 'id' | 'estado' | 'op_id' | 'pp_id' | 'ce_id'>[]
  generar_cronograma_automatico?: boolean // Flag para generar automáticamente

  distribucion_vigencias?: {
    vigencia: number
    valor: number
  }[]
  observaciones?: string

  // Control y auditoría
  usuario_solicita?: string // Se obtiene del usuario autenticado
  estado?: EstadoRP // Por defecto ELABORADO

  // Campos para múltiples CDPs
  cdps_seleccionados?: RPDetalleCDPData[]

  // 🆕 RUBROS PRESUPUESTALES: Heredados de los CDPs seleccionados
  detalles_rubro?: {
    rubro_id: number
    valor: number
  }[]

  // CDPs (IDs solamente para el backend)
  cdp_ids?: number[]

  // Fechas contractuales (requeridas por backend)
  fecha_inicio_contrato?: string
  fecha_fin_contrato?: string
}

// Interface base para filtros de RPs (campos que acepta el backend)
export interface FiltrosRP {
  anulado?: boolean
  tipo_contrato?: TipoContrato
  modalidad_seleccion?: ModalidadSeleccion
  vigencia_fiscal?: number
  es_nomina?: boolean
  estado?: EstadoRP  // Filtro por estado (BORRADOR, EXPEDIDO, ANULADO, etc.)
  // Campos de búsqueda
  search?: string
  // Campos de ordenamiento
  ordering?: string
}

// Interface para filtros de RPs con criterios adicionales específicos del sistema
export interface FiltrosRPEspecificos extends FiltrosRP {
  tiene_anticipo?: boolean
  valor_minimo?: number
  valor_maximo?: number
}

// Conjunto de tipos no contractuales para validación rápida
export const TIPOS_NO_CONTRACTUALES = new Set([
  TipoContrato.NOMINA,
  TipoContrato.SEGURIDAD_SOCIAL,
  TipoContrato.SERVICIOS_PUBLICOS,
  TipoContrato.VIATICOS,
  TipoContrato.GASTOS_GENERALES,
  TipoContrato.TRANSFERENCIAS,
  TipoContrato.SENTENCIAS,
  TipoContrato.OTROS_NO_CONTRACTUALES
])

// Función helper para determinar si un tipo es contractual
export const estipoContractual = (tipo: TipoContrato): boolean => {
  return !TIPOS_NO_CONTRACTUALES.has(tipo)
}

// Función helper para determinar si un tipo es nómina o seguridad social
export const esTipoNomina = (tipo: TipoContrato): boolean => {
  return tipo === TipoContrato.NOMINA || tipo === TipoContrato.SEGURIDAD_SOCIAL
}

/**
 * Estadísticas GLOBALES de RPs
 * 
 * Estos datos reflejan el estado real de TODOS los RPs en la base de datos,
 * no están afectados por la paginación de la tabla principal.
 * 
 * Backend: `GET /api/v1/registros-presupuestales/estadisticas/`
 */
export interface EstadisticasRP {
  // Totales generales
  total_rps: number                    // Total de RPs (todos los estados)
  total_expedidos: number              // RPs en estado EXPEDIDO
  total_anulados: number               // RPs en estado ANULADO

  // Valores monetarios
  valor_total: number                  // Valor total de TODOS los RPs
  valor_total_expedido: number         // Valor total solo de RPs EXPEDIDOS
  valor_ejecutado_total: number        // Valor ejecutado (obligaciones generadas)

  // Distribución por estado (incluye TODOS los estados)
  total_por_estado: Record<string, number>  // { "BORRADOR": 25, "EXPEDIDO": 120, ... }
  por_estado?: Record<string, number>       // Alias para compatibilidad

  // Distribución por tipo de contrato (opcional)
  por_tipo_contrato?: Array<{
    tipo_contrato: string | null
    total: number
  }>

  // Campos opcionales (no implementados actualmente en backend)
  total_por_tipo_contrato?: Record<TipoContrato, number>
  total_por_modalidad?: Record<ModalidadSeleccion, number>
  promedio_valor?: number
  promedio_plazo?: number
}

// Estados del flujo del RP
export const FLUJO_ESTADOS_RP: Record<EstadoRP, EstadoRP[]> = {
  [EstadoRP.BORRADOR]: [EstadoRP.EXPEDIDO, EstadoRP.ANULADO],
  [EstadoRP.EXPEDIDO]: [EstadoRP.ANULADO, EstadoRP.PARCIALMENTE_EJECUTADO, EstadoRP.EJECUTADO],
  [EstadoRP.PARCIALMENTE_EJECUTADO]: [EstadoRP.EJECUTADO, EstadoRP.ANULADO],
  [EstadoRP.EJECUTADO]: [],
  [EstadoRP.ANULADO]: []
}

export const COLORES_ESTADO_RP: Record<EstadoRP, string> = {
  [EstadoRP.BORRADOR]: '#6B7280',              // Gris
  [EstadoRP.EXPEDIDO]: '#70AD47',              // Verde - Color identificativo RP
  [EstadoRP.PARCIALMENTE_EJECUTADO]: '#F59E0B', // Amarillo
  [EstadoRP.EJECUTADO]: '#10B981',             // Verde oscuro
  [EstadoRP.ANULADO]: '#EF4444'                // Rojo
}


// 💰 INTERFACES PARA GESTIÓN DE DIFERENCIAS CDP vs CONTRATO

export interface DiferenciaCDP {
  cdp_id: string
  valor_cdp_original: number
  valor_rp_comprometido: number
  valor_diferencia: number
  porcentaje_diferencia: number
  debe_liberarse: boolean
  fecha_liberacion?: string
  liberado_por?: string
  observaciones_liberacion?: string
}

export interface ProcesoContratacion {
  numero_proceso: string
  tipo_proceso: ModalidadSeleccion
  fecha_apertura: string
  fecha_cierre: string
  propuestas_recibidas: PropuestaContratacion[]
  propuesta_seleccionada_id?: string
  criterios_evaluacion?: string[]
  observaciones?: string
}

export interface PropuestaContratacion {
  id: string
  proponente: string
  documento_proponente: string
  valor_propuesta: number
  plazo_propuesto: number
  puntaje_tecnico?: number
  puntaje_economico?: number
  puntaje_total?: number
  fue_seleccionada: boolean
  observaciones?: string
}

// Función helper para calcular diferencias automáticamente
export const calcularDiferenciaCDP = (
  valorCDP: number,
  valorContrato: number
): DiferenciaCDP => {
  const diferencia = valorCDP - valorContrato
  const porcentaje = ((diferencia / valorCDP) * 100)

  return {
    cdp_id: '',
    valor_cdp_original: valorCDP,
    valor_rp_comprometido: valorContrato,
    valor_diferencia: diferencia,
    porcentaje_diferencia: porcentaje,
    debe_liberarse: diferencia > 0
  }
}
