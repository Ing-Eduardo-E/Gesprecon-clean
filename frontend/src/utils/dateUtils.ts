/**
 * Utilidades para manejo de fechas sin timezone
 * 
 * Problema resuelto:
 * - Antes: Usuario ingresa 01-07-2025 → Se guarda 30-06-2025 (por conversión UTC)
 * - Ahora: Usuario ingresa 01-07-2025 → Se guarda 01-07-2025 (sin conversión)
 * 
 * Uso:
 * ```typescript
 * import { toISODateString, parseISODate, formatDate } from '@/utils/dateUtils';
 * 
 * // Al enviar al backend
 * const payload = {
 *   fecha_expedicion: toISODateString(formData.fecha_expedicion)
 * };
 * 
 * // Al recibir del backend
 * const fecha = parseISODate(response.fecha_expedicion);
 * 
 * // Para mostrar al usuario
 * const fechaFormateada = formatDate(fecha, 'es-CO'); // "01/07/2025"
 * ```
 */

import { logger } from '@/utils/logger';

/**
 * Convierte una fecha a string ISO (YYYY-MM-DD) sin timezone
 * Evita conversiones de timezone usando métodos locales
 * 
 * @param date - Date object, string o null/undefined
 * @returns String en formato YYYY-MM-DD o null
 * 
 * @example
 * toISODateString(new Date(2025, 6, 1)) // "2025-07-01"
 * toISODateString("2025-07-01") // "2025-07-01"
 * toISODateString(null) // null
 */
export function toISODateString(date: Date | string | null | undefined): string | null {
    if (!date) return null;

    let dateObj: Date;

    if (typeof date === 'string') {
        // Si ya es string, parsearlo primero
        const parsed = parseISODate(date);
        if (!parsed) return null;
        dateObj = parsed;
    } else {
        dateObj = date;
    }

    // Usar métodos locales para evitar conversión de timezone
    const year = dateObj.getFullYear();
    const month = String(dateObj.getMonth() + 1).padStart(2, '0');
    const day = String(dateObj.getDate()).padStart(2, '0');

    return `${year}-${month}-${day}`;
}

/**
 * Parsea un string de fecha a Date object sin conversión de timezone
 * Soporta múltiples formatos de entrada
 * 
 * @param dateString - String en formato YYYY-MM-DD, DD-MM-YYYY o DD/MM/YYYY
 * @returns Date object o null si el formato es inválido
 * 
 * @example
 * parseISODate("2025-07-01") // Date(2025, 6, 1)
 * parseISODate("01-07-2025") // Date(2025, 6, 1)
 * parseISODate("01/07/2025") // Date(2025, 6, 1)
 * parseISODate(null) // null
 */
export function parseISODate(dateString: string | null | undefined): Date | null {
    if (!dateString) return null;

    const trimmed = dateString.trim();
    if (!trimmed) return null;

    // Formato ISO (YYYY-MM-DD)
    if (/^\d{4}-\d{2}-\d{2}$/.test(trimmed)) {
        const [year, month, day] = trimmed.split('-').map(Number);
        // Crear fecha usando constructor local (sin timezone)
        return new Date(year, month - 1, day);
    }

    // Formato DD-MM-YYYY
    if (/^\d{2}-\d{2}-\d{4}$/.test(trimmed)) {
        const [day, month, year] = trimmed.split('-').map(Number);
        return new Date(year, month - 1, day);
    }

    // Formato DD/MM/YYYY
    if (/^\d{2}\/\d{2}\/\d{4}$/.test(trimmed)) {
        const [day, month, year] = trimmed.split('/').map(Number);
        return new Date(year, month - 1, day);
    }

    // Si no coincide con ningún formato, retornar null
    logger.warn(`Formato de fecha no reconocido: ${dateString}`);
    return null;
}

/**
 * Formatea una fecha para visualización
 * 
 * @param date - Date object, string o null/undefined
 * @param format - Formato deseado ('es-CO' para DD/MM/YYYY o 'ISO' para YYYY-MM-DD)
 * @returns String formateado o string vacío si la fecha es inválida
 * 
 * @example
 * formatDate(new Date(2025, 6, 1), 'es-CO') // "01/07/2025"
 * formatDate(new Date(2025, 6, 1), 'ISO') // "2025-07-01"
 * formatDate("2025-07-01", 'es-CO') // "01/07/2025"
 * formatDate(null) // ""
 */
export function formatDate(
    date: Date | string | null | undefined,
    format: 'es-CO' | 'ISO' = 'es-CO'
): string {
    if (!date) return '';

    const dateObj = typeof date === 'string' ? parseISODate(date) : date;
    if (!dateObj || isNaN(dateObj.getTime())) return '';

    if (format === 'ISO') {
        return toISODateString(dateObj) || '';
    }

    // Formato colombiano: DD/MM/YYYY
    const day = String(dateObj.getDate()).padStart(2, '0');
    const month = String(dateObj.getMonth() + 1).padStart(2, '0');
    const year = dateObj.getFullYear();

    return `${day}/${month}/${year}`;
}

