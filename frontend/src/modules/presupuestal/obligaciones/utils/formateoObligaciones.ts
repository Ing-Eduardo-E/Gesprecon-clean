/**
 * Utilidades centralizadas para formateo en el módulo de Obligaciones
 * Siguiendo reglas CLAUDE.md - funciones reutilizables
 */

import { formatISODate } from '@/utils/dateUtils'

/**
 * Formatea moneda según estándar colombiano
 * Función centralizada para todo el módulo de obligaciones
 */
export const formatearMonedaColombiana = (valor: number | string | null | undefined): string => {
  const numValue = typeof valor === 'string' ? parseFloat(valor) : valor;
  
  if (!numValue || isNaN(numValue)) return '$0';
  
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(numValue);
};

/**
 * Formatea fecha para visualización local colombiana
 */
export const formatearFechaLocal = (fecha: string): string => {
  return formatISODate(fecha, {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  });
};

/**
 * Formatea fecha con hora para visualización completa
 */
export const formatearFechaCompleta = (fecha: string): string => {
  return formatISODate(fecha, {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  });
};

/**
 * Calcula días restantes hasta una fecha
 */
export const calcularDiasVencimiento = (fechaPago: string): number => {
  const hoy = new Date();
  const fechaObjetivo = new Date(fechaPago);
  const diferencia = fechaObjetivo.getTime() - hoy.getTime();
  return Math.ceil(diferencia / (1000 * 3600 * 24));
};

/**
 * Obtiene color de badge según estado de obligación
 */
export const obtenerColorEstado = (estado: string): 'default' | 'secondary' | 'destructive' | 'outline' => {
  switch (estado?.toUpperCase()) {
    case 'ELABORADA':
      return 'default';
    case 'CAUSADA':
      return 'secondary';
    case 'ANULADA':
      return 'destructive';
    default:
      return 'outline';
  }
};

/**
 * Obtiene color de badge según días de vencimiento
 */
export const obtenerColorVencimiento = (diasRestantes: number): 'default' | 'secondary' | 'destructive' | 'outline' => {
  if (diasRestantes < 0) return 'destructive';
  if (diasRestantes <= 7) return 'default';
  if (diasRestantes <= 15) return 'secondary';
  return 'outline';
};

/**
 * Genera texto descriptivo para urgencia de pago
 */
export const obtenerTextoUrgencia = (diasRestantes: number): string => {
  if (diasRestantes < 0) return `${Math.abs(diasRestantes)} días vencida`;
  if (diasRestantes === 0) return 'Vence hoy';
  if (diasRestantes === 1) return 'Vence mañana';
  return `${diasRestantes} días`;
};

/**
 * Trunca texto largo manteniendo legibilidad
 */
export const truncarTexto = (texto: string, maxLength: number = 100): string => {
  if (texto.length <= maxLength) return texto;
  return texto.substring(0, maxLength) + '...';
};

/**
 * Formatea número de documento (RP, OP, etc.)
 */
export const formatearNumeroDocumento = (numero: string | number): string => {
  return String(numero).padStart(6, '0');
};