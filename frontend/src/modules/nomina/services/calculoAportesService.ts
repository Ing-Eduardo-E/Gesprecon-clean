/**
 * Servicio de Cálculo de Aportes PILA
 *
 * Implementa el algoritmo ASOPAGOS:
 *   1. Calcular aporte bruto por empleado
 *   2. Redondear al 100 HACIA ARRIBA por empleado
 *   3. Sumar los valores ya redondeados
 *
 * Referencias legales:
 *   - Ley 100 de 1993 (seguridad social)
 *   - Decreto 1607 de 2002 (clasificación ARL)
 *   - Decreto 780 de 2016 (planilla PILA integrada)
 */

import { redondeoAsopagos, calcularAporteRedondeado } from '../utils/redondeo';
import type {
  NivelRiesgoARL,
  AporteDesglosado,
  LiquidacionEmpleado,
  TotalesConsolidados,
  ConfigLiquidacion,
  EmpleadoAportes,
  ComparacionAsopagos,
} from '../types/aportes.types';
import { TARIFAS_ARL } from '../types/aportes.types';

// ─────────────────────────────────────────────
// Constantes de porcentajes vigentes
// ─────────────────────────────────────────────

const PORCENTAJES = {
  SALUD: {
    TOTAL: 0.125,       // 12.5%
    EMPLEADOR: 0.085,   // 8.5%
    EMPLEADO: 0.04,     // 4.0%
  },
  PENSION: {
    TOTAL: 0.16,        // 16%
    EMPLEADOR: 0.12,    // 12%
    EMPLEADO: 0.04,     // 4%
  },
  CCF: 0.04,            // 4%
  PARAFISCALES: {
    SENA_PUBLICO: 0.005,    // 0.5% entidades públicas
    SENA_PRIVADO: 0.02,     // 2.0% entidades privadas
    ICBF: 0.03,             // 3.0%
    ESAP: 0.005,            // 0.5% solo entidades públicas
    MINEDU: 0.01,           // 1.0% solo entidades públicas
  },
} as const;

// ─────────────────────────────────────────────
// Cálculos por empleado individual
// ─────────────────────────────────────────────

/**
 * Calcula el aporte de SALUD para un empleado.
 *
 * Algoritmo ASOPAGOS para el desglose:
 *   - valorEmpleado  = ceil(ibc × 4%  / 100) × 100  (se redondea independently)
 *   - valorTotal     = ceil(ibc × 12.5% / 100) × 100
 *   - valorEmpleador = valorTotal − valorEmpleado     (derivado)
 */
export function calcularAporteSalud(ibc: number): AporteDesglosado {
  const valorBruto = ibc * PORCENTAJES.SALUD.TOTAL;
  const valorTotalRedondeado = redondeoAsopagos(valorBruto);
  // El aporte del empleado (4%) se redondea independientemente
  const valorEmpleado = calcularAporteRedondeado(ibc, PORCENTAJES.SALUD.EMPLEADO);
  // El empleador absorbe la diferencia tras el redondeo
  const valorEmpleador = valorTotalRedondeado - valorEmpleado;

  return {
    concepto: 'SALUD',
    porcentajeTotal: PORCENTAJES.SALUD.TOTAL * 100,
    porcentajeEmpleador: PORCENTAJES.SALUD.EMPLEADOR * 100,
    porcentajeEmpleado: PORCENTAJES.SALUD.EMPLEADO * 100,
    valorBruto,
    valorEmpleador,
    valorEmpleado,
    valorTotalRedondeado,
  };
}

/**
 * Calcula el aporte de PENSIÓN para un empleado.
 *
 * Algoritmo ASOPAGOS para el desglose:
 *   - valorEmpleador = ceil(ibc × 12% / 100) × 100   (se redondea independientemente)
 *   - valorTotal     = ceil(ibc × 16% / 100) × 100
 *   - valorEmpleado  = valorTotal − valorEmpleador    (derivado)
 */
