// Tipos para el modulo de Configuracion de Centros de Costos - GESPRECON
// Entidades: Publica (Alcaldias, Personeria, Concejo) y EICE (Servicios Publicos)

export type TipoEntidad = 'PUBLICA' | 'EICE';

export type CodigoCentroCosto = 'ADM' | 'ACU' | 'ALC' | 'ASE';

export interface CentroCostoCatalogo {
  id: number;
  codigo: CodigoCentroCosto;
  nombre: string;
  descripcion?: string;
  esServicioPublico: boolean;
  orden: number;
  activo: boolean;
}

// Versiones snake_case que viene del backend
export interface CentroCostoCatalogoRaw {
  id: number;
  codigo: CodigoCentroCosto;
  nombre: string;
  descripcion?: string;
  es_servicio_publico: boolean;
  orden: number;
  activo: boolean;
}

export interface DistribucionItem {
  centro_costo_id: number;
  codigo: CodigoCentroCosto;
  nombre: string;
  activo: boolean;
  porcentaje: number;
}

export interface DistribucionResumen {
  vigencia_id: number;
  vigencia_anio: number | null;
  empresa_id: number;
  distribucion: DistribucionItem[];
  total_porcentaje: number;
  es_valido: boolean;
}

export interface GuardarDistribucionPayload {
  vigencia_id: number;
  centros: {
    centro_costo_id: number;
    activo: boolean;
    porcentaje_aporte: number;
  }[];
}

export interface CopiarVigenciaPayload {
  vigencia_origen_id: number;
  vigencia_destino_id: number;
}

export const NOMBRE_CENTRO: Record<CodigoCentroCosto, string> = {
  ADM: 'Administrativo',
  ACU: 'Acueducto',
  ALC: 'Alcantarillado',
  ASE: 'Aseo',
};

export const COLOR_CENTRO: Record<CodigoCentroCosto, string> = {
  ADM: 'text-slate-600 dark:text-slate-400',
  ACU: 'text-blue-600 dark:text-blue-400',
  ALC: 'text-green-600 dark:text-green-400',
  ASE: 'text-orange-600 dark:text-orange-400',
};

export const BADGE_COLOR_CENTRO: Record<CodigoCentroCosto, string> = {
  ADM: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
  ACU: 'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300',
  ALC: 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300',
  ASE: 'bg-orange-100 text-orange-700 dark:bg-orange-900 dark:text-orange-300',
};
