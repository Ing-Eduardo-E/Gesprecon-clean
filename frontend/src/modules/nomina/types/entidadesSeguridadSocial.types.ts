/**
 * Tipos para Entidades de Seguridad Social - Colombia 2025
 * EPS, AFP (FondoPension), Fondos de Cesantías, Cajas de Compensación, ARL
 */

// ─── Discriminated types ──────────────────────────────────────────────────────

export type TipoRegimenEPS = 'CONTRIBUTIVO' | 'SUBSIDIADO' | 'AMBOS';
export type TipoAFP = 'PRIVADO' | 'PUBLICO';
export type TipoARL = 'PRIVADA' | 'PUBLICA';

// ─── Interfaces base ──────────────────────────────────────────────────────────

export interface EntidadSeguridadSocialBase {
  id: number;
  /** Código interno del sistema */
  codigo: string;
  /** Código oficial planilla PILA - obligatorio para reportes de aportes */
  codigoPila: string | null;
  nit: string | null;
  nombre: string;
  nombreCorto: string | null;
  /** Nombre corto si disponible, nombre completo si no */
  displayNombre: string;
  isActive: boolean;
}

// ─── Entidades específicas ────────────────────────────────────────────────────

export interface EPSEntity extends EntidadSeguridadSocialBase {
  tipoRegimen: TipoRegimenEPS;
  /** Códigos DANE de departamentos donde opera (vacío = cobertura nacional) */
  departamentosCobertura: string[];
}

export interface AFPEntity extends EntidadSeguridadSocialBase {
  tipo: TipoAFP;
}

export interface FondoCesantiasEntity extends EntidadSeguridadSocialBase {
  esFna: boolean;
}

export interface CajaCompensacionEntity extends EntidadSeguridadSocialBase {
  departamento: string | null;
  codigoDepartamento: string | null;
}

export interface ARLEntity extends EntidadSeguridadSocialBase {
  tipo: TipoARL;
}

// ─── Respuestas API (snake_case → camelCase en el servicio) ──────────────────

export interface EPSApiResponse {
  id: number;
  codigo: string;
  codigo_pila: string | null;
  nit: string | null;
  nombre: string;
  nombre_corto: string | null;
  display_nombre: string;
  tipo_regimen: TipoRegimenEPS;
  departamentos_cobertura: string[];
  is_active: boolean;
}

export interface AFPApiResponse {
  id: number;
  codigo: string;
  codigo_pila: string | null;
  nit: string | null;
  nombre: string;
  nombre_corto: string | null;
  display_nombre: string;
  tipo: TipoAFP;
  is_active: boolean;
}

export interface FondoCesantiasApiResponse {
  id: number;
  codigo: string;
  codigo_pila: string | null;
  nit: string | null;
  nombre: string;
  nombre_corto: string | null;
  display_nombre: string;
  es_fna: boolean;
  is_active: boolean;
}

export interface CajaCompensacionApiResponse {
  id: number;
  codigo: string;
  codigo_pila: string | null;
  nit: string | null;
  nombre: string;
  nombre_corto: string | null;
  display_nombre: string;
  departamento: string | null;
  codigo_departamento: string | null;
  is_active: boolean;
}

export interface ARLApiResponse {
  id: number;
  codigo: string;
  codigo_pila: string | null;
  nit: string | null;
  nombre: string;
  nombre_corto: string | null;
  display_nombre: string;
  tipo: TipoARL;
  is_active: boolean;
}

// ─── Opciones para selects ────────────────────────────────────────────────────

export interface EntidadSelectOption {
  value: number;
  label: string;
  /** Código PILA - importante para reportes */
  sublabel?: string;
  meta?: {
    codigoPila?: string | null;
    nit?: string | null;
    tipo?: string;
    departamento?: string | null;
  };
}

// ─── Helpers para convertir API → entidad ────────────────────────────────────

export function mapEPS(r: EPSApiResponse): EPSEntity {
  return {
    id: r.id,
    codigo: r.codigo,
    codigoPila: r.codigo_pila,
    nit: r.nit,
    nombre: r.nombre,
    nombreCorto: r.nombre_corto,
    displayNombre: r.display_nombre,
    isActive: r.is_active,
    tipoRegimen: r.tipo_regimen,
    departamentosCobertura: r.departamentos_cobertura,
  };
}

export function mapAFP(r: AFPApiResponse): AFPEntity {
  return {
    id: r.id,
    codigo: r.codigo,
    codigoPila: r.codigo_pila,
    nit: r.nit,
    nombre: r.nombre,
    nombreCorto: r.nombre_corto,
    displayNombre: r.display_nombre,
    isActive: r.is_active,
    tipo: r.tipo,
  };
}

export function mapFondoCesantias(r: FondoCesantiasApiResponse): FondoCesantiasEntity {
  return {
    id: r.id,
    codigo: r.codigo,
    codigoPila: r.codigo_pila,
    nit: r.nit,
    nombre: r.nombre,
    nombreCorto: r.nombre_corto,
    displayNombre: r.display_nombre,
    isActive: r.is_active,
    esFna: r.es_fna,
  };
}

export function mapCajaCompensacion(r: CajaCompensacionApiResponse): CajaCompensacionEntity {
  return {
    id: r.id,
    codigo: r.codigo,
    codigoPila: r.codigo_pila,
    nit: r.nit,
    nombre: r.nombre,
    nombreCorto: r.nombre_corto,
    displayNombre: r.display_nombre,
    isActive: r.is_active,
    departamento: r.departamento,
    codigoDepartamento: r.codigo_departamento,
  };
}

export function mapARL(r: ARLApiResponse): ARLEntity {
  return {
    id: r.id,
    codigo: r.codigo,
    codigoPila: r.codigo_pila,
    nit: r.nit,
    nombre: r.nombre,
    nombreCorto: r.nombre_corto,
    displayNombre: r.display_nombre,
    isActive: r.is_active,
    tipo: r.tipo,
  };
}
