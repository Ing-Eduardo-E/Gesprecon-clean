/**
 * Tests: Cálculos PILA — Comparación con plataformas reales
 *
 * Casos verificados manualmente:
 *   - SOI 6001565516   : Eduardo Enriquez  (independiente, IBC ,300,000)
 *   - SOI 6001578901   : Vilma Guerrero    (independiente, IBC ,750,905)
 *   - ASOPAGOS 36189234: Personería Albán  (empleador público, 2 empleados)
 *
 * El algoritmo es idéntico en ASOPAGOS y SOI:
 *   redondeoPILA(ibc × tasa) = ceil(ibc × tasa / 100) × 100
 *   Se aplica POR cotizante/empleado, luego se suman los valores redondeados.
 */

import { describe, test, expect } from 'vitest';
import {
  calcularTotalPlanillaIndependiente,
  calcularTotalConsolidado,
  calcularTotalConsolidadoARL,
  calcularTotalPlanillaEmpleador,
} from '../../services/calculoAportesService';

// ─── Datos de los casos ───────────────────────────────────────────────────────

const EDUARDO = { ibc: 2_300_000 } as const;
const VILMA   = { ibc: 1_750_905 } as const;

const EMPLEADOS_PERSONERIA = [
  { id: 1, ibc: 6_180_465 },
  { id: 2, ibc: 2_212_196 },
] as const;

// ─── CASO SOI: Independiente Eduardo ─────────────────────────────────────────

describe('CASO SOI 6001565516 — Eduardo Enriquez (IBC ,300,000)', () => {
  let resultado: ReturnType<typeof calcularTotalPlanillaIndependiente>;

  test('calcula los tres aportes y el total correctamente', () => {
    resultado = calcularTotalPlanillaIndependiente(EDUARDO.ibc, { nivelRiesgoARL: 1 });

    expect(resultado.pension).toBe(368_000);   // 2,300,000 × 16% → exacto
    expect(resultado.salud).toBe(287_500);     // 2,300,000 × 12.5% → exacto
    expect(resultado.arl).toBe(12_100);        // 2,300,000 × 0.522% = 12,006 → 12,100
    expect(resultado.total).toBe(667_600);     // SOI ✅
  });

  test('devuelve los valores brutos correctos', () => {
    const r = calcularTotalPlanillaIndependiente(EDUARDO.ibc, { nivelRiesgoARL: 1 });
    expect(r.detalles.pensionBruto).toBeCloseTo(368_000, 2);
    expect(r.detalles.saludBruto).toBeCloseTo(287_500, 2);
    expect(r.detalles.arlBruto).toBeCloseTo(12_006, 2);
  });

  test('sin ARL el total es pension + salud', () => {
    const r = calcularTotalPlanillaIndependiente(EDUARDO.ibc, { incluyeARL: false });
    expect(r.arl).toBe(0);
    expect(r.total).toBe(r.pension + r.salud);
  });
});

// ─── CASO SOI: Independiente Vilma ───────────────────────────────────────────

describe('CASO SOI 6001578901 — Vilma Guerrero (IBC ,750,905)', () => {

  test('calcula los tres aportes y el total correctamente', () => {
    const r = calcularTotalPlanillaIndependiente(VILMA.ibc, { nivelRiesgoARL: 1 });

    expect(r.pension).toBe(280_200);   // 1,750,905 × 16%    = 280,144.80 → 280,200
    expect(r.salud).toBe(218_900);    // 1,750,905 × 12.5%   = 218,863.12 → 218,900
    expect(r.arl).toBe(9_200);        // 1,750,905 × 0.522%  = 9,139.72  → 9,200
    expect(r.total).toBe(508_300);    // SOI (sin mora) ✅
  });

  test('el total NO incluye la mora de  que muestra SOI', () => {
    // SOI muestra ,800 = ,300 de aportes +  de mora
    const r = calcularTotalPlanillaIndependiente(VILMA.ibc, { nivelRiesgoARL: 1 });
    expect(r.total).toBe(508_300);
    expect(r.total).not.toBe(508_800);
  });
});

// ─── CASO ASOPAGOS: Personería Municipal de Albán ────────────────────────────

