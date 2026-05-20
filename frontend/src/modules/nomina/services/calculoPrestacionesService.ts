/**
 * Servicio de Cálculo de Prestaciones Sociales — Sector Público Colombiano
 *
 * Réplica frontend pura del motor de doceavas en cascada de:
 *   backend/apps/nomina/domain/calculos_prestaciones.py
 *
 * Normativa:
 *   - Decreto Ley 1045/1978 (prestaciones sector público)
 *   - Decreto 330/2018 (bonificación recreación)
 *   - Decreto 473/2022 (bonificación servicios)
 *   - Ley 50/1990 (intereses cesantías 12% anual)
 *
 * Orden de cascada (cada doceava alimenta la siguiente):
 *   1. Bonificación Servicios → doceava_bonificacion
 *   2. Prima Servicios (incluye 1/12 Bonif) → doceava_prima_servicios
 *   3. Prima Vacaciones (incluye 1/12 Bonif + 1/12 Prima Serv) → doceava_prima_vacaciones
 *   4. Prima Navidad (incluye 1/12 Bonif + 1/12 Prima Serv + 1/12 Prima Vac) → doceava_prima_navidad
 *   5. Cesantías (incluye TODAS las doceavas)
 *   6. Intereses Cesantías (12% anual sobre cesantías)
 *   7. Bonificación Recreación (2 días/año — misma base que prima vacaciones)
 */

// ── Tipos ────────────────────────────────────────────────────────────────────

export interface ParametrosLegales {
  smlmv: number
  auxilioTransporte: number
  subsidioAlimentacion: number
  auxilioConectividad: number
  umbralBonificacionServicios: number
  porcentajeBonificacionBajo: number   // 0.50
  porcentajeBonificacionAlto: number   // 0.35
}

export interface DatosEmpleadoPrestaciones {
  salarioBase: number
  tieneSubsidioTransporte: boolean
  tieneSubsidioAlimentacion: boolean
  tieneAuxilioConectividad: boolean
  esSalarioIntegral: boolean
}

export interface DoceavasResult {
  doceava_bonificacion: number
  doceava_prima_servicios: number
  doceava_prima_vacaciones: number
  doceava_prima_navidad: number
  factorBonificacion: number
  esNivelAlto: boolean
}

export interface PrestacionesEmpleado {
  // Valores ANUALES (360 días, proporcional completo)
  bonificacionServicios: number
  primaServicios: number
  primaVacaciones: number
  primaNavidad: number
  cesantias: number
  interesesCesantias: number
  bonificacionRecreacion: number
  vacaciones: number
  totalAnual: number
  // Provisión MENSUAL (anual / 12)
  provisionMensual: number
  // Doceavas calculadas (para trazabilidad)
  doceavas: DoceavasResult
  // Bases usadas
  baseAuxilioTransporte: number
  baseSubsidioAlimentacion: number
}

export interface TotalesPrestaciones {
  bonificacionServicios: number
  primaServicios: number
  primaVacaciones: number
  primaNavidad: number
  cesantias: number
  interesesCesantias: number
  bonificacionRecreacion: number
  vacaciones: number
  totalAnual: number
  provisionMensual: number
}

// ── Constantes ───────────────────────────────────────────────────────────────

const DIAS_ANIO = 360
const DIAS_MES = 30
const TASA_INTERESES_CESANTIAS = 0.12
const DIAS_VACACIONES_ANUAL = 15
const TOPE_AUXILIO_TRANSPORTE_SMLMV = 2

// ── Redondeo ─────────────────────────────────────────────────────────────────

function redondearAl100(valor: number): number {
  return Math.round(valor / 100) * 100
}

// ── Motor de doceavas en cascada ─────────────────────────────────────────────

/**
 * Calcula las doceavas de prestaciones con efecto cascada.
 * Réplica exacta de `calcular_doceavas_prestaciones()` del backend.
 */
