/**
 * Tipos TypeScript para el módulo presupuestal
 * Definiciones de interfaces para catálogos y empresas
 */

// Tipos de empresa según backend
export const TipoEmpresa = {
  ENTIDAD_PUBLICA: 'PUBLICA',
  EICE: 'EICE'
} as const

export type TipoEmpresa = typeof TipoEmpresa[keyof typeof TipoEmpresa]

// Tipos de presupuesto
export const TipoPresupuesto = {
  INGRESO: 'INGRESO',
  GASTO: 'GASTO'
} as const

export type TipoPresupuesto = typeof TipoPresupuesto[keyof typeof TipoPresupuesto]

// Tipos de cuenta según clasificación presupuestal
export const TipoCuenta = {
  AUXILIAR: 'A',
  CUENTA_FINAL: 'C'
} as const

export type TipoCuenta = typeof TipoCuenta[keyof typeof TipoCuenta]

// Interface para catálogo presupuestal base
export interface CatalogoPresupuestal {
  id: string
  codigo_completo: string
  nivel: number
  tipo: TipoCuenta
  tipo_display: string
  nombre_cuenta: string
  definicion: string
  soporte_legal: string | null
  activo: boolean
  es_cuenta_final: boolean
  es_auxiliar: boolean
  codigo_padre: string | null
  created_at: string
  updated_at: string
}

// Interface para respuesta de API de catálogos
export interface CatalogosResponse {
  results: CatalogoPresupuestal[]
  meta: {
    tabla: string
    tipo_empresa: string
    tipo_presupuesto: string
    total_registros: number
    acceso_permitido: boolean
  }
}

// Interface para información de empresa del usuario
export interface EmpresaInfo {
  id: string
  nombre: string
  tipo: TipoEmpresa
}

// Interface para el contexto del usuario autenticado
export interface UsuarioContexto {
  email: string
  empresa: EmpresaInfo | null
}

// Props para componentes de consulta de catálogos
export interface ConsultaCatalogosProps {
  tipoPresupuesto: TipoPresupuesto
  className?: string
}

// Estado de carga para formularios
export interface EstadoCarga {
  cargando: boolean
  error: string | null
  datos: CatalogoPresupuestal[]
  total: number
}

// Interface para rubro presupuestal de empresa
export interface RubroPresupuestal {
  id: string
  empresa: string
  codigo_completo: string
  nivel: number
  tipo: TipoCuenta
  nombre_cuenta: string
  definicion: string | null
  soporte_legal: string | null
  tipo_presupuesto: TipoPresupuesto
  // Campos contables
  cuipo: string | null
  contabilidad_1: string | null
  contabilidad_2: string | null
  contraloria: string | null
  // Campos presupuestales
  presupuesto_inicial: number
  presupuesto_actual: number
  ejecutado: number
  disponible: number
  monto_aplazado_vigente: number  // Monto neto congelado
  saldo_disponible_real: number   // presupuesto_actual - ejecutado - monto_aplazado_vigente
  activo: boolean
  padre: string | null
  created_at: string
  updated_at: string
  created_by: string
}

// Datos para crear un nuevo rubro
export interface CrearRubroData {
  codigo: string
  tipo_presupuesto: TipoPresupuesto
}

// Respuesta de búsqueda de catálogo por código
export interface BusquedaCatalogoResponse {
  success: boolean
  encontrado?: boolean
  catalogo?: {
    codigo_completo: string
    nombre_cuenta: string
    tipo: string  // Tipo real del catálogo (A o C)
    nivel: number // Nivel real del catálogo
    definicion: string
    soporte_legal: string
    // Campos adicionales de validación
    validado_cgn: boolean
    tipo_entidad: string
    tipo_presupuesto: string
  }
  error?: string
  codigo?: string
  tipo_entidad?: string
  tipo_presupuesto?: string
}

// Props para formulario de creación de rubros
export interface CreacionRubrosFormProps {
  tipoPresupuesto: TipoPresupuesto
  onRubroCreado?: (rubro: RubroPresupuestal) => void
  className?: string
}