describe('CASO ASOPAGOS 36189234 — Personería Municipal de Albán (2 empleados)', () => {

  const config = {
    tipoAportante: 'EMPLEADOR' as const,
    tipoEntidad: 'PUBLICA' as const,
    nivelRiesgoARL: 1 as const,
  };

  describe('Totales consolidados por concepto', () => {
    test('Total Salud 12.5% → ,049,200', () => {
      const total = calcularTotalConsolidado([...EMPLEADOS_PERSONERIA], 'SALUD', 0.125);
      // Emp1: 772,600 + Emp2: 276,600 = 1,049,200 (NO 1,049,100 que daría redondear el total)
      expect(total).toBe(1_049_200);
    });

    test('Total Pensión 16% → ,342,900', () => {
      const total = calcularTotalConsolidado([...EMPLEADOS_PERSONERIA], 'PENSION', 0.16);
      // Emp1: 988,900 + Emp2: 354,000 = 1,342,900
      expect(total).toBe(1_342_900);
    });

    test('Total ARL 0.522% → ,900', () => {
      const total = calcularTotalConsolidadoARL([...EMPLEADOS_PERSONERIA], 1);
      // Emp1: 32,300 + Emp2: 11,600 = 43,900
      expect(total).toBe(43_900);
    });

    test('Total CCF 4% → ,800', () => {
      const total = calcularTotalConsolidado([...EMPLEADOS_PERSONERIA], 'CCF', 0.04);
      // Emp1: 247,300 + Emp2: 88,500 = 335,800
      expect(total).toBe(335_800);
    });

    test('Total SENA 0.5% (entidad pública) → ,100', () => {
      const total = calcularTotalConsolidado([...EMPLEADOS_PERSONERIA], 'SENA', 0.005);
      // Emp1: 31,000 + Emp2: 11,100 = 42,100
      expect(total).toBe(42_100);
    });

    test('Total ICBF 3% → ,900', () => {
      const total = calcularTotalConsolidado([...EMPLEADOS_PERSONERIA], 'ICBF', 0.03);
      // Emp1: 185,500 + Emp2: 66,400 = 251,900
      expect(total).toBe(251_900);
    });

    test('Total ESAP 0.5% → ,100', () => {
      const total = calcularTotalConsolidado([...EMPLEADOS_PERSONERIA], 'ESAP', 0.005);
      // Emp1: 31,000 + Emp2: 11,100 = 42,100
      expect(total).toBe(42_100);
    });

    test('Total MINEDU 1% → ,100', () => {
      const total = calcularTotalConsolidado([...EMPLEADOS_PERSONERIA], 'MINEDU', 0.01);
      // Emp1: 61,900 + Emp2: 22,200 = 84,100
      expect(total).toBe(84_100);
    });
  });

  describe('API calcularTotalPlanillaEmpleador', () => {
    test('Total planilla completa → ,192,000', () => {
      const resultado = calcularTotalPlanillaEmpleador([...EMPLEADOS_PERSONERIA], config);
      expect(resultado.total).toBe(3_192_000); // ASOPAGOS ✅
    });

    test('todos los conceptos del resultado son correctos', () => {
      const r = calcularTotalPlanillaEmpleador([...EMPLEADOS_PERSONERIA], config);
      expect(r.salud).toBe(1_049_200);
      expect(r.pension).toBe(1_342_900);
      expect(r.arl).toBe(43_900);
      expect(r.ccf).toBe(335_800);
      expect(r.sena).toBe(42_100);
      expect(r.icbf).toBe(251_900);
      expect(r.esap).toBe(42_100);
      expect(r.minedu).toBe(84_100);
    });

    test('detalles del Empleado 1 son correctos', () => {
      const r = calcularTotalPlanillaEmpleador([...EMPLEADOS_PERSONERIA], config);
      const emp1 = r.detallesPorEmpleado[0];
      expect(emp1.salud).toBe(772_600);
      expect(emp1.pension).toBe(988_900);
      expect(emp1.arl).toBe(32_300);
      expect(emp1.ccf).toBe(247_300);
      expect(emp1.parafiscales.sena).toBe(31_000);
      expect(emp1.parafiscales.icbf).toBe(185_500);
      expect(emp1.parafiscales.esap).toBe(31_000);
      expect(emp1.parafiscales.minedu).toBe(61_900);
    });

    test('detalles del Empleado 2 son correctos', () => {
      const r = calcularTotalPlanillaEmpleador([...EMPLEADOS_PERSONERIA], config);
      const emp2 = r.detallesPorEmpleado[1];
      expect(emp2.salud).toBe(276_600);
      expect(emp2.pension).toBe(354_000);
      expect(emp2.arl).toBe(11_600);
      expect(emp2.ccf).toBe(88_500);
      expect(emp2.parafiscales.sena).toBe(11_100);
      expect(emp2.parafiscales.icbf).toBe(66_400);
      expect(emp2.parafiscales.esap).toBe(11_100);
      expect(emp2.parafiscales.minedu).toBe(22_200);
    });

    test('metadatos del resultado son correctos', () => {
      const r = calcularTotalPlanillaEmpleador([...EMPLEADOS_PERSONERIA], config);
      expect(r.empleados).toBe(2);
      expect(r.ibcTotal).toBe(6_180_465 + 2_212_196);
    });
  });

  describe('Prueba crítica: redondeo POR EMPLEADO vs redondeo del total', () => {
    test('salud: redondear por empleado da ,049,200 (NO ,049,100)', () => {
      // Brutos: Emp1 = 772,558.125 → 772,600 | Emp2 = 276,524.50 → 276,600
      // Suma redondeados  = 1,049,200
      // Suma brutos primero = 1,049,082.625 → ceil → 1,049,100 ← INCORRECTO
      const correcto = calcularTotalConsolidado([...EMPLEADOS_PERSONERIA], 'SALUD', 0.125);
      expect(correcto).toBe(1_049_200);
      expect(correcto).not.toBe(1_049_100);
    });
  });
});
