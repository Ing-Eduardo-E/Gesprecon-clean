/**
 * Tipos TypeScript para el módulo CDP (Certificado de Disponibilidad Presupuestal)
 * Basado en Decreto 111 de 1996 - Artículo 71
 * Actualizado para coincidir con el modelo Django backend
 */

export const EstadoCDP = {
  ELABORADO: 'ELABORADO',
  CERTIFICADO: 'CERTIFICADO',
  ANULADO: 'ANULADO',
  EXPIRADO: 'EXPIRADO'
} as const

export type EstadoCDP = typeof EstadoCDP[keyof typeof EstadoCDP]

// Enums basados en clasificación oficial de la Contraloría General de la República
export const TipoPagoCDP = {
  TP1_NOMINA: 'TP1',
  TP2_CONTRIBUCIONES_NOMINA: 'TP2',
  TP3_PRESTACIONES_SOCIALES: 'TP3',
  TP4_VIATICOS_GASTOS_TRANSPORTE: 'TP4',
  TP5_SERVICIO_DEUDA: 'TP5'
} as const

export type TipoPagoCDP = typeof TipoPagoCDP[keyof typeof TipoPagoCDP]

export const TipoContratoCDP = {
  C1_PRESTACION_SERVICIOS: 'C1',
  C2_CONSULTORIAS: 'C2',
  C3_MANTENIMIENTO_REPARACION: 'C3',
  C4_OBRA_PUBLICA: 'C4',
  C5_COMPRA_VENTA_SUMINISTRO: 'C5',
  C6_CONCESION: 'C6',
  C7_COMODATOS: 'C7',
  C8_ARRENDAMIENTOS: 'C8',
  C9_SEGUROS: 'C9',
  C10_CONVENIOS: 'C10',
  C11_EMPRESTITOS: 'C11',
  C12_OTROS: 'C12'
} as const

export type TipoContratoCDP = typeof TipoContratoCDP[keyof typeof TipoContratoCDP]

// Enum unificado para el formulario CDP
export const TipoOperacionCDP = {
  // Tipos de Pago (TP1-TP5)
  TP1_NOMINA: 'TP1',
  TP2_CONTRIBUCIONES_NOMINA: 'TP2',
  TP3_PRESTACIONES_SOCIALES: 'TP3',
  TP4_VIATICOS_GASTOS_TRANSPORTE: 'TP4',
  TP5_SERVICIO_DEUDA: 'TP5',
  // Tipos de Contrato (C1-C12)
  C1_PRESTACION_SERVICIOS: 'C1',
  C2_CONSULTORIAS: 'C2',
  C3_MANTENIMIENTO_REPARACION: 'C3',
  C4_OBRA_PUBLICA: 'C4',
  C5_COMPRA_VENTA_SUMINISTRO: 'C5',
  C6_CONCESION: 'C6',
  C7_COMODATOS: 'C7',
  C8_ARRENDAMIENTOS: 'C8',
  C9_SEGUROS: 'C9',
  C10_CONVENIOS: 'C10',
  C11_EMPRESTITOS: 'C11',
  C12_OTROS: 'C12'
} as const

export type TipoOperacionCDP = typeof TipoOperacionCDP[keyof typeof TipoOperacionCDP]

// Fuentes de Financiación según clasificación oficial Contraloría (FF1-FF11)
export const FuenteFinanciacionCDP = {
  FF1_RECURSOS_PROPIOS: 'FF1',
  FF2_SGP_EDUCACION: 'FF2',
  FF3_SGP_SALUD: 'FF3',
  FF4_SGP_AGUA_SANEAMIENTO: 'FF4',
  FF5_SGP_RECREACION_DEPORTE: 'FF5',
  FF6_SGP_CULTURA: 'FF6',
  FF7_CONVENIOS: 'FF7',
  FF8_ASIGNACIONES_ESPECIALES: 'FF8',
  FF9_CREDITOS: 'FF9',
  FF10_OTROS: 'FF10',
  FF11_REGALIAS: 'FF11'
} as const

export type FuenteFinanciacionCDP = typeof FuenteFinanciacionCDP[keyof typeof FuenteFinanciacionCDP]