/**
 * Verifica si una fecha es válida
 * 
 * @param date - Date object o string
 * @returns true si la fecha es válida, false en caso contrario
 * 
 * @example
 * isValidDate(new Date(2025, 6, 1)) // true
 * isValidDate("2025-07-01") // true
 * isValidDate("invalid") // false
 * isValidDate(null) // false
 */
export function isValidDate(date: Date | string | null | undefined): boolean {
    if (!date) return false;

    const dateObj = typeof date === 'string' ? parseISODate(date) : date;
    return dateObj !== null && !isNaN(dateObj.getTime());
}

/**
 * Obtiene la fecha actual sin timezone (medianoche local)
 * 
 * @returns Date object con la fecha actual a las 00:00:00
 * 
 * @example
 * const hoy = getTodayDate();
 * console.log(toISODateString(hoy)); // "2025-12-14"
 */
export function getTodayDate(): Date {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), now.getDate());
}

/**
 * Compara dos fechas (solo la parte de fecha, ignorando hora)
 * 
 * @param date1 - Primera fecha
 * @param date2 - Segunda fecha
 * @returns -1 si date1 < date2, 0 si son iguales, 1 si date1 > date2
 * 
 * @example
 * compareDates(new Date(2025, 6, 1), new Date(2025, 6, 2)) // -1
 * compareDates(new Date(2025, 6, 1), new Date(2025, 6, 1)) // 0
 * compareDates(new Date(2025, 6, 2), new Date(2025, 6, 1)) // 1
 */
export function compareDates(
    date1: Date | string | null | undefined,
    date2: Date | string | null | undefined
): number {
    const d1 = typeof date1 === 'string' ? parseISODate(date1) : date1;
    const d2 = typeof date2 === 'string' ? parseISODate(date2) : date2;

    if (!d1 || !d2) return 0;

    const iso1 = toISODateString(d1);
    const iso2 = toISODateString(d2);

    if (!iso1 || !iso2) return 0;

    if (iso1 < iso2) return -1;
    if (iso1 > iso2) return 1;
    return 0;
}

/**
 * Parsea una fecha ISO string de forma segura sin conversión de timezone
 * Uso principal: cuando recibes fechas del backend en formato YYYY-MM-DD
 * 
 * @param isoDateString - String en formato YYYY-MM-DD (puede incluir T y hora que será ignorada)
 * @returns Date object o null si el formato es inválido
 * 
 * @example
 * parseSafeISODate("2025-01-03") // Date(2025, 0, 3) - 3 de enero
 * parseSafeISODate("2025-01-03T00:00:00Z") // Date(2025, 0, 3) - ignora la parte de hora
 * parseSafeISODate(null) // null
 * 
 * IMPORTANTE: Esta función evita el problema de new Date("2025-01-03") 
 * que aplica conversión de timezone y puede resultar en 2025-01-02
 */
export function parseSafeISODate(isoDateString: string | null | undefined): Date | null {
    if (!isoDateString) return null;
    
    // Extraer solo la parte de fecha (antes de 'T' si existe)
    const datePart = isoDateString.split('T')[0];
    
    // Validar formato YYYY-MM-DD
    if (!/^\d{4}-\d{2}-\d{2}$/.test(datePart)) {
        logger.warn(`Formato de fecha ISO inválido: ${isoDateString}`);
        return null;
    }
    
    // Parsear componentes
    const [year, month, day] = datePart.split('-').map(Number);
    
    // Validar componentes
    if (!year || !month || !day || month < 1 || month > 12 || day < 1 || day > 31) {
        logger.warn(`Componentes de fecha inválidos: ${isoDateString}`);
        return null;
    }
    
    // Crear fecha usando constructor local (sin timezone)
    return new Date(year, month - 1, day);
}

/**
 * Formatea una fecha ISO string para visualización en formato colombiano
 * Útil para mostrar fechas recibidas del backend directamente
 * 
 * @param isoDateString - String en formato YYYY-MM-DD
 * @param options - Opciones de formato (por defecto: DD/MM/YYYY)
 * @returns String formateado o vacío si la fecha es inválida
 * 
 * @example
 * formatISODate("2025-01-03") // "03/01/2025"
 * formatISODate("2025-01-03T14:30:00Z") // "03/01/2025" - ignora hora
 * formatISODate(null) // ""
 */
export function formatISODate(
    isoDateString: string | null | undefined,
    options: Intl.DateTimeFormatOptions = {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit'
    }
): string {
    const date = parseSafeISODate(isoDateString);
    if (!date) return '';
    
    return date.toLocaleDateString('es-CO', options);
}

/**
 * Obtiene la fecha de hoy como string ISO (YYYY-MM-DD) sin timezone
 * 
 * Reemplaza el patrón problemático:
 *   new Date().toISOString().split('T')[0]  // ❌ Puede retornar el día anterior en UTC-5
 * 
 * @returns String en formato YYYY-MM-DD con la fecha local
 * 
 * @example
 * getTodayISO() // "2025-12-14" (fecha local, sin conversión UTC)
 */
export function getTodayISO(): string {
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
}
