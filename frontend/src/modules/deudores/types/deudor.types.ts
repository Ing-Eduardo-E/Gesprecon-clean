/**
 * Tipos para el módulo de Deudores
 * Terceros que deben dinero a la entidad (para Ingresos)
 */

// ===== ENUMS =====

export const TipoDeudor = {
  GOBIERNO_NACIONAL: 'GOBIERNO_NACIONAL',
  GOBERNACION: 'GOBERNACION',
  MUNICIPIO: 'MUNICIPIO',
  ENTIDAD_TERRITORIAL: 'ENTIDAD_TERRITORIAL',
  ENTIDAD_PUBLICA: 'ENTIDAD_PUBLICA',
  EMPRESA_PRIVADA: 'EMPRESA_PRIVADA',
  PERSONA_NATURAL: 'PERSONA_NATURAL',
  USUARIO_SERVICIO: 'USUARIO_SERVICIO',
  CONTRIBUYENTE: 'CONTRIBUYENTE',
  ARRENDATARIO: 'ARRENDATARIO',
  OTRO: 'OTRO',
} as const;

export type TipoDeudorType = typeof TipoDeudor[keyof typeof TipoDeudor];

export const TipoDeudorLabels: Record<TipoDeudorType, string> = {
  GOBIERNO_NACIONAL: 'Gobierno Nacional',
  GOBERNACION: 'Gobernación',
  MUNICIPIO: 'Municipio',
  ENTIDAD_TERRITORIAL: 'Entidad Territorial',
  ENTIDAD_PUBLICA: 'Entidad Pública',
  EMPRESA_PRIVADA: 'Empresa Privada',
  PERSONA_NATURAL: 'Persona Natural',
  USUARIO_SERVICIO: 'Usuario de Servicio',
  CONTRIBUYENTE: 'Contribuyente',
  ARRENDATARIO: 'Arrendatario',
  OTRO: 'Otro',
};

export const TipoPersona = {
  NATURAL: 'NATURAL',
  JURIDICA: 'JURIDICA',
} as const;

export type TipoPersonaType = typeof TipoPersona[keyof typeof TipoPersona];

export const TipoPersonaLabels: Record<TipoPersonaType, string> = {
  NATURAL: 'Persona Natural',
  JURIDICA: 'Persona Jurídica',
};

export const TipoIdentificacion = {
  CC: 'CC',
  CE: 'CE',
  NIT: 'NIT',
  PASAPORTE: 'PASAPORTE',
  TI: 'TI',
  RC: 'RC',
  NUIP: 'NUIP',
} as const;

export type TipoIdentificacionType = typeof TipoIdentificacion[keyof typeof TipoIdentificacion];

export const TipoIdentificacionLabels: Record<TipoIdentificacionType, string> = {
  CC: 'Cédula de Ciudadanía',
  CE: 'Cédula de Extranjería',
  NIT: 'NIT',
  PASAPORTE: 'Pasaporte',
  TI: 'Tarjeta de Identidad',
  RC: 'Registro Civil',
  NUIP: 'NUIP',
};

export const EstadoDeudor = {
  ACTIVO: 'ACTIVO',
  INACTIVO: 'INACTIVO',
  SUSPENDIDO: 'SUSPENDIDO',
  EN_COBRO_COACTIVO: 'EN_COBRO_COACTIVO',
} as const;

export type EstadoDeudorType = typeof EstadoDeudor[keyof typeof EstadoDeudor];

export const EstadoDeudorLabels: Record<EstadoDeudorType, string> = {
  ACTIVO: 'Activo',
  INACTIVO: 'Inactivo',
  SUSPENDIDO: 'Suspendido',
  EN_COBRO_COACTIVO: 'En Cobro Coactivo',
};

// ===== INTERFACES =====

export interface Deudor {
  id: number;
  empresa: number;
  // Tipo y clasificación
  tipo_deudor: TipoDeudorType;
  tipo_deudor_display?: string;
  tipo_persona: TipoPersonaType;
  tipo_persona_display?: string;
  // Identificación
  tipo_identificacion: TipoIdentificacionType;
  tipo_identificacion_display?: string;
  numero_identificacion: string;
  digito_verificacion?: string | null;
  // Nombres (persona natural)
  primer_nombre: string;
  segundo_nombre?: string | null;
  primer_apellido: string;
  segundo_apellido?: string | null;
  // Razón social (persona jurídica)
  razon_social?: string | null;
  // Calculados
  nombre_completo: string;
  identificacion_completa: string;
  // Dirección
  direccion: string;
  ciudad?: string | null;
  departamento?: string | null;
  // Contacto
  telefono?: string | null;
  celular?: string | null;
  email?: string | null;
  // EICE - Servicios
  codigo_cliente?: string | null;
  numero_cuenta_servicio?: string | null;
  estrato?: number | null;
  zona?: string | null;
  ruta?: string | null;
  // Estado
  estado: EstadoDeudorType;
  estado_display?: string;
  // Otros
  observaciones?: string | null;
  // Auditoría
  created_at: string;
  updated_at: string;
  created_by?: number | null;
  updated_by?: number | null;
}

export interface DeudorList {
  id: number;
  numero_identificacion: string;
  nombre_completo: string;
  identificacion_completa: string;
  tipo_deudor: TipoDeudorType;
  tipo_deudor_display?: string;
  estado: EstadoDeudorType;
  estado_display?: string;
  telefono?: string | null;
  email?: string | null;
  codigo_cliente?: string | null;
}

export interface DeudorSelect {
  id: number;
  value: number;
  label: string;
  numero_identificacion: string;
  nombre_completo: string;
  identificacion_completa: string;
}

export interface DeudorFormData {
  tipo_deudor: TipoDeudorType;
  tipo_persona: TipoPersonaType;
  tipo_identificacion: TipoIdentificacionType;
  numero_identificacion: string;
  digito_verificacion?: string;
  primer_nombre?: string;
  segundo_nombre?: string;
  primer_apellido?: string;
  segundo_apellido?: string;
  razon_social?: string;
  direccion: string;
  ciudad?: string;
  departamento?: string;
  telefono?: string;
  celular?: string;
  email?: string;
  codigo_cliente?: string;
  numero_cuenta_servicio?: string;
  estrato?: number;
  zona?: string;
  ruta?: string;
  estado?: EstadoDeudorType;
  observaciones?: string;
}

export interface ImportarDeudoresResult {
  creados: number;
  actualizados: number;
  errores: Array<{
    fila: number;
    error: string | Record<string, string[]>;
  }>;
}
