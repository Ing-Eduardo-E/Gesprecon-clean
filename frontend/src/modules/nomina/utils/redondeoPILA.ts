/**
 * Algoritmo Estándar PILA - Colombia
 *
 * Todas las plataformas de autoliquidación (ASOPAGOS, SOI, Aportes en Línea,
 * Simple, Mi Planilla, etc.) usan este mismo algoritmo de redondeo.
 *
 * Base legal: Decreto 780/2016, Resolución 1885/2018 (MinSalud)
 */

/**
 * Redondea al múltiplo de 100 más cercano HACIA ARRIBA.
 * 
 * Este es el algoritmo estándar PILA nacional: ceil(valor / 100) × 100
 * Verificado contra: ASOPAGOS (Planilla 36189234) y SOI Bancolombia
 * (Planillas 6001565516 y 6001578901).
 *
 * @example
 * redondeoPILA(12006)      // → 12100   (SOI ✅)
 * redondeoPILA(280144.80)  // → 280200  (SOI ✅)
 * redondeoPILA(287500)     // → 287500  (SOI ✅ — ya es múltiplo)
 * redondeoPILA(772558.12)  // → 772600  (ASOPAGOS ✅)
 * redondeoPILA(0)          // → 0
 */
export function redondeoPILA(valor: number): number {
  if (valor === 0) return 0;
  return Math.ceil(valor / 100) * 100;
}

/**
 * Calcula un aporte (ibc × porcentaje) y lo redondea según estándar PILA.
 *
 * @param ibc        - Ingreso Base de Cotización
 * @param porcentaje - Porcentaje decimal (ej: 0.125 para 12.5%)
 * @returns Valor redondeado al 100 más cercano HACIA ARRIBA
 */
export function calcularAporteRedondeadoPILA(ibc: number, porcentaje: number): number {
  return redondeoPILA(ibc * porcentaje);
}
