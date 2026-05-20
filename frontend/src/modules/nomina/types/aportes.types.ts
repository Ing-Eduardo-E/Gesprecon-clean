/**
 * Tipos TypeScript para el módulo de Aportes PILA / ASOPAGOS
 * Sistema de liquidación de aportes colombiano (Ley 100/1993, Decreto 780/2016)
 */

// ─────────────────────────────────────────────
// Tipos base
// ─────────────────────────────────────────────

/** Niveles de riesgo ARL según Decreto 1607/2002 */
export type NivelRiesgoARL = 1 | 2 | 3 | 4 | 5;

/** Tipo de entidad para determinar parafiscales aplicables */
export type TipoEntidad = 'PUBLICA' | 'PRIVADA';

/** Identificador de un concepto parafiscal */
export type ConceptoParafiscal = 'SENA' | 'ICBF' | 'ESAP' | 'MINEDU';

// ─────────────────────────────────────────────
// Tarifas ARL
// ─────────────────────────────────────────────

/** Tarifas ARL por nivel de riesgo (Decreto 1607/2002) */
export const TARIFAS_ARL: Record<NivelRiesgoARL, number> = {
  1: 0.00522,
  2: 0.01044,
  3: 0.02436,
  4: 0.04350,
  5: 0.06960,
} as const;

// ─────────────────────────────────────────────
// Datos de entrada
// ─────────────────────────────────────────────

/** Datos mínimos de un empleado para calcular aportes */
export interface EmpleadoAportes {
  id: number;
  nombre?: string;
  /** Ingreso Base de Cotización — NO incluye subsidios no salariales */
  ibc: number;
  /** Nivel de riesgo ARL del cargo */
  nivelRiesgoARL?: NivelRiesgoARL;
  eps?: { nit: string; nombre: string };
  afp?: { nit: string; nombre: string };
}

/** Configuración de la liquidación de planilla */
export interface ConfigLiquidacion {
  /** Si la entidad es pública (aplican ESAP y MINEDU) */
  esEntidadPublica: boolean;
  /** Nivel de riesgo ARL predominante (si todos tienen el mismo) */
  nivelRiesgoARL: NivelRiesgoARL;
}

// ─────────────────────────────────────────────
// Resultados de cálculo
// ─────────────────────────────────────────────

/** Desglose de un aporte bipartito (empleado + empleador) */
export interface AporteDesglosado {
  /** Nombre del concepto (SALUD, PENSION, etc.) */
  concepto: string;
  /** Porcentaje total (sumado) */
  porcentajeTotal: number;
  /** Porcentaje a cargo del empleador */
  porcentajeEmpleador: number;
  /** Porcentaje a cargo del empleado */
  porcentajeEmpleado: number;
  /** Valor bruto sin redondear */
  valorBruto: number;
  /**
   * Valor empleador redondeado.
   * Para SALUD: derivado de total - empleado.
   * Para PENSIÓN: redondeado independientemente (12%).
   */
  valorEmpleador: number;
  /**
   * Valor empleado redondeado.
   * Para SALUD: redondeado independientemente (4%).
   * Para PENSIÓN: derivado de total - empleador.
   */
  valorEmpleado: number;
  /** Valor total redondeado al 100 hacia arriba (algoritmo ASOPAGOS) */
  valorTotalRedondeado: number;
}

/** Liquidación individual de aportes para un empleado */
export interface LiquidacionEmpleado {
  empleadoId: number;
  ibc: number;
  salud: AporteDesglosado;
  pension: AporteDesglosado;
  /** Valor total ARL redondeado */
  arl: number;
  /** Valor total CCF redondeado */
  ccf: number;
  parafiscales: {
    sena: number;
    icbf: number;
    /** Solo entidades públicas */
    esap?: number;
    /** Solo entidades públicas */
    minedu?: number;
  };
  totalEmpleador: number;
  totalEmpleado: number;
  totalAportes: number;
}

/** Totales consolidados de la planilla PILA */
export interface TotalesConsolidados {
  salud: number;
  pension: number;
  arl: number;
  ccf: number;
  sena: number;
  icbf: number;
  esap: number;
  minedu: number;
  total: number;
}

/** Planilla PILA completa */
export interface PlanillaPILA {
  numero?: string;
  periodo: string;
  fechaGeneracion?: string;
  fechaLimitePago?: string;
  entidad: {
    nit: string;
    razonSocial: string;
    tipoEntidad: TipoEntidad;
  };
  empleados: LiquidacionEmpleado[];
  totales: TotalesConsolidados;
}

/** Comparación entre cálculo propio y referencia ASOPAGOS */
export interface ComparacionAsopagos {
  calculado: TotalesConsolidados;
  referenciaAsopagos: Partial<TotalesConsolidados>;
  diferencias: Partial<Record<keyof TotalesConsolidados, {
    calculado: number;
    asopagos: number;
    diferencia: number;
  }>>;
  coincide: boolean;
}