export function calcularAportePension(ibc: number): AporteDesglosado {
  const valorBruto = ibc * PORCENTAJES.PENSION.TOTAL;
  const valorTotalRedondeado = redondeoAsopagos(valorBruto);
  // El aporte del empleador (12%) se redondea independientemente
  const valorEmpleador = calcularAporteRedondeado(ibc, PORCENTAJES.PENSION.EMPLEADOR);
  // El empleado absorbe la diferencia tras el redondeo
  const valorEmpleado = valorTotalRedondeado - valorEmpleador;

  return {
    concepto: 'PENSION',
    porcentajeTotal: PORCENTAJES.PENSION.TOTAL * 100,
    porcentajeEmpleador: PORCENTAJES.PENSION.EMPLEADOR * 100,
    porcentajeEmpleado: PORCENTAJES.PENSION.EMPLEADO * 100,
    valorBruto,
    valorEmpleador,
    valorEmpleado,
    valorTotalRedondeado,
  };
}

/**
 * Calcula el aporte ARL para un empleado.
 * Aporte 100% a cargo del empleador.
 *
 * @param ibc          - Ingreso Base de Cotización
 * @param nivelRiesgo  - Nivel de riesgo ARL (1 al 5)
 */
export function calcularAporteARL(ibc: number, nivelRiesgo: NivelRiesgoARL): number {
  const tarifa = TARIFAS_ARL[nivelRiesgo];
  return calcularAporteRedondeado(ibc, tarifa);
}

/**
 * Calcula el aporte a Caja de Compensación Familiar (4%).
 * Aporte 100% a cargo del empleador.
 */
export function calcularAporteCCF(ibc: number): number {
  return calcularAporteRedondeado(ibc, PORCENTAJES.CCF);
}

// ─────────────────────────────────────────────
// Cálculos consolidados (suma de redondeados por empleado)
// ─────────────────────────────────────────────

/**
 * Calcula el total de salud sumando los aportes redondeados por empleado.
 * ⚠️ NO redondea el consolidado — solo suma los valores ya redondeados.
 */
export function calcularAporteSaludConsolidado(empleados: Array<{ ibc: number }>): number {
  return empleados.reduce((total, emp) => total + calcularAporteSalud(emp.ibc).valorTotalRedondeado, 0);
}

/**
 * Calcula el total de pensión sumando los aportes redondeados por empleado.
 */
export function calcularAportePensionConsolidado(empleados: Array<{ ibc: number }>): number {
  return empleados.reduce((total, emp) => total + calcularAportePension(emp.ibc).valorTotalRedondeado, 0);
}

/**
 * Calcula el total de ARL sumando los aportes redondeados por empleado.
 */
export function calcularAporteARLConsolidado(
  empleados: Array<{ ibc: number; nivelRiesgoARL?: NivelRiesgoARL }>,
  nivelRiesgoDefault: NivelRiesgoARL = 1,
): number {
  return empleados.reduce((total, emp) => {
    const nivel = emp.nivelRiesgoARL ?? nivelRiesgoDefault;
    return total + calcularAporteARL(emp.ibc, nivel);
  }, 0);
}

/**
 * Calcula el total de CCF sumando los aportes redondeados por empleado.
 */
export function calcularAporteCCFConsolidado(empleados: Array<{ ibc: number }>): number {
  return empleados.reduce((total, emp) => total + calcularAporteCCF(emp.ibc), 0);
}

/**
 * Calcula un parafiscal consolidado sumando los aportes redondeados POR EMPLEADO.
 *
 * @param empleados        - Array con el IBC de cada empleado
 * @param concepto         - SENA | ICBF | ESAP | MINEDU
 * @param esEntidadPublica - Afecta el % de SENA y habilita ESAP/MINEDU
 */
