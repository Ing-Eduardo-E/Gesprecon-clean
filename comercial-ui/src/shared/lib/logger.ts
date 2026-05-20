const isDev = import.meta.env.DEV

/**
 * Logger centralizado — silencia debug/info/log en producción.
 * warn y error siempre visibles (§ CLAUDE.md convención de logging).
 *
 * Nunca loguear emails, tokens, contraseñas ni números de documento.
 */
export const logger = {
  debug: (...args: unknown[]) => {
    if (isDev) {
      // eslint-disable-next-line no-console
      console.debug('[DEBUG]', ...args)
    }
  },
  info: (...args: unknown[]) => {
    if (isDev) {
      // eslint-disable-next-line no-console
      console.info('[INFO]', ...args)
    }
  },
  log: (...args: unknown[]) => {
    if (isDev) {
      // eslint-disable-next-line no-console
      console.log('[LOG]', ...args)
    }
  },
  warn: (...args: unknown[]) => {
    console.warn('[WARN]', ...args)
  },
  error: (...args: unknown[]) => {
    console.error('[ERROR]', ...args)
  },
}
