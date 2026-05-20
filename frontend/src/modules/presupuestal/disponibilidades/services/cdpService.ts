// Reexportación desde servicios modulares
export * from './index'

// Mantener compatibilidad con importaciones existentes  
export { cdpService as default } from './index'
