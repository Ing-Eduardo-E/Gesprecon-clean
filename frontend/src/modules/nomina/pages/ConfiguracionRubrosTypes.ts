// Auto-extracted types from ConfiguracionRubrosPage

// ─── Tipos ────────────────────────────────────────────────────────────────────

export interface ConfiguracionRubro {
  id: number;
  vigencia: number;
  grupo: string;
  grupo_label: string;
  centro_costos?: string | null;      // null para PUBLICA, ACU|ALC|ASE|ADM para EICE
  centro_costos_label?: string;       // ← devuelto por el serializer v2 
  rubro: number;
  rubro_codigo: string;
  rubro_nombre: string;
  activo: boolean;
}

export const CC_OPTIONS = [
  { value: 'ACU', label: 'Acueducto' },
  { value: 'ALC', label: 'Alcantarillado' },
  { value: 'ASE', label: 'Aseo' },
  { value: 'ADM', label: 'Administrativo' },
] as const;
export type CcValue = typeof CC_OPTIONS[number]['value'];

/** Clave compuesta para EICE: "grupo__cc" / para publica: "grupo" */
export const makeKey = (grupo: string, cc?: string | null) => cc ? `${grupo}__${cc}` : grupo;

export interface RubroOption {
  id: number;
  codigo_completo: string;
  nombre: string;
  disponible?: number;
}

// ─── Definición de grupos granulares ─────────────────────────────────────────

export interface GrupoInfo {
  key: string;
  label: string;
  description: string;
  tag?: string;          // etiqueta con % o nota
}