export function calcularDoceavas(
  salarioBase: number,
  auxilioTransporte: number,
  parametros: ParametrosLegales,
): DoceavasResult {
  const otrosFactores = 0 // Simplificado: sin gastos representación ni prima técnica por ahora

  // Determinar nivel de bonificación
  const baseBonificacionCheck = salarioBase + otrosFactores
  const esNivelAlto = parametros.umbralBonificacionServicios > 0
    ? baseBonificacionCheck > parametros.umbralBonificacionServicios
    : parametros.smlmv > 0 && baseBonificacionCheck > parametros.smlmv * 2

  const factorBonificacion = esNivelAlto
    ? parametros.porcentajeBonificacionAlto
    : parametros.porcentajeBonificacionBajo

  // 1. BONIFICACIÓN SERVICIOS (Decreto 473/2022)
  const baseBonificacion = salarioBase + otrosFactores
  const bonificacionAnual = baseBonificacion * factorBonificacion
  const doceava_bonificacion = bonificacionAnual / 12

  // 2. PRIMA DE SERVICIOS (15 días/año) — incluye 1/12 bonif
  const basePrimaServicios = salarioBase + auxilioTransporte + otrosFactores + doceava_bonificacion
  const primaServiciosAnual = (basePrimaServicios * 15) / 30
  const doceava_prima_servicios = primaServiciosAnual / 12

  // 3. PRIMA DE VACACIONES (15 días/año) — incluye 1/12 bonif + 1/12 prima serv
  const basePrimaVacaciones = salarioBase + auxilioTransporte + doceava_bonificacion + doceava_prima_servicios
  const primaVacacionesAnual = (basePrimaVacaciones * 15) / 30
  const doceava_prima_vacaciones = primaVacacionesAnual / 12

  // 4. PRIMA DE NAVIDAD (30 días/año = 1 mes) — incluye todas las doceavas anteriores
  const basePrimaNavidad = salarioBase + auxilioTransporte + otrosFactores +
    doceava_bonificacion + doceava_prima_servicios + doceava_prima_vacaciones
  const doceava_prima_navidad = basePrimaNavidad / 12

  return {
    doceava_bonificacion,
    doceava_prima_servicios,
    doceava_prima_vacaciones,
    doceava_prima_navidad,
    factorBonificacion,
    esNivelAlto,
  }
}

// ── Cálculo completo por empleado ────────────────────────────────────────────

/**
 * Calcula todas las prestaciones sociales de un empleado para un año completo.
 * Retorna valores anuales y provisión mensual.
 */
