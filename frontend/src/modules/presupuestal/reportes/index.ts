/**
 * Módulo de Reportes Presupuestales
 * 
 * Exporta:
 * - Componentes de reportes
 * - Servicios para consultar saldos
 * - Tipos
 */

// Páginas
export { default as ReporteModificacionesPage } from './pages/ReporteModificacionesPage'
export { default as ReporteEjecucionIngresosPage } from './pages/ReporteEjecucionIngresosPage'
export { default as ReporteEjecucionGastosPage } from './pages/ReporteEjecucionGastosPage'
export { default as ReporteDisponibilidadPage } from './pages/ReporteDisponibilidadPage'
export { default as ReporteCDPsPorRubroPage } from './pages/ReporteCDPsPorRubroPage'
export { default as ReporteRPsPorRubroPage } from './pages/ReporteRPsPorRubroPage'
export { default as ReporteMovimientosMensualesPage } from './pages/ReporteMovimientosMensualesPage'
export { default as ReportesContraloriaPage } from './pages/ReportesContraloriaPage'

// Páginas
export { default as ReporteINPANUTPage } from './pages/ReporteINPANUTPage'

// Componentes
export { default as ReporteModificacionesPresupuesto } from './components/ReporteModificacionesPresupuesto'
export { default as ReporteEjecucionIngresos } from './components/ReporteEjecucionIngresos'
export { default as ReporteEjecucionGastos } from './components/ReporteEjecucionGastos'
export { default as ReporteDisponibilidadPresupuestal } from './components/ReporteDisponibilidadPresupuestal'
export { default as ReporteCDPsPorRubro } from './components/ReporteCDPsPorRubro'
export { default as ReporteRPsPorRubro } from './components/ReporteRPsPorRubro'
export { default as ReporteMovimientosMensuales } from './components/ReporteMovimientosMensuales'

// Servicios
export { default as reportesService } from './services/reportesService'
export { inpanutService } from './services/inpanut.service'

// Tipos
export * from './types/reportes.types'
