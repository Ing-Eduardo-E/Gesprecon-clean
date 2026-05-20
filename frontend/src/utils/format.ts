/**
 * Utilidades de formato para la aplicación
 */

/**
 * Formatea un número como pesos colombianos (COP) con SIEMPRE 2 decimales.
 *
 * Convención GESPRECON: todos los valores monetarios se muestran con
 * exactamente 2 decimales para consistencia visual y trazabilidad
 * contable, aunque internamente se hayan calculado con más precisión.
 */
export const formatCurrency = (value: number | string): string => {
    const amount = typeof value === 'string' ? parseFloat(value) : value;

    if (isNaN(amount)) return '$ 0,00';

    return new Intl.NumberFormat('es-CO', {
        style: 'currency',
        currency: 'COP',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    }).format(amount);
};

/**
 * Formatea un número con SIEMPRE 2 decimales (sin símbolo de moneda).
 * Útil para tablas de cantidades, porcentajes monetarios o columnas
 * donde el símbolo $ ya está en el encabezado.
 */
export const formatNumber2 = (value: number | string): string => {
    const amount = typeof value === 'string' ? parseFloat(value) : value;

    if (isNaN(amount)) return '0,00';

    return new Intl.NumberFormat('es-CO', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    }).format(amount);
};

/**
 * Formatea una fecha en formato largo legible
 */
export const formatLongDate = (date: Date | string): string => {
    const d = typeof date === 'string' ? new Date(date) : date;

    return d.toLocaleDateString('es-CO', {
        weekday: 'long',
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
};