export function calcularParafiscales(
  empleados: Array<{ ibc: number }>,
  concepto: 'SENA' | 'ICBF' | 'ESAP' | 'MINEDU',
  esEntidadPublica = true,
): number {
  let porcentaje: number;

  switch (concepto) {
    case 'SENA':
      porcentaje = esEntidadPublica
        ? PORCENTAJES.PARAFISCALES.SENA_PUBLICO
        : PORCENTAJES.PARAFISCALES.SENA_PRIVADO;
      break;
    case 'ICBF':
      porcentaje = PORCENTAJES.PARAFISCALES.ICBF;
      break;
    case 'ESAP':
      if (!esEntidadPublica) return 0;
      porcentaje = PORCENTAJES.PARAFISCALES.ESAP;
      break;
    case 'MINEDU':
      if (!esEntidadPublica) return 0;
      porcentaje = PORCENTAJES.PARAFISCALES.MINEDU;
      break;
    default:
      return 0;
  }

  // ⚠️ CRÍTICO: redondear POR EMPLEADO y luego sumar
  return empleados.reduce(
    (total, emp) => total + calcularAporteRedondeado(emp.ibc, porcentaje),
    0,
  );
}

// ─────────────────────────────────────────────
// Liquidación completa
// ─────────────────────────────────────────────

/**
 * Calcula la liquidación individual de aportes para un empleado.
 */
export function liquidarEmpleado(
  empleado: EmpleadoAportes,
  config: ConfigLiquidacion,
): LiquidacionEmpleado {
  const { ibc, id } = empleado;
  const { esEntidadPublica, nivelRiesgoARL } = config;
  const nivel = empleado.nivelRiesgoARL ?? nivelRiesgoARL;

  const salud = calcularAporteSalud(ibc);
  const pension = calcularAportePension(ibc);
  const arl = calcularAporteARL(ibc, nivel);
  const ccf = calcularAporteCCF(ibc);

  const sena = calcularAporteRedondeado(
    ibc,
    esEntidadPublica ? PORCENTAJES.PARAFISCALES.SENA_PUBLICO : PORCENTAJES.PARAFISCALES.SENA_PRIVADO,
  );
  const icbf = calcularAporteRedondeado(ibc, PORCENTAJES.PARAFISCALES.ICBF);
  const esap = esEntidadPublica ? calcularAporteRedondeado(ibc, PORCENTAJES.PARAFISCALES.ESAP) : 0;
  const minedu = esEntidadPublica ? calcularAporteRedondeado(ibc, PORCENTAJES.PARAFISCALES.MINEDU) : 0;

  const totalEmpleado = salud.valorEmpleado + pension.valorEmpleado;
  const totalEmpleador =
    salud.valorEmpleador + pension.valorEmpleador + arl + ccf + sena + icbf + esap + minedu;
  const totalAportes = salud.valorTotalRedondeado + pension.valorTotalRedondeado + arl + ccf + sena + icbf + esap + minedu;

  return {
    empleadoId: id,
    ibc,
    salud,
    pension,
    arl,
    ccf,
    parafiscales: { sena, icbf, ...(esEntidadPublica ? { esap, minedu } : {}) },
    totalEmpleado,
    totalEmpleador,
    totalAportes,
  };
}

/**
 * Calcula los totales consolidados de la planilla PILA.
 * Implementa exactamente el algoritmo ASOPAGOS.
 *
 * @param empleados - Array de empleados con su IBC
 * @param config    - Configuración de la liquidación
 * @returns Totales por concepto y gran total
 */
export function calcularTotalPlanilla(
  empleados: Array<{ ibc: number; nivelRiesgoARL?: NivelRiesgoARL }>,
  config: ConfigLiquidacion,
): number {
  const totales = calcularTotalesConsolidados(empleados, config);
  return totales.total;
}

/**
 * Calcula todos los totales consolidados de la planilla.
 */
