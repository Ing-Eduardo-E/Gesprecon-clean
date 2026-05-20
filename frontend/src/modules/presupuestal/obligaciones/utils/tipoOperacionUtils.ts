/**
 * Utilidades para manejo de tipos de operación en obligaciones presupuestales
 * Basado en clasificación oficial colombiana
 * Sincronizado con tipos CDP de presupuestal/disponibilidades
 */

// Importar tipos desde el módulo CDP para consistencia
import { TipoOperacionCDP } from '../../disponibilidades/types/cdp.types';

// Re-exportar tipos para uso en el módulo de obligaciones
export { TipoOperacionCDP } from '../../disponibilidades/types/cdp.types';

// Tipos que NO requieren factura/cuenta de cobro (Tipos de Pago)
export const TIPOS_SIN_FACTURA = [
  'TP1', // Nómina
  'TP2', // Contribuciones de Nómina
  'TP3', // Prestaciones Sociales
  'TP4', // Viáticos y Gastos de Transporte
  'TP5'  // Servicio de la Deuda
];

// Tipos que SÍ requieren factura/cuenta de cobro (Contratos)
export const TIPOS_CON_FACTURA = [
  'C1',  // Prestación de Servicios
  'C2',  // Consultorías
  'C3',  // Mantenimiento y Reparación
  'C4',  // Obra Pública
  'C5',  // Compra-Venta y Suministro
  'C6',  // Concesión
  'C7',  // Comodatos
  'C8',  // Arrendamientos
  'C9',  // Seguros
  'C10', // Convenios
  'C11', // Empréstitos
  'C12'  // Otros Contratos
];

/**
 * Determina si un tipo de operación requiere factura/cuenta de cobro
 * @param tipoOperacion - Código del tipo de operación (TP1-TP5 o C1-C12)
 * @returns true si requiere factura, false si no
 */
export function requiereFactura(tipoOperacion?: string): boolean {
  if (!tipoOperacion) return false;

  // Los tipos TP (Tipos de Pago) NO requieren factura
  if (TIPOS_SIN_FACTURA.includes(tipoOperacion)) {
    return false;
  }

  // Los tipos C (Contratos) SÍ requieren factura
  if (TIPOS_CON_FACTURA.includes(tipoOperacion)) {
    return true;
  }

  // Por defecto, si no reconocemos el tipo, asumimos que no requiere factura
  return false;
}

/**
 * Obtiene el nombre descriptivo del tipo de operación
 * @param tipoOperacion - Código del tipo de operación
 * @returns Descripción legible del tipo
 */
export function getNombreTipoOperacion(tipoOperacion?: string): string {
  if (!tipoOperacion) return 'No especificado';

  const nombres: Record<string, string> = {
    // Tipos de Pago (sin factura)
    'TP1': 'Nómina',
    'TP2': 'Contribuciones de Nómina',
    'TP3': 'Prestaciones Sociales',
    'TP4': 'Viáticos y Gastos de Transporte',
    'TP5': 'Servicio de la Deuda',
    
    // Tipos de Contrato (con factura)
    'C1': 'Prestación de Servicios',
    'C2': 'Consultorías',
    'C3': 'Mantenimiento y Reparación',
    'C4': 'Obra Pública',
    'C5': 'Compra-Venta y Suministro',
    'C6': 'Concesión',
    'C7': 'Comodatos',
    'C8': 'Arrendamientos',
    'C9': 'Seguros',
    'C10': 'Convenios',
    'C11': 'Empréstitos',
    'C12': 'Otros Contratos'
  };

  return nombres[tipoOperacion] || `Tipo ${tipoOperacion}`;
}

/**
 * Obtiene el texto explicativo sobre si requiere factura
 * @param tipoOperacion - Código del tipo de operación
 * @returns Mensaje explicativo para el usuario
 */
export function getMensajeFactura(tipoOperacion?: string): string {
  if (!tipoOperacion) {
    return 'Factura/cuenta de cobro opcional';
  }

  if (requiereFactura(tipoOperacion)) {
    return `✅ Factura requerida - Tipo: ${getNombreTipoOperacion(tipoOperacion)}`;
  } else {
    return `⚠️ Sin factura - Tipo: ${getNombreTipoOperacion(tipoOperacion)} (nómina/aportes)`;
  }
}

/**
 * Determina si los campos de factura deben estar habilitados
 * @param tipoOperacion - Código del tipo de operación
 * @returns true si los campos deben estar habilitados
 */
export function camposFacturaHabilitados(tipoOperacion?: string): boolean {
  return requiereFactura(tipoOperacion);
}