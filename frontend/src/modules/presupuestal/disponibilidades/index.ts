/**
 * Índice principal del módulo CDP
 * Exporta todos los tipos, componentes, hooks y servicios
 */

// Tipos - exportamos desde el archivo de tipos
export {
  EstadoCDP,
  TipoOperacionCDP,
  ESTADO_CDP_LABELS,
  TIPO_OPERACION_LABELS,
  ESTADO_CDP_COLORS
} from './types/cdp.types'

export type {
  DisponibilidadPresupuestal,
  RubroPresupuestal,
  VigenciasFuturas,
  CambiarEstadoCDP,
  CDPFormData
} from './types/cdp.types'

// Schemas - exportamos el schema de validación
export { CDPFormSchema } from './schemas/cdp.schemas'

// Servicios
export { default as cdpService } from './services/cdpService'
export { DisponibilidadService } from './services/disponibilidadService'
export { RubrosPresupuestalesService } from './services/rubrosPresupuestalesService'

// Hooks - exportamos todos los hooks de React Query
export * from './hooks/useCDP'
export * from './hooks/useRubrosPresupuestales'

// Componentes
export { default as CDPFormShadcn } from './components/CDPFormShadcn'
export { default as RubroPresupuestalSelector } from './components/RubroPresupuestalSelector'
export { default as InformacionPresupuestalRealTime } from './components/InformacionPresupuestalRealTime'

// Páginas - componentes embebidos sin layout
export { default as ListaCDPPage } from './pages/ListaCDPPage'
export { default as CrearCDPPage } from './pages/CrearCDPPage'
export { default as EditarCDPPage } from './pages/EditarCDPPage'
export { default as CDPManager } from './pages/CDPManager'
export { DisponibilidadesPage } from './pages/DisponibilidadesPage'

// Rutas del módulo CDP
export const cdpRoutes = [
  {
    path: '/presupuestal/cdp',
    element: 'ListaCDPPage',
    name: 'Lista de CDPs'
  },
  {
    path: '/presupuestal/cdp/crear',
    element: 'CrearCDPPage',
    name: 'Crear CDP'
  },
  {
    path: '/presupuestal/cdp/:id',
    element: 'DetalleCDPPage',
    name: 'Detalle CDP'
  },
  {
    path: '/presupuestal/cdp/:id/editar',
    element: 'EditarCDPPage',
    name: 'Editar CDP'
  }
]