export function calcularTotalesConsolidados(
  empleados: Array<{ ibc: number; nivelRiesgoARL?: NivelRiesgoARL }>,
  config: ConfigLiquidacion,
): TotalesConsolidados {
  const { esEntidadPublica, nivelRiesgoARL } = config;

  const salud = calcularAporteSaludConsolidado(empleados);
  const pension = calcularAportePensionConsolidado(empleados);
  const arl = calcularAporteARLConsolidado(empleados, nivelRiesgoARL);
  const ccf = calcularAporteCCFConsolidado(empleados);
  const sena = calcularParafiscales(empleados, 'SENA', esEntidadPublica);
  const icbf = calcularParafiscales(empleados, 'ICBF', esEntidadPublica);
  const esap = calcularParafiscales(empleados, 'ESAP', esEntidadPublica);
  const minedu = calcularParafiscales(empleados, 'MINEDU', esEntidadPublica);

  const total = salud + pension + arl + ccf + sena + icbf + esap + minedu;

  return { salud, pension, arl, ccf, sena, icbf, esap, minedu, total };
}

// ─────────────────────────────────────────────────────────────────────────────
// API estándar PILA (compatible con SOI + ASOPAGOS)
// Funciones con la nomenclatura del prompt y nuevos tipos
// ─────────────────────────────────────────────────────────────────────────────

import { redondeoPILA } from '../utils/redondeoPILA';
import type {
  NivelRiesgoARL as NivelRiesgoARLP,
  ConfiguracionPlanilla,
  ResultadoPlanillaIndependiente,
  ResultadoPlanillaEmpleador,
  DetalleEmpleadoPILA,
} from '../types/aportesPILA.types';
import { TARIFAS_ARL_PILA } from '../types/aportesPILA.types';

const POROS = {
  SALUD: 0.125,
  PENSION: 0.16,
  CCF: 0.04,
  SENA_PUBLICO: 0.005,
  SENA_PRIVADO: 0.02,
  ICBF: 0.03,
  ESAP: 0.005,
  MINEDU: 0.01,
} as const;

/**
 * Calcula aportes para un **trabajador independiente**.
 * El independiente asume el 100 % de Pensión (16 %), Salud (12.5 %) y ARL.
 *
 * Verificado contra:
 *   - SOI 6001565516 — Eduardo Enriquez (IBC $2,300,000)   → total $667,600 ✅
 *   - SOI 6001578901 — Vilma Guerrero  (IBC $1,750,905)   → total $508,300 ✅
 */
export function calcularTotalPlanillaIndependiente(
  ibc: number,
  config: { nivelRiesgoARL?: NivelRiesgoARLP; incluyeARL?: boolean } = {},
): ResultadoPlanillaIndependiente {
  const { nivelRiesgoARL = 1, incluyeARL = true } = config;

  const pensionBruto = ibc * POROS.PENSION;
  const saludBruto = ibc * POROS.SALUD;
  const arlBruto = incluyeARL ? ibc * TARIFAS_ARL_PILA[nivelRiesgoARL] : 0;

  const pension = redondeoPILA(pensionBruto);
  const salud = redondeoPILA(saludBruto);
  const arl = redondeoPILA(arlBruto);

  return {
    ibc,
    pension,
    salud,
    arl,
    total: pension + salud + arl,
    detalles: { pensionBruto, saludBruto, arlBruto },
  };
}

/**
 * Calcula el total consolidado de un concepto para múltiples empleados.
 * ⚠️ CRÍTICO: redondea POR EMPLEADO y luego suma (estándar PILA).
 */
export function calcularTotalConsolidado(
  empleados: Array<{ ibc: number }>,
  _concepto: string,
  porcentaje: number,
): number {
  return empleados.reduce((acc, emp) => acc + redondeoPILA(emp.ibc * porcentaje), 0);
}

/**
 * Calcula el total ARL consolidado para múltiples empleados.
 */
export function calcularTotalConsolidadoARL(
  empleados: Array<{ ibc: number }>,
  nivelRiesgo: NivelRiesgoARLP = 1,
): number {
  return calcularTotalConsolidado(empleados, 'ARL', TARIFAS_ARL_PILA[nivelRiesgo]);
}

/**
 * Calcula la planilla completa de un **empleador** con múltiples empleados
 * usando el API PILA normalizado.
 *
 * Verificado contra ASOPAGOS 36189234 — Personería Municipal de Albán
 * (2 empleados, entidad pública) → total $3,192,000 ✅
 */
