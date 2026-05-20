/**
 * Tests unitarios de comparación: Módulo Nómina vs ASOPAGOS
 *
 * Caso real: Planilla No. 36189234 - Enero 2026
 * Entidad: PERSONERÍA MUNICIPAL DE ALBÁN (NIT: 814002965)
 *
 * Verifica que los cálculos del módulo coinciden EXACTAMENTE con los
 * valores publicados por ASOPAGOS en la planilla PILA.
 */

import { describe, test, expect, beforeAll } from 'vitest';
import {
  calcularAporteSalud,
  calcularAportePension,
  calcularAporteARL,
  calcularAporteCCF,
  calcularAporteSaludConsolidado,
  calcularAportePensionConsolidado,
  calcularAporteARLConsolidado,
  calcularAporteCCFConsolidado,
  calcularParafiscales,
  calcularTotalPlanilla,
  calcularTotalesConsolidados,
  compararConAsopagos,
} from '../../services/calculoAportesService';
import casoAsopagos from '../fixtures/caso_asopagos_febrero_2026.json';

// ─────────────────────────────────────────────
// Datos de prueba (caso real ASOPAGOS Feb 2026)
// ─────────────────────────────────────────────

const empleado1 = {
  id: 1,
  nombre: 'Personero Municipal',
  salario: 6180465,
  ibc: 6180465,   // Subsidio alimentación = 0, IBC = salario completo
  nivelRiesgoARL: 1 as const,
};

const empleado2 = {
  id: 2,
  nombre: 'Auxiliar Administrativo',
  salario: 2212196,
  subsidioAlimentacion: 98931, // NO es factor salarial
  ibc: 2212196,                // Subsidio NO incluido en IBC
  nivelRiesgoARL: 1 as const,
};

const empleados = [empleado1, empleado2];

const CONFIG_ENTIDAD_PUBLICA = {
  esEntidadPublica: true,
  nivelRiesgoARL: 1 as const,
};

// Referencia ASOPAGOS para comparación final
const REFERENCIA_ASOPAGOS = {
  salud: casoAsopagos.resultados_asopagos.salud.total,
  pension: casoAsopagos.resultados_asopagos.pension.total,
  arl: casoAsopagos.resultados_asopagos.arl.total,
  ccf: casoAsopagos.resultados_asopagos.ccf.total,
  sena: casoAsopagos.resultados_asopagos.parafiscales.sena,
  icbf: casoAsopagos.resultados_asopagos.parafiscales.icbf,
  esap: casoAsopagos.resultados_asopagos.parafiscales.esap,
  minedu: casoAsopagos.resultados_asopagos.parafiscales.minedu,
  total: casoAsopagos.resultados_asopagos.total_planilla,
};

// ─────────────────────────────────────────────
// Tests
// ─────────────────────────────────────────────

describe('🟦 Salud (12.5%) — Comparación ASOPAGOS', () => {

  describe('Empleado 1 — Emssanar (IBC: $6,180,465)', () => {
    test('total redondeado: $772,600', () => {
      expect(calcularAporteSalud(empleado1.ibc).valorTotalRedondeado).toBe(772600);
    });
    test('empleado (4%) derivado: $247,300', () => {
      expect(calcularAporteSalud(empleado1.ibc).valorEmpleado).toBe(247300);
    });
    test('empleador (8.5%) derivado de total - empleado: $525,300', () => {
      expect(calcularAporteSalud(empleado1.ibc).valorEmpleador).toBe(525300);
    });
    test('componentes suman al total: $247,300 + $525,300 = $772,600', () => {
      const salud = calcularAporteSalud(empleado1.ibc);
      expect(salud.valorEmpleado + salud.valorEmpleador).toBe(salud.valorTotalRedondeado);
    });
  });

  describe('Empleado 2 — Nueva EPS (IBC: $2,212,196)', () => {
    test('total redondeado: $276,600', () => {
      expect(calcularAporteSalud(empleado2.ibc).valorTotalRedondeado).toBe(276600);
    });
    test('empleado (4%): $88,500', () => {
      expect(calcularAporteSalud(empleado2.ibc).valorEmpleado).toBe(88500);
    });
    test('empleador: $188,100', () => {
      expect(calcularAporteSalud(empleado2.ibc).valorEmpleador).toBe(188100);
    });
  });

  test('TOTAL SALUD consolidado: $1,049,200', () => {
    expect(calcularAporteSaludConsolidado(empleados)).toBe(1049200);
  });
});

describe('🟩 Pensión (16%) — Comparación ASOPAGOS', () => {

  describe('Empleado 1 — Porvenir (IBC: $6,180,465)', () => {
    test('total redondeado: $988,900', () => {
      expect(calcularAportePension(empleado1.ibc).valorTotalRedondeado).toBe(988900);
    });
    test('empleador (12%) redondeado: $741,700', () => {
      expect(calcularAportePension(empleado1.ibc).valorEmpleador).toBe(741700);
    });
    test('empleado (4%) derivado: $247,200', () => {
      expect(calcularAportePension(empleado1.ibc).valorEmpleado).toBe(247200);
    });
    test('componentes suman al total: $741,700 + $247,200 = $988,900', () => {
      const pension = calcularAportePension(empleado1.ibc);
      expect(pension.valorEmpleado + pension.valorEmpleador).toBe(pension.valorTotalRedondeado);
    });
  });

  describe('Empleado 2 — Colpensiones (IBC: $2,212,196)', () => {
    test('total redondeado: $354,000', () => {
      expect(calcularAportePension(empleado2.ibc).valorTotalRedondeado).toBe(354000);
    });
    test('empleador (12%): $265,500', () => {
      expect(calcularAportePension(empleado2.ibc).valorEmpleador).toBe(265500);
    });
    test('empleado (4%) derivado: $88,500', () => {
      expect(calcularAportePension(empleado2.ibc).valorEmpleado).toBe(88500);
    });
  });

  test('TOTAL PENSIÓN consolidado: $1,342,900', () => {
    expect(calcularAportePensionConsolidado(empleados)).toBe(1342900);
  });
});