export function calcularPrestacionesEmpleado(
  empleado: DatosEmpleadoPrestaciones,
  parametros: ParametrosLegales,
): PrestacionesEmpleado {
  // Salario integral NO tiene derecho a prestaciones (ya están incluidas)
  if (empleado.esSalarioIntegral) {
    return {
      bonificacionServicios: 0,
      primaServicios: 0,
      primaVacaciones: 0,
      primaNavidad: 0,
      cesantias: 0,
      interesesCesantias: 0,
      bonificacionRecreacion: 0,
      vacaciones: 0,
      totalAnual: 0,
      provisionMensual: 0,
      doceavas: {
        doceava_bonificacion: 0,
        doceava_prima_servicios: 0,
        doceava_prima_vacaciones: 0,
        doceava_prima_navidad: 0,
        factorBonificacion: 0,
        esNivelAlto: false,
      },
      baseAuxilioTransporte: 0,
      baseSubsidioAlimentacion: 0,
    }
  }

  const salario = empleado.salarioBase

  // Determinar auxilio de transporte
  // Conectividad reemplaza transporte si el empleado tiene ambos
  let baseAuxilioTransporte = 0
  if (empleado.tieneAuxilioConectividad) {
    baseAuxilioTransporte = parametros.auxilioConectividad
  } else if (empleado.tieneSubsidioTransporte && salario <= parametros.smlmv * TOPE_AUXILIO_TRANSPORTE_SMLMV) {
    baseAuxilioTransporte = parametros.auxilioTransporte
  }

  // Subsidio alimentación
  const baseSubsidioAlimentacion = empleado.tieneSubsidioAlimentacion
    ? parametros.subsidioAlimentacion
    : 0

  // Auxilio transporte + subsidio alimentación para la base
  const auxTransporteYAlim = baseAuxilioTransporte + baseSubsidioAlimentacion

  // Calcular doceavas en cascada
  const doceavas = calcularDoceavas(salario, auxTransporteYAlim, parametros)

  const diasAnio = DIAS_ANIO // 360 días (año completo)

  // 1. BONIFICACIÓN SERVICIOS (proporcional anual)
  const baseBonif = salario // + otrosFactores (0 por ahora)
  const bonificacionServicios = redondearAl100(
    (baseBonif * doceavas.factorBonificacion * diasAnio) / DIAS_ANIO,
  )

  // 2. PRIMA DE SERVICIOS (15 días/año)
  const basePrimaServ = salario + auxTransporteYAlim + doceavas.doceava_bonificacion
  const primaServicios = redondearAl100(
    (basePrimaServ * diasAnio * 15) / (DIAS_ANIO * DIAS_MES),
  )

  // 3. PRIMA DE VACACIONES (15 días/año)
  const basePrimaVac = salario + auxTransporteYAlim + doceavas.doceava_bonificacion + doceavas.doceava_prima_servicios
  const primaVacaciones = redondearAl100(
    (basePrimaVac * diasAnio * 15) / (DIAS_ANIO * DIAS_MES),
  )

  // 4. PRIMA DE NAVIDAD (30 días/año = 1 mes)
  const basePrimaNav = salario + auxTransporteYAlim +
    doceavas.doceava_bonificacion + doceavas.doceava_prima_servicios + doceavas.doceava_prima_vacaciones
  const primaNavidad = redondearAl100(
    (basePrimaNav * diasAnio) / DIAS_ANIO,
  )

  // 5. CESANTÍAS (incluye TODAS las doceavas)
  const baseCesantias = salario + auxTransporteYAlim +
    doceavas.doceava_bonificacion + doceavas.doceava_prima_servicios +
    doceavas.doceava_prima_vacaciones + doceavas.doceava_prima_navidad
  const cesantias = redondearAl100(
    (baseCesantias * diasAnio) / DIAS_ANIO,
  )

  // 6. INTERESES CESANTÍAS (12% anual sobre cesantías)
  const interesesCesantias = redondearAl100(
    (cesantias * diasAnio * TASA_INTERESES_CESANTIAS) / DIAS_ANIO,
  )

  // 7. BONIFICACIÓN RECREACIÓN (2 días/año — misma base que prima vacaciones)
  const bonificacionRecreacion = redondearAl100(
    (basePrimaVac * diasAnio * 2) / (DIAS_ANIO * DIAS_MES),
  )

  // 8. VACACIONES (15 días hábiles por año — solo salario base, SIN auxilios)
  const vacaciones = redondearAl100(
    (salario * DIAS_VACACIONES_ANUAL) / DIAS_MES,
  )

  const totalAnual = bonificacionServicios + primaServicios + primaVacaciones +
    primaNavidad + cesantias + interesesCesantias + bonificacionRecreacion + vacaciones

  const provisionMensual = Math.round(totalAnual / 12)

  return {
    bonificacionServicios,
    primaServicios,
    primaVacaciones,
    primaNavidad,
    cesantias,
    interesesCesantias,
    bonificacionRecreacion,
    vacaciones,
    totalAnual,
    provisionMensual,
    doceavas,
    baseAuxilioTransporte,
    baseSubsidioAlimentacion,
  }
}

// ── Consolidado ──────────────────────────────────────────────────────────────

/**
 * Calcula los totales consolidados de prestaciones para múltiples empleados.
 */
export function calcularTotalesPrestaciones(
  empleados: DatosEmpleadoPrestaciones[],
  parametros: ParametrosLegales,
): TotalesPrestaciones {
  const ZERO: TotalesPrestaciones = {
    bonificacionServicios: 0,
    primaServicios: 0,
    primaVacaciones: 0,
    primaNavidad: 0,
    cesantias: 0,
    interesesCesantias: 0,
    bonificacionRecreacion: 0,
    vacaciones: 0,
    totalAnual: 0,
    provisionMensual: 0,
  }

  return empleados.reduce((acc, emp) => {
    const p = calcularPrestacionesEmpleado(emp, parametros)
    return {
      bonificacionServicios: acc.bonificacionServicios + p.bonificacionServicios,
      primaServicios: acc.primaServicios + p.primaServicios,
      primaVacaciones: acc.primaVacaciones + p.primaVacaciones,
      primaNavidad: acc.primaNavidad + p.primaNavidad,
      cesantias: acc.cesantias + p.cesantias,
      interesesCesantias: acc.interesesCesantias + p.interesesCesantias,
      bonificacionRecreacion: acc.bonificacionRecreacion + p.bonificacionRecreacion,
      vacaciones: acc.vacaciones + p.vacaciones,
      totalAnual: acc.totalAnual + p.totalAnual,
      provisionMensual: acc.provisionMensual + p.provisionMensual,
    }
  }, ZERO)
}