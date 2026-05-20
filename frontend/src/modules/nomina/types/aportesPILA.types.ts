/**
 * Tipos TypeScript para el estándar PILA colombiano
 * Cubre empleados dependientes e independientes.
 * Compatible con ASOPAGOS, SOI, Aportes en Línea.
 */

// ─── Base ────────────────────────────────────────

/** Tipo de aportante según el PILA */
export type TipoAportante = 'EMPLEADOR' | 'INDEPENDIENTE';

/** Tipo de entidad — determina parafiscales aplicables */
export type TipoEntidad = 'PUBLICA' | 'PRIVADA' | 'EICE';

/** Nivel de riesgo ARL según Decreto 1607/2002 */
export type NivelRiesgoARL = 1 | 2 | 3 | 4 | 5;

/** Subtipo de independiente */
export type SubtipoIndependiente = 'CONTRATO_PSP' | 'VOLUNTARIO_ARL' | 'RENTISTA' | 'OTRO';

// ─── Configuración ───────────────────────────────

/** Configuración para liquidar una planilla */
export interface ConfiguracionPlanilla {
  tipoAportante: TipoAportante;
  tipoEntidad?: TipoEntidad;
  nivelRiesgoARL: NivelRiesgoARL;
  /** Si el independiente cotiza ARL voluntariamente (default: true para PSP) */
  incluyeARL?: boolean;
}

// ─── Resultados independiente ────────────────────

/** Resultado de liquidar aportes para un trabajador independiente */
export interface ResultadoPlanillaIndependiente {
  ibc: number;
  /** Pensión 16% (100% a cargo del cotizante) */
  pension: number;
  /** Salud 12.5% (100% a cargo del cotizante) */
  salud: number;
  /** ARL — tarifa según nivel de riesgo */
  arl: number;
  /** pension + salud + arl */
  total: number;
  /** Valores brutos antes del redondeo PILA */
  detalles: {
    pensionBruto: number;
    saludBruto: number;
    arlBruto: number;
  };
}

// ─── Resultados empleador ────────────────────────

/** Detalle de aportes de un empleado dentro de la planilla */
export interface DetalleEmpleadoPILA {
  empleadoId: number;
  ibc: number;
  salud: number;
  pension: number;
  arl: number;
  ccf: number;
  parafiscales: {
    sena: number;
    icbf: number;
    esap?: number;
    minedu?: number;
  };
}

/** Resultado consolidado de la planilla de un empleador */
export interface ResultadoPlanillaEmpleador {
  /** Número de empleados */
  empleados: number;
  /** Suma de todos los IBC */
  ibcTotal: number;
  /** Total salud consolidado */
  salud: number;
  /** Total pensión consolidado */
  pension: number;
  /** Total ARL consolidado */
  arl: number;
  /** Total CCF consolidado */
  ccf: number;
  /** Total SENA consolidado */
  sena: number;
  /** Total ICBF consolidado */
  icbf: number;
  /** Total ESAP (solo entidades públicas) */
  esap?: number;
  /** Total MINEDU (solo entidades públicas) */
  minedu?: number;
  /** Gran total planilla */
  total: number;
  /** Desglose por cada empleado */
  detallesPorEmpleado: DetalleEmpleadoPILA[];
}

// ─── Tarifas ─────────────────────────────────────

/** Tarifas ARL por nivel de riesgo — Decreto 1607/2002 */
export const TARIFAS_ARL_PILA: Record<NivelRiesgoARL, number> = {
  1: 0.00522,
  2: 0.01044,
  3: 0.02436,
  4: 0.04350,
  5: 0.06960,
} as const;