export function calcularTotalPlanillaEmpleador(
  empleados: Array<{ id: number; ibc: number }>,
  config: ConfiguracionPlanilla,
): ResultadoPlanillaEmpleador {
  const { tipoEntidad = 'PUBLICA', nivelRiesgoARL } = config;
  const esPublica = tipoEntidad === 'PUBLICA' || tipoEntidad === 'EICE';
  const senaPct = esPublica ? POROS.SENA_PUBLICO : POROS.SENA_PRIVADO;

  const salud = calcularTotalConsolidado(empleados, 'SALUD', POROS.SALUD);
  const pension = calcularTotalConsolidado(empleados, 'PENSION', POROS.PENSION);
  const arl = calcularTotalConsolidadoARL(empleados, nivelRiesgoARL);
  const ccf = calcularTotalConsolidado(empleados, 'CCF', POROS.CCF);
  const sena = calcularTotalConsolidado(empleados, 'SENA', senaPct);
  const icbf = calcularTotalConsolidado(empleados, 'ICBF', POROS.ICBF);
  const esap = esPublica ? calcularTotalConsolidado(empleados, 'ESAP', POROS.ESAP) : undefined;
  const minedu = esPublica ? calcularTotalConsolidado(empleados, 'MINEDU', POROS.MINEDU) : undefined;

  const total = salud + pension + arl + ccf + sena + icbf + (esap ?? 0) + (minedu ?? 0);

  const detallesPorEmpleado: DetalleEmpleadoPILA[] = empleados.map((emp) => ({
    empleadoId: emp.id,
    ibc: emp.ibc,
    salud: redondeoPILA(emp.ibc * POROS.SALUD),
    pension: redondeoPILA(emp.ibc * POROS.PENSION),
    arl: redondeoPILA(emp.ibc * TARIFAS_ARL_PILA[nivelRiesgoARL]),
    ccf: redondeoPILA(emp.ibc * POROS.CCF),
    parafiscales: {
      sena: redondeoPILA(emp.ibc * senaPct),
      icbf: redondeoPILA(emp.ibc * POROS.ICBF),
      ...(esPublica
        ? {
            esap: redondeoPILA(emp.ibc * POROS.ESAP),
            minedu: redondeoPILA(emp.ibc * POROS.MINEDU),
          }
        : {}),
    },
  }));

  return {
    empleados: empleados.length,
    ibcTotal: empleados.reduce((s, e) => s + e.ibc, 0),
    salud,
    pension,
    arl,
    ccf,
    sena,
    icbf,
    ...(esap !== undefined ? { esap } : {}),
    ...(minedu !== undefined ? { minedu } : {}),
    total,
    detallesPorEmpleado,
  };
}

// ─────────────────────────────────────────────────────────────────────────────

/**
 * Compara los cálculos propios con los valores de referencia de ASOPAGOS.
 * Retorna las diferencias y si los cálculos coinciden exactamente.
 */
export function compararConAsopagos(
  empleados: Array<{ ibc: number; nivelRiesgoARL?: NivelRiesgoARL }>,
  config: ConfigLiquidacion,
  referenciaAsopagos: Partial<TotalesConsolidados>,
): ComparacionAsopagos {
  const calculado = calcularTotalesConsolidados(empleados, config);
  const diferencias: ComparacionAsopagos['diferencias'] = {};

  (Object.keys(referenciaAsopagos) as Array<keyof TotalesConsolidados>).forEach((concepto) => {
    const valorAsopagos = referenciaAsopagos[concepto] ?? 0;
    const valorCalculado = calculado[concepto];
    if (valorCalculado !== valorAsopagos) {
      diferencias[concepto] = {
        calculado: valorCalculado,
        asopagos: valorAsopagos,
        diferencia: valorCalculado - valorAsopagos,
      };
    }
  });

  return {
    calculado,
    referenciaAsopagos,
    diferencias,
    coincide: Object.keys(diferencias).length === 0,
  };
}
