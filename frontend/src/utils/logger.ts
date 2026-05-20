/**
 * Logger centralizado para el frontend de Gesprecon.
 *
 * Uso:
 *   import { logger } from '@/utils/logger'
 *   logger.debug('mensaje', payload)   // Solo en DEV
 *   logger.info('mensaje')             // Solo en DEV
 *   logger.warn('algo raro', err)      // Siempre (warning genuino)
 *   logger.error('error de red', err)  // Siempre (error genuino)
 *
 * Reglas:
 * - debug/info: silenciados en producción para no exponer datos sensibles
 *   ni saturar la consola del navegador del usuario.
 * - warn/error: siempre visibles porque indican condiciones anómalas que
 *   pueden requerir diagnóstico en producción.
 *
 * No loguear emails, tokens, contraseñas ni números de documento, ni en DEV.
 */

const isDev = import.meta.env.DEV

type LogArgs = unknown[]

export const logger = {
  debug(...args: LogArgs): void {
    if (isDev) {
      // eslint-disable-next-line no-console
      console.debug(...args)
    }
  },
  info(...args: LogArgs): void {
    if (isDev) {
      // eslint-disable-next-line no-console
      console.info(...args)
    }
  },
  log(...args: LogArgs): void {
    if (isDev) {
      // eslint-disable-next-line no-console
      console.log(...args)
    }
  },
  warn(...args: LogArgs): void {
    // eslint-disable-next-line no-console
    console.warn(...args)
  },
  error(...args: LogArgs): void {
    // eslint-disable-next-line no-console
    console.error(...args)
  },
  group(...args: LogArgs): void {
    if (isDev) {
      // eslint-disable-next-line no-console
      console.group(...args)
    }
  },
  groupEnd(): void {
    if (isDev) {
      // eslint-disable-next-line no-console
      console.groupEnd()
    }
  },
}

export default logger