// Situación de Fondos para CDPs
export const SituacionFondosCDP = {
  APROPIACION: 'APROPIACION',
  VIGENCIAS_FUTURAS: 'VIGENCIAS_FUTURAS'
} as const

export type SituacionFondosCDP = typeof SituacionFondosCDP[keyof typeof SituacionFondosCDP]

export interface RubroPresupuestal {
  id: number
  codigo_completo: string
  nombre_cuenta: string
  tipo: string
  nivel: number
  presupuesto_inicial?: number // Opcional, puede ser null/undefined
  presupuesto_actual: number
  ejecutado: number
  disponible: number
  tipo_presupuesto: 'INGRESO' | 'GASTO'
  es_cuenta_final: boolean
  activo: boolean
}

export interface VigenciasFuturas {
  vigencia: number
  valor: number
  descripcion?: string
}

// Interface para detalles multirrubro de CDP
export interface DetalleMultirrubro {
  id: number
  rubro_presupuestal: number // ID del rubro (para compatibilidad con formularios)
  rubro?: {
    id: number
    codigo_completo: string
    nombre_cuenta: string
    presupuesto_actual: number
    ejecutado: number
    tipo: string
  }
  rubro_codigo: string
  rubro_nombre: string
  valor: number
  porcentaje: number
  descripcion: string
  fuente_financiacion?: string
  centro_costos?: string
  rubro_info?: {
    codigo_completo: string
    nombre_cuenta: string
  }
}

export interface BpinInfo {
  codigo_bpin: string | null
  producto_meta: string | null
  unidad_medida: string | null
  meta_fisica: string | null
}

// Interface principal del CDP conforme al modelo Django
export interface DisponibilidadPresupuestal {
  // Identificación
  id?: number
  numero_cdp?: string
  empresa?: number
  empresa_nombre?: string

  // Información presupuestal
  vigencia?: number // Año de la vigencia fiscal
  vigencia_fiscal?: number // Alias para compatibilidad
  rubro_presupuestal: number
  rubro_presupuestal_nombre?: string
  rubro_presupuestal_codigo?: string
  rubro_codigo_completo?: string
  rubro_saldo_actual?: number

  // Soporte multirrubro
  detalles?: DetalleMultirrubro[]

  // Valores presupuestales
  valor_solicitado: number
  saldo_disponible_anterior?: number
  saldo_disponible_actual?: number

  // Información del objeto del gasto
  tipo_operacion: TipoOperacionCDP
  objeto_gasto: string

  // Control de estado
  estado?: EstadoCDP

  // Fechas de control (readonly)
  fecha_elaboracion?: string
  fecha_elaboracion_formateada?: string
  fecha_revision?: string
  fecha_aprobacion?: string
  fecha_expedicion?: string
  fecha_anulacion?: string

  // Vigencias futuras
  requiere_vigencias_futuras: boolean
  vigencias_futuras?: VigenciasFuturas[]

  // Responsables y firmas
  elaborado_por?: string // Opcional - quien elabora/solicita el CDP
  elaborado_por_id?: number // ID del beneficiario que elabora
  elaborado_por_nombre?: string // Nombre de quien elabora
  revisado_por?: string
  aprobado_por?: string
  expedido_por?: string
  anulado_por?: string
  responsable_presupuesto?: string // Responsable que firma el CDP
  responsable_presupuesto_id?: number // ID del beneficiario responsable
  responsable_presupuesto_nombre?: string // Nombre de quien responde
  cargo_responsable?: string // Cargo del responsable

  // Anulación
  motivo_anulacion?: string

  // Información adicional
  observaciones?: string
  dependencia_solicitante: string

  // Control de vigencia
  fecha_vencimiento?: string
  dias_vigencia_cdp?: number
  activo?: boolean

  // Campos presupuestales adicionales
  situacion_fondos?: string

  // BPIN — derivado del rubro, solo para Alcaldías/Gobernaciones
  bpin_info?: BpinInfo | null

  // Propiedades calculadas
  dias_vigencia?: number
  puede_anularse?: boolean
  tiene_rps_relacionados?: boolean // Para determinar si se puede editar

  // Auditoría
  created_at?: string
  updated_at?: string
  created_by?: string
  updated_by?: string
}

// Formulario para crear CDP - Interface completa con todos los campos necesarios
export interface CDPFormData {
  // Identificación técnica
  numero_cdp?: string
  fecha_elaboracion?: string // Solo lectura - asignada automáticamente
  fecha_expedicion?: string
  dias_vigencia_cdp?: number
  vigencia_fiscal?: number

  // Datos presupuestales
  rubro_presupuestal: number
  valor_solicitado: number
  detalles?: Array<{
    rubro_id: number
    valor: number
    tipo_operacion?: string
    fuente_financiacion?: string
    centro_costos?: string
    descripcion?: string // Campo opcional para describir el detalle
  }>

  // Operación
  tipo_operacion: TipoOperacionCDP
  objeto_gasto: string
  requiere_vigencias_futuras: boolean
  vigencias_futuras?: VigenciasFuturas[]

  // Responsables y dependencias (IDs y nombres)
  responsable?: string // Funcionario responsable del CDP
  cargo_responsable?: string // Cargo del responsable de presupuesto
  elaborado_por?: string // Nombre completo del usuario autenticado que elabora
  usuario_elaborador_rol?: string // Rol del usuario que elabora el CDP
  elaborado_por_id?: string // ID del usuario
  dependencia_solicitante: string
  responsable_presupuesto?: string // Nombre completo
  responsable_presupuesto_id?: string // ID del usuario

  // Información adicional de presupuesto
  situacion_fondos?: SituacionFondosCDP | string

  // Otros campos
  observaciones?: string
  fecha_vencimiento?: string

  // Campos de índice flexibles para mapeo dinámico
  [key: string]: string | number | boolean | undefined | null | Array<unknown> | Record<string, unknown> | VigenciasFuturas[]
}

// Filtros para listado de CDPs
export interface CDPFilters {
  numero_cdp?: string
  estado?: EstadoCDP
  rubro_codigo?: string
  rubro_nombre?: string
  elaborado_por?: string
  fecha_desde?: string
  fecha_hasta?: string
  valor_min?: number
  valor_max?: number
  activo?: boolean
}

// Respuesta del API para verificar disponibilidad
export interface VerificacionDisponibilidad {
  rubro: {
    id: number
    codigo_completo: string
    nombre: string
    presupuesto_inicial: number
    presupuesto_actual: number
    ejecutado: number
    disponible: number
  }
  verificacion: {
    valor_solicitado: number
    saldo_disponible: number
    disponible: boolean
    diferencia: number
  }
  cdps_expedidos: {
    cantidad: number
    valor_total: number
    listado: {
      numero_cdp: string
      valor: number
      fecha_expedicion: string
      elaborado_por: string
    }[]
  }
}

// Estadísticas CDP
export interface EstadisticasCDP {
  resumen: {
    total_cdps: number
    valor_total_solicitado: number
    cdps_mes_actual: number
    valor_mes_actual: number
  }
  por_estado: {
    [key in EstadoCDP]: {
      nombre: string
      cantidad: number
      valor_total: number
    }
  }
  ultimos_cdps: {
    id: number
    numero_cdp: string
    empresa_nombre: string
    rubro_nombre: string
    rubro_codigo: string
    valor_solicitado: number
    estado: EstadoCDP
    fecha_elaboracion: string
    elaborado_por: string
    objeto_gasto: string
    activo: boolean
  }[]
}

// Opciones para el cambio de estado
export interface CambiarEstadoCDP {
  estado: EstadoCDP
  observaciones?: string
  motivo_anulacion?: string
}

// Labels para mostrar en la UI
export const ESTADO_CDP_LABELS: Record<EstadoCDP, string> = {
  [EstadoCDP.ELABORADO]: 'Elaborado',
  [EstadoCDP.CERTIFICADO]: 'Certificado',
  [EstadoCDP.ANULADO]: 'Anulado',
  [EstadoCDP.EXPIRADO]: 'Expirado'
}

// Etiquetas para tipos de operación basadas en clasificación oficial Contraloría
export const TIPO_OPERACION_LABELS: Record<TipoOperacionCDP, string> = {
  // Tipos de Pago (TP1-TP5)
  [TipoOperacionCDP.TP1_NOMINA]: '(TP1) Nómina',
  [TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA]: '(TP2) Contribuciones Inherentes a la Nómina',
  [TipoOperacionCDP.TP3_PRESTACIONES_SOCIALES]: '(TP3) Prestaciones Sociales',
  [TipoOperacionCDP.TP4_VIATICOS_GASTOS_TRANSPORTE]: '(TP4) Viáticos y Gastos de Transporte',
  [TipoOperacionCDP.TP5_SERVICIO_DEUDA]: '(TP5) Servicio de la Deuda',
  // Tipos de Contrato (C1-C12)
  [TipoOperacionCDP.C1_PRESTACION_SERVICIOS]: '(C1) Contratos de Prestación de Servicios',
  [TipoOperacionCDP.C2_CONSULTORIAS]: '(C2) Consultorías',
  [TipoOperacionCDP.C3_MANTENIMIENTO_REPARACION]: '(C3) Mantenimiento y Reparación',
  [TipoOperacionCDP.C4_OBRA_PUBLICA]: '(C4) Obra Pública',
  [TipoOperacionCDP.C5_COMPRA_VENTA_SUMINISTRO]: '(C5) Compra Ventas y Suministro',
  [TipoOperacionCDP.C6_CONCESION]: '(C6) Concesión',
  [TipoOperacionCDP.C7_COMODATOS]: '(C7) Comodatos',
  [TipoOperacionCDP.C8_ARRENDAMIENTOS]: '(C8) Arrendamientos',
  [TipoOperacionCDP.C9_SEGUROS]: '(C9) Seguros',
  [TipoOperacionCDP.C10_CONVENIOS]: '(C10) Convenios',
  [TipoOperacionCDP.C11_EMPRESTITOS]: '(C11) Empréstitos',
  [TipoOperacionCDP.C12_OTROS]: '(C12) Otros'
}

// Etiquetas para fuentes de financiación
export const FUENTE_FINANCIACION_LABELS: Record<FuenteFinanciacionCDP, string> = {
  [FuenteFinanciacionCDP.FF1_RECURSOS_PROPIOS]: '(FF1) Recursos Propios',
  [FuenteFinanciacionCDP.FF2_SGP_EDUCACION]: '(FF2) SGP Sector Educación',
  [FuenteFinanciacionCDP.FF3_SGP_SALUD]: '(FF3) SGP Sector Salud',
  [FuenteFinanciacionCDP.FF4_SGP_AGUA_SANEAMIENTO]: '(FF4) SGP Agua Potable y Saneamiento Básico',
  [FuenteFinanciacionCDP.FF5_SGP_RECREACION_DEPORTE]: '(FF5) SGP Recreación y Deporte',
  [FuenteFinanciacionCDP.FF6_SGP_CULTURA]: '(FF6) SGP Cultura',
  [FuenteFinanciacionCDP.FF7_CONVENIOS]: '(FF7) Convenios',
  [FuenteFinanciacionCDP.FF8_ASIGNACIONES_ESPECIALES]: '(FF8) Asignaciones Especiales',
  [FuenteFinanciacionCDP.FF9_CREDITOS]: '(FF9) Créditos',
  [FuenteFinanciacionCDP.FF10_OTROS]: '(FF10) Otros',
  [FuenteFinanciacionCDP.FF11_REGALIAS]: '(FF11) Regalías'
}

// Etiquetas para situación de fondos
export const SITUACION_FONDOS_LABELS: Record<SituacionFondosCDP, string> = {
  [SituacionFondosCDP.APROPIACION]: 'Apropiación Vigente',
  [SituacionFondosCDP.VIGENCIAS_FUTURAS]: 'Vigencias Futuras'
}

// Colores para estados
export const ESTADO_CDP_COLORS: Record<EstadoCDP, string> = {
  [EstadoCDP.ELABORADO]: 'blue',
  [EstadoCDP.CERTIFICADO]: 'green',
  [EstadoCDP.ANULADO]: 'red',
  [EstadoCDP.EXPIRADO]: 'gray'
}
