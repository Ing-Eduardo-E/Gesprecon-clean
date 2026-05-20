/**
 * Tests unitarios: Función de redondeo ASOPAGOS
 * Verifica el algoritmo ceil(valor/100)*100
 */

import { describe, test, expect } from 'vitest';
import { redondeoAsopagos, calcularAporteRedondeado } from '../../utils/redondeo';

describe('redondeoAsopagos', () => {
  describe('casos básicos de redondeo hacia arriba', () => {
    test('redondea 50120 → 50200', () => {
      expect(redondeoAsopagos(50120)).toBe(50200);
    });
    test('valor exactamente múltiplo de 100 no cambia', () => {
      expect(redondeoAsopagos(50100)).toBe(50100);
    });
    test('redondea 50001 → 50100', () => {
      expect(redondeoAsopagos(50001)).toBe(50100);
    });
    test('valor exactamente 50000 no cambia', () => {
      expect(redondeoAsopagos(50000)).toBe(50000);
    });
  });

  describe('casos con decimales del caso real ASOPAGOS Feb 2026', () => {
    test('salud emp2: 276524.50 → 276600', () => {
      expect(redondeoAsopagos(276524.50)).toBe(276600);
    });
    test('salud emp1: 772558.125 → 772600', () => {
      expect(redondeoAsopagos(772558.125)).toBe(772600);
    });
    test('pension emp1: 988874.40 → 988900', () => {
      expect(redondeoAsopagos(988874.40)).toBe(988900);
    });
    test('pension emp2: 353951.36 → 354000', () => {
      expect(redondeoAsopagos(353951.36)).toBe(354000);
    });
    test('ARL emp1: 32262.03 → 32300', () => {
      expect(redondeoAsopagos(32262.03)).toBe(32300);
    });
    test('ARL emp2: 11547.66 → 11600', () => {
      expect(redondeoAsopagos(11547.66)).toBe(11600);
    });
  });

  describe('valores especiales', () => {
    test('cero retorna cero', () => {
      expect(redondeoAsopagos(0)).toBe(0);
    });
    test('99 → 100', () => {
      expect(redondeoAsopagos(99)).toBe(100);
    });
    test('1 → 100', () => {
      expect(redondeoAsopagos(1)).toBe(100);
    });
    test('100 → 100', () => {
      expect(redondeoAsopagos(100)).toBe(100);
    });
    test('101 → 200', () => {
      expect(redondeoAsopagos(101)).toBe(200);
    });
  });

  describe('diferencia vs redondeo total (bug clásico)', () => {
    const empleados = [
      { ibc: 6180465 },  // 6180465 × 12.5% = 772558.125
      { ibc: 2212196 },  // 2212196 × 12.5% = 276524.5
    ];

    test('redondear por empleado y sumar ≠ redondear el total', () => {
      // Método ASOPAGOS: redondear por empleado
      const porEmpleado =
        redondeoAsopagos(empleados[0].ibc * 0.125) +
        redondeoAsopagos(empleados[1].ibc * 0.125);

      // Método incorrecto: redondear el total
      const totalBruto = empleados.reduce((acc, e) => acc + e.ibc * 0.125, 0);
      const totalRedondeado = redondeoAsopagos(totalBruto);

      // 772600 + 276600 = 1049200
      expect(porEmpleado).toBe(1049200);
      // 772558.125 + 276524.5 = 1049082.625 → 1049100
      expect(totalRedondeado).toBe(1049100);
      // Son diferentes: el método por empleado da un valor mayor
      expect(porEmpleado).not.toBe(totalRedondeado);
    });
  });
});

describe('calcularAporteRedondeado', () => {
  test('calcula ibc * porcentaje y redondea', () => {
    expect(calcularAporteRedondeado(6180465, 0.125)).toBe(772600);
    expect(calcularAporteRedondeado(2212196, 0.125)).toBe(276600);
  });

  test('funciona con ARL riesgo I (0.522%)', () => {
    expect(calcularAporteRedondeado(6180465, 0.00522)).toBe(32300);
    expect(calcularAporteRedondeado(2212196, 0.00522)).toBe(11600);
  });
});
