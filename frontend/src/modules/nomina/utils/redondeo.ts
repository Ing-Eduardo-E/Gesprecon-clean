/**
 * Utilidades de redondeo para cálculos PILA/ASOPAGOS
 *
 * ⚠️ ALGORITMO CRÍTICO:
 * ASOPAGOS redondea al múltiplo de 100 más cercano HACIA ARRIBA por cada
 * empleado individualmente, y luego SUMA los valores ya redondeados.
 * NO se redondea sobre el total consolidado.
 */

/**
 * Redondea al múltiplo de 100 más cercano HACIA ARRIBA (ceil).
 * Algoritmo utilizado por ASOPAGOS en la planilla PILA colombiana.
 *
 * @example
 * redondeoAsopagos(276524.50) // → 276600
 * redondeoAsopagos(50100)     // → 50100 (ya es múltiplo)
 * redondeoAsopagos(50001)     // → 50100
 * redondeoAsopagos(0)         // → 0
 */
export function redondeoAsopagos(valor: number): number {
  if (valor <= 0) return 0;
  return Math.ceil(valor / 100) * 100;
}

/**
 * Calcula el aporte bruto y lo redondea al 100 hacia arriba.
 *
 * @param ibc    - Ingreso Base de Cotización del empleado
 * @param porcentaje - Porcentaje decimal (ej: 0.125 para 12.5%)
 * @returns Valor redondeado al 100 más cercano hacia arriba
 */
export function calcularAporteRedondeado(ibc: number, porcentaje: number): number {
  const valorBruto = ibc * porcentaje;
  return redondeoAsopagos(valorBruto);
}