describe('🟧 ARL — Riesgo I (0.522%) — Comparación ASOPAGOS', () => {
  test('Empleado 1 → Positiva: $32,300', () => {
    expect(calcularAporteARL(empleado1.ibc, 1)).toBe(32300);
  });
  test('Empleado 2 → Positiva: $11,600', () => {
    expect(calcularAporteARL(empleado2.ibc, 1)).toBe(11600);
  });
  test('TOTAL ARL consolidado: $43,900', () => {
    expect(calcularAporteARLConsolidado(empleados, 1)).toBe(43900);
  });
});

describe('🟨 CCF (4%) — Comparación ASOPAGOS', () => {
  test('Empleado 1 → CCF Nariño: $247,300', () => {
    expect(calcularAporteCCF(empleado1.ibc)).toBe(247300);
  });
  test('Empleado 2 → CCF Nariño: $88,500', () => {
    expect(calcularAporteCCF(empleado2.ibc)).toBe(88500);
  });
  test('TOTAL CCF consolidado: $335,800', () => {
    expect(calcularAporteCCFConsolidado(empleados)).toBe(335800);
  });
});

describe('🟪 Parafiscales — Entidad Pública — Comparación ASOPAGOS', () => {

  test('SENA 0.5% → $42,100', () => {
    expect(calcularParafiscales(empleados, 'SENA', true)).toBe(42100);
  });

  test('ICBF 3.0% → $251,900', () => {
    expect(calcularParafiscales(empleados, 'ICBF', true)).toBe(251900);
  });

  test('ESAP 0.5% (solo entidad pública) → $42,100', () => {
    expect(calcularParafiscales(empleados, 'ESAP', true)).toBe(42100);
  });

  test('MINEDU 1.0% (solo entidad pública) → $84,100', () => {
    expect(calcularParafiscales(empleados, 'MINEDU', true)).toBe(84100);
  });

  test('ESAP retorna 0 para entidad privada', () => {
    expect(calcularParafiscales(empleados, 'ESAP', false)).toBe(0);
  });

  test('MINEDU retorna 0 para entidad privada', () => {
    expect(calcularParafiscales(empleados, 'MINEDU', false)).toBe(0);
  });

  test('SENA privada aplica 2% en lugar de 0.5%', () => {
    const senaPub = calcularParafiscales(empleados, 'SENA', true);
    const senaPriv = calcularParafiscales(empleados, 'SENA', false);
    expect(senaPriv).toBeGreaterThan(senaPub); // 2% > 0.5%
  });
});

describe('💳 Subsidio de alimentación — No es factor salarial', () => {
  test('el IBC del empleado 2 NO incluye el subsidio de $98,931', () => {
    expect(empleado2.ibc).toBe(empleado2.salario);
    expect(empleado2.ibc).not.toBe(empleado2.salario + empleado2.subsidioAlimentacion);
  });

  test('incluir el subsidio en el IBC daría un resultado diferente', () => {
    const ibcIncorrecto = empleado2.salario + empleado2.subsidioAlimentacion;
    const calcCorrecto = calcularAporteSalud(empleado2.ibc).valorTotalRedondeado;
    const calcIncorrecto = calcularAporteSalud(ibcIncorrecto).valorTotalRedondeado;
    expect(calcCorrecto).toBe(276600);
    expect(calcIncorrecto).not.toBe(276600); // Sería un valor mayor incorrecto
  });
});

describe('📊 TOTAL PLANILLA — Comparación ASOPAGOS', () => {

  test('Total planilla = $3,192,000', () => {
    expect(
      calcularTotalPlanilla(empleados, CONFIG_ENTIDAD_PUBLICA)
    ).toBe(3192000);
  });

  test('Desglose de totales coincide con ASOPAGOS', () => {
    const totales = calcularTotalesConsolidados(empleados, CONFIG_ENTIDAD_PUBLICA);

    expect(totales.salud).toBe(1049200);
    expect(totales.pension).toBe(1342900);
    expect(totales.arl).toBe(43900);
    expect(totales.ccf).toBe(335800);
    expect(totales.sena).toBe(42100);
    expect(totales.icbf).toBe(251900);
    expect(totales.esap).toBe(42100);
    expect(totales.minedu).toBe(84100);
    expect(totales.total).toBe(3192000);
  });

  test('compararConAsopagos: diferencia $0 en todos los conceptos', () => {
    const comparacion = compararConAsopagos(
      empleados,
      CONFIG_ENTIDAD_PUBLICA,
      REFERENCIA_ASOPAGOS,
    );

    expect(comparacion.coincide).toBe(true);
    expect(Object.keys(comparacion.diferencias)).toHaveLength(0);
    expect(comparacion.calculado.total).toBe(REFERENCIA_ASOPAGOS.total);
  });

  test('Fixture JSON cargado correctamente', () => {
    expect(casoAsopagos.resultados_asopagos.total_planilla).toBe(3192000);
    expect(casoAsopagos.entidad.nit).toBe('814002965');
    expect(casoAsopagos.empleados).toHaveLength(2);
  });
});
