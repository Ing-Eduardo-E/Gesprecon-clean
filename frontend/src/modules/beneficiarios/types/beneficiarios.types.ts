/**
 * Tipos para el módulo de Beneficiarios
 * Sistema de gestión de beneficiarios de recursos públicos
 */

// ============================================================================
// ENUMS
// ============================================================================

export const TipoBeneficiario = {
  // Vinculados laboralmente
  EMPLEADO: 'EMPLEADO',
  PENSIONADO: 'PENSIONADO',
  APRENDIZ: 'APRENDIZ',                                       // Aprendiz SENA / practicante

  // Contratación externa
  CONTRATISTA: 'CONTRATISTA',
  CONSORCIO_UNION_TEMPORAL: 'CONSORCIO_UNION_TEMPORAL',        // Consorcio / Unión Temporal (Art. 7 Ley 80)
  ESAL: 'ESAL',                                               // Entidad Sin Ánimo de Lucro (Art. 355 CN)
  INTERVENTOR: 'INTERVENTOR',                                 // Contrato de interventoría

  // Bienes y servicios
  PROVEEDOR: 'PROVEEDOR',
  PERSONA_NATURAL_INDEPENDIENTE: 'PERSONA_NATURAL_INDEPENDIENTE',

  // Entidades
  ENTIDAD_PUBLICA: 'ENTIDAD_PUBLICA',
  ENTIDAD_SEGURIDAD_SOCIAL: 'ENTIDAD_SEGURIDAD_SOCIAL',        // EPS, AFP, ARL, Cajas, Cesantías
  ENTIDAD_FINANCIERA: 'ENTIDAD_FINANCIERA',                    // Bancos, cooperativas, libranzas

  // Transferencias
  BENEFICIARIO_TRANSFERENCIA: 'BENEFICIARIO_TRANSFERENCIA',

  // Genéricos
  TERCERO: 'TERCERO',
  OTRO: 'OTRO'
} as const

export type TipoBeneficiario = typeof TipoBeneficiario[keyof typeof TipoBeneficiario]

export const ClaseEmpleado = {
  CARRERA_ADMINISTRATIVA: 'CARRERA_ADMINISTRATIVA',
  LIBRE_NOMBRAMIENTO: 'LIBRE_NOMBRAMIENTO',
  PLANTA_TEMPORAL: 'PLANTA_TEMPORAL',
  PROVISIONAL: 'PROVISIONAL',
  TRABAJADOR_OFICIAL: 'TRABAJADOR_OFICIAL',
  CONTRATO_TERMINO_INDEFINIDO: 'CONTRATO_TERMINO_INDEFINIDO',
  CONTRATO_TERMINO_FIJO: 'CONTRATO_TERMINO_FIJO',
  OTRO: 'OTRO'
} as const

export type ClaseEmpleado = typeof ClaseEmpleado[keyof typeof ClaseEmpleado]

export const TipoPersona = {
  NATURAL: 'NATURAL',
  JURIDICA: 'JURIDICA'
} as const

export type TipoPersona = typeof TipoPersona[keyof typeof TipoPersona]

export const TipoIdentificacion = {
  CC: 'CC',         // Cédula de Ciudadanía
  CE: 'CE',         // Cédula de Extranjería
  NIT: 'NIT',       // Número de Identificación Tributaria
  PASAPORTE: 'PASAPORTE', // Pasaporte
  TI: 'TI',         // Tarjeta de Identidad
  RC: 'RC',         // Registro Civil
  NUIP: 'NUIP',     // Número Único de Identificación Personal
  CD: 'CD',         // Carné Diplomático
  SC: 'SC',         // Salvoconducto
  PR: 'PR'          // Pasaporte de la República de Colombia
} as const

export type TipoIdentificacion = typeof TipoIdentificacion[keyof typeof TipoIdentificacion]

export const EstadoBeneficiario = {
  ACTIVO: 'ACTIVO',
  INACTIVO: 'INACTIVO',
  BLOQUEADO: 'BLOQUEADO'
} as const

export type EstadoBeneficiario = typeof EstadoBeneficiario[keyof typeof EstadoBeneficiario]

// ============================================================================
// INTERFACES
// ============================================================================

export interface Beneficiario {
  id: number

  // Clasificación
  tipo_beneficiario: TipoBeneficiario
  tipo_persona: TipoPersona

  // Identificación
  tipo_identificacion: TipoIdentificacion
  numero_identificacion: string

  // Nombres (Persona Natural)
  primer_nombre?: string
  segundo_nombre?: string | null
  primer_apellido?: string
  segundo_apellido?: string | null

  // Razón Social (Persona Jurídica)
  razon_social?: string | null

  // Ubicación (direccion es OBLIGATORIO)
  direccion: string
  ciudad?: string | null
  departamento?: string | null

  // Contacto
  telefono?: string | null
  email?: string | null

  // Información adicional
  cargo?: string | null
  clase_empleado?: ClaseEmpleado | null
  fecha_nacimiento?: string | null

  // Estado
  estado: EstadoBeneficiario

  // Computed
  nombre_completo?: string
  puede_ser_responsable?: boolean
  en_nomina?: boolean
  /** PK del registro Empleado vinculado en nómina (≠ Beneficiario.id) */
  empleado_id?: number | null

  // Auditoría
  created_at: string
  updated_at: string
  created_by: string
  updated_by?: string | null

  // Multi-tenant
  empresa: number
}

export interface BeneficiarioCreate {
  tipo_beneficiario: TipoBeneficiario
  tipo_persona: TipoPersona
  tipo_identificacion: TipoIdentificacion
  numero_identificacion: string

  // Persona Natural
  primer_nombre?: string
  segundo_nombre?: string
  primer_apellido?: string
  segundo_apellido?: string

  // Persona Jurídica
  razon_social?: string

  // Ubicación (direccion OBLIGATORIO)
  direccion: string
  ciudad?: string
  departamento?: string

  // Contacto
  telefono?: string
  email?: string

  // Info adicional
  cargo?: string
  clase_empleado?: ClaseEmpleado
  fecha_nacimiento?: string | null

  // Estado (opcional, por defecto ACTIVO)
  estado?: EstadoBeneficiario
}

export interface BeneficiarioUpdate {
  tipo_beneficiario?: TipoBeneficiario
  tipo_persona?: TipoPersona
  tipo_identificacion?: TipoIdentificacion
  numero_identificacion?: string

  primer_nombre?: string
  segundo_nombre?: string
  primer_apellido?: string
  segundo_apellido?: string
  razon_social?: string

  direccion?: string
  ciudad?: string
  departamento?: string

  telefono?: string
  email?: string
  cargo?: string
  clase_empleado?: ClaseEmpleado
  fecha_nacimiento?: string | null
  estado?: EstadoBeneficiario
}

export interface FiltrosBeneficiarios {
  search?: string
  tipo_beneficiario?: TipoBeneficiario
  tipo_persona?: TipoPersona
  estado?: EstadoBeneficiario
  solo_responsables?: boolean  // Filtro especial para responsables de documentos
}

// ============================================================================
// LABELS
// ============================================================================

export const TipoBeneficiarioLabels: Record<TipoBeneficiario, string> = {
  // Vinculados laboralmente
  EMPLEADO: 'Empleado',
  PENSIONADO: 'Pensionado',
  APRENDIZ: 'Aprendiz / Practicante',

  // Contratación externa
  CONTRATISTA: 'Contratista',
  CONSORCIO_UNION_TEMPORAL: 'Consorcio / Unión Temporal',
  ESAL: 'Entidad Sin Ánimo de Lucro (ESAL)',
  INTERVENTOR: 'Interventor',

  // Bienes y servicios
  PROVEEDOR: 'Proveedor',
  PERSONA_NATURAL_INDEPENDIENTE: 'Persona Natural Independiente',

  // Entidades
  ENTIDAD_PUBLICA: 'Entidad Pública',
  ENTIDAD_SEGURIDAD_SOCIAL: 'Entidad de Seguridad Social (EPS/AFP/ARL)',
  ENTIDAD_FINANCIERA: 'Entidad Financiera',

  // Transferencias
  BENEFICIARIO_TRANSFERENCIA: 'Beneficiario Transferencia',

  // Genéricos
  TERCERO: 'Tercero',
  OTRO: 'Otro'
}

// ============================================================================
// GRUPOS DE TIPOS POR MÓDULO
// Usar estos conjuntos en SelectorBeneficiario para filtrar por contexto.
// ============================================================================

/** Tipos válidos como CONTRATISTA en el módulo Contratación */
export const TIPOS_CONTRATISTA: TipoBeneficiario[] = [
  TipoBeneficiario.CONTRATISTA,
  TipoBeneficiario.CONSORCIO_UNION_TEMPORAL,
  TipoBeneficiario.ESAL,
  TipoBeneficiario.INTERVENTOR,
  TipoBeneficiario.PERSONA_NATURAL_INDEPENDIENTE,
  TipoBeneficiario.PROVEEDOR,
  TipoBeneficiario.ENTIDAD_PUBLICA,
]

/** Tipos válidos como SUPERVISOR de contrato (funcionarios internos) */
export const TIPOS_SUPERVISOR: TipoBeneficiario[] = [
  TipoBeneficiario.EMPLEADO,
]

/** Tipos válidos en el módulo Nómina */
export const TIPOS_NOMINA: TipoBeneficiario[] = [
  TipoBeneficiario.EMPLEADO,
  TipoBeneficiario.PENSIONADO,
  TipoBeneficiario.APRENDIZ,
  TipoBeneficiario.ENTIDAD_SEGURIDAD_SOCIAL,
  TipoBeneficiario.ENTIDAD_FINANCIERA,
]

export const ClaseEmpleadoLabels: Record<ClaseEmpleado, string> = {
  CARRERA_ADMINISTRATIVA: 'Carrera Administrativa',
  LIBRE_NOMBRAMIENTO: 'Libre Nombramiento y Remoción',
  PLANTA_TEMPORAL: 'Planta Temporal',
  PROVISIONAL: 'Provisional',
  TRABAJADOR_OFICIAL: 'Trabajador Oficial',
  CONTRATO_TERMINO_INDEFINIDO: 'Contrato Término Indefinido',
  CONTRATO_TERMINO_FIJO: 'Contrato Término Fijo',
  OTRO: 'Otro'
}

export const TipoPersonaLabels: Record<TipoPersona, string> = {
  NATURAL: 'Persona Natural',
  JURIDICA: 'Persona Jurídica'
}

export const TipoIdentificacionLabels: Record<TipoIdentificacion, string> = {
  CC: 'Cédula de Ciudadanía',
  CE: 'Cédula de Extranjería',
  NIT: 'NIT',
  PASAPORTE: 'Pasaporte',
  TI: 'Tarjeta de Identidad',
  RC: 'Registro Civil',
  NUIP: 'NUIP',
  CD: 'Carné Diplomático',
  SC: 'Salvoconducto',
  PR: 'Pasaporte República de Colombia'
}

export const EstadoBeneficiarioLabels: Record<EstadoBeneficiario, string> = {
  ACTIVO: 'Activo',
  INACTIVO: 'Inactivo',
  BLOQUEADO: 'Bloqueado'
}
