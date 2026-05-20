/**
 * Tests: redondeoPILA - Algoritmo estándar nacional PILA
 *
 * Verificado contra plataformas reales:
 *   - ASOPAGOS (Planilla 36189234 — Personería Municipal de Albán)
 *   - SOI Bancolombia (Planillas 6001565516 y 6001578901)
 */

import { describe, test, expect } from 'vitest';
import { redondeoPILA, calcularAporteRedondeadoPILA } from '../../utils/redondeoPILA';

describe('redondeoPILA — Algoritmo estándar nacional', () => {

  describe('Casos básicos', () => {
    test('redondea hacia arriba al múltiplo de 100 siguiente', () => {
      expect(redondeoPILA(12006)).toBe(12100);
      expect(redondeoPILA(50001)).toBe(50100);
      expect(redondeoPILA(99)).toBe(100);
      expect(redondeoPILA(101)).toBe(200);
    });

    test('no modifica valores que ya son múltiplos de 100', () => {
      expect(redondeoPILA(287500)).toBe(287500);
      expect(redondeoPILA(368000)).toBe(368000);
      expect(redondeoPILA(100)).toBe(100);
      expect(redondeoPILA(1000)).toBe(1000);
    });

    test('maneja el valor cero', () => {
      expect(redondeoPILA(0)).toBe(0);
    });
  });

  describe('Casos reales SOI — Independiente Eduardo (IBC ,300,000)', () => {
    const IBC = 2_300_000;

    test('Pensión 16% → ,000 (múltiplo exacto, sin cambio)', () => {
      // 2,300,000 × 0.16 = 368,000.00 ← ya es múltiplo de 100
      expect(redondeoPILA(IBC * 0.16)).toBe(368_000);
    });

    test('Salud 12.5% → ,500 (múltiplo exacto, sin cambio)', () => {
      // 2,300,000 × 0.125 = 287,500.00 ← ya es múltiplo de 100
      expect(redondeoPILA(IBC * 0.125)).toBe(287_500);
    });

    test('ARL 0.522% → ,100 (bruto ,006 → redondea)', () => {
      // 2,300,000 × 0.00522 = 12,006.00 → ceil → 12,100
      expect(redondeoPILA(IBC * 0.00522)).toBe(12_100);
    });
  });

  describe('Casos reales SOI — Independiente Vilma (IBC ,750,905)', () => {
    const IBC = 1_750_905;

    test('Pensión 16% → ,200 (bruto ,144.80)', () => {
      expect(redondeoPILA(IBC * 0.16)).toBe(280_200);
    });

    test('Salud 12.5% → ,900 (bruto ,863.125)', () => {
      expect(redondeoPILA(IBC * 0.125)).toBe(218_900);
    });

    test('ARL 0.522% → ,200 (bruto ,139.72)', () => {
      expect(redondeoPILA(IBC * 0.00522)).toBe(9_200);
    });
  });

  describe('Casos reales ASOPAGOS — Empleados Personería Albán', () => {
    const IBC_EMP1 = 6_180_465;
    const IBC_EMP2 = 2_212_196;

    test('Empleado 1 — Salud 12.5% → ,600 (bruto ,558.125)', () => {
      expect(redondeoPILA(IBC_EMP1 * 0.125)).toBe(772_600);
    });

    test('Empleado 1 — Pensión 16% → ,900 (bruto ,874.40)', () => {
      expect(redondeoPILA(IBC_EMP1 * 0.16)).toBe(988_900);
    });

    test('Empleado 1 — ARL 0.522% → ,300 (bruto ,262.03)', () => {
      expect(redondeoPILA(IBC_EMP1 * 0.00522)).toBe(32_300);
    });

    test('Empleado 2 — Salud 12.5% → ,600 (bruto ,524.50)', () => {
      expect(redondeoPILA(IBC_EMP2 * 0.125)).toBe(276_600);
    });

    test('Empleado 2 — Pensión 16% → ,000 (bruto ,951.36)', () => {
      expect(redondeoPILA(IBC_EMP2 * 0.16)).toBe(354_000);
    });

    test('Empleado 2 — ARL 0.522% → ,600 (bruto ,547.66)', () => {
      expect(redondeoPILA(IBC_EMP2 * 0.00522)).toBe(11_600);
    });
  });

  describe('calcularAporteRedondeadoPILA — función de conveniencia', () => {
    test('produce el mismo resultado que redondeoPILA(ibc * pct)', () => {
      expect(calcularAporteRedondeadoPILA(2_300_000, 0.00522)).toBe(redondeoPILA(2_300_000 * 0.00522));
      expect(calcularAporteRedondeadoPILA(1_750_905, 0.16)).toBe(redondeoPILA(1_750_905 * 0.16));
    });
  });
});
