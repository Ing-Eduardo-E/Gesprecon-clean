import React from 'react'
import { createBrowserRouter, Navigate } from 'react-router-dom'
import { RootLayout } from '@/shared/components/RootLayout'
import { LoadingFallback } from '@/shared/components/LoadingFallback'

/** Helper: wraps a lazy component in Suspense */
function s(Component: React.LazyExoticComponent<React.ComponentType>) {
  return (
    <React.Suspense fallback={<LoadingFallback />}>
      <Component />
    </React.Suspense>
  )
}

// ── Dashboard ─────────────────────────────────────────────────────────────────
const DashboardPage = React.lazy(() =>
  import('@/modules/dashboard/pages/DashboardPage').then((m) => ({ default: m.DashboardPage })),
)

// ── Rubros ─────────────────────────────────────────────────────────────────────
const RubrosPage = React.lazy(() =>
  import('@/modules/rubros/pages/RubrosPage').then((m) => ({ default: m.RubrosPage })),
)
const DetalleRubroPage = React.lazy(() =>
  import('@/modules/rubros/pages/DetalleRubroPage').then((m) => ({ default: m.DetalleRubroPage })),
)

// ── Disponibilidades / CDP ─────────────────────────────────────────────────────
const DisponibilidadesPage = React.lazy(() =>
  import('@/modules/disponibilidades/pages/DisponibilidadesPage').then((m) => ({
    default: m.DisponibilidadesPage,
  })),
)
const CrearCDPPage = React.lazy(() =>
  import('@/modules/disponibilidades/pages/CrearCDPPage').then((m) => ({
    default: m.CrearCDPPage,
  })),
)
const DetalleCDPPage = React.lazy(() =>
  import('@/modules/disponibilidades/pages/DetalleCDPPage').then((m) => ({
    default: m.DetalleCDPPage,
  })),
)
const EditarCDPPage = React.lazy(() =>
  import('@/modules/disponibilidades/pages/EditarCDPPage').then((m) => ({
    default: m.EditarCDPPage,
  })),
)

// ── Registros / RP ────────────────────────────────────────────────────────────
const RegistrosPage = React.lazy(() =>
  import('@/modules/registros/pages/RegistrosPage').then((m) => ({ default: m.RegistrosPage })),
)
const DetalleRPPage = React.lazy(() =>
  import('@/modules/registros/pages/DetalleRPPage').then((m) => ({ default: m.DetalleRPPage })),
)
const CrearRPPage = React.lazy(() =>
  import('@/modules/registros/pages/CrearRPPage').then((m) => ({ default: m.CrearRPPage })),
)
const EditarRPPage = React.lazy(() =>
  import('@/modules/registros/pages/EditarRPPage').then((m) => ({ default: m.EditarRPPage })),
)

// ── Obligaciones / OP ─────────────────────────────────────────────────────────
const ObligacionesPage = React.lazy(() =>
  import('@/modules/obligaciones/pages/ObligacionesPage').then((m) => ({
    default: m.ObligacionesPage,
  })),
)
const DetalleOPPage = React.lazy(() =>
  import('@/modules/obligaciones/pages/DetalleOPPage').then((m) => ({ default: m.DetalleOPPage })),
)
const CrearOPPage = React.lazy(() =>
  import('@/modules/obligaciones/pages/CrearOPPage').then((m) => ({ default: m.CrearOPPage })),
)

// ── Pagos / PP ────────────────────────────────────────────────────────────────
const PagosPage = React.lazy(() =>
  import('@/modules/pagos/pages/PagosPage').then((m) => ({ default: m.PagosPage })),
)
const DetallePPPage = React.lazy(() =>
  import('@/modules/pagos/pages/DetallePPPage').then((m) => ({ default: m.DetallePPPage })),
)
const CrearPPPage = React.lazy(() =>
  import('@/modules/pagos/pages/CrearPPPage').then((m) => ({ default: m.CrearPPPage })),
)

// ── Ingresos ─────────────────────────────────────────────────────────────────
const IngresosPage = React.lazy(() =>
  import('@/modules/ingresos/pages/IngresosPage').then((m) => ({ default: m.IngresosPage })),
)
const DrxcPage = React.lazy(() =>
  import('@/modules/ingresos/pages/DrxcPage').then((m) => ({ default: m.DrxcPage })),
)
const ReintegrosPage = React.lazy(() =>
  import('@/modules/ingresos/pages/ReintegrosPage').then((m) => ({ default: m.ReintegrosPage })),
)

// ── Modificaciones ────────────────────────────────────────────────────────────
const ModificacionesPage = React.lazy(() =>
  import('@/modules/modificaciones/pages/ModificacionesPage').then((m) => ({
    default: m.ModificacionesPage,
  })),
)
const DetalleModificacionPage = React.lazy(() =>
  import('@/modules/modificaciones/pages/DetalleModificacionPage').then((m) => ({
    default: m.DetalleModificacionPage,
  })),
)

// ── Vigencias ─────────────────────────────────────────────────────────────────
const VigenciasPage = React.lazy(() =>
  import('@/modules/vigencias/pages/VigenciasPage').then((m) => ({ default: m.VigenciasPage })),
)
const DetalleVigenciaPage = React.lazy(() =>
  import('@/modules/vigencias/pages/DetalleVigenciaPage').then((m) => ({
    default: m.DetalleVigenciaPage,
  })),
)
const CierreVigenciaPage = React.lazy(() =>
  import('@/modules/vigencias/pages/CierreVigenciaPage').then((m) => ({
    default: m.CierreVigenciaPage,
  })),
)

// ── Reportes ─────────────────────────────────────────────────────────────────
const ReportesIndexPage = React.lazy(() =>
  import('@/modules/reportes/pages/ReportesIndexPage').then((m) => ({
    default: m.ReportesIndexPage,
  })),
)
const ReporteDisponibilidadPage = React.lazy(() =>
  import('@/modules/reportes/pages/ReporteDisponibilidadPage').then((m) => ({
    default: m.ReporteDisponibilidadPage,
  })),
)
const ReporteRegistroPage = React.lazy(() =>
  import('@/modules/reportes/pages/ReporteRegistroPage').then((m) => ({
    default: m.ReporteRegistroPage,
  })),
)
const ReporteEjecucionGastosPage = React.lazy(() =>
  import('@/modules/reportes/pages/ReporteEjecucionGastosPage').then((m) => ({
    default: m.ReporteEjecucionGastosPage,
  })),
)
const ReporteEjecucionIngresosPage = React.lazy(() =>
  import('@/modules/reportes/pages/ReporteEjecucionIngresosPage').then((m) => ({
    default: m.ReporteEjecucionIngresosPage,
  })),
)
const ReporteModificacionesPage = React.lazy(() =>
  import('@/modules/reportes/pages/ReporteModificacionesPage').then((m) => ({
    default: m.ReporteModificacionesPage,
  })),
)
const ReporteCdpsPorRubroPage = React.lazy(() =>
  import('@/modules/reportes/pages/ReporteCdpsPorRubroPage').then((m) => ({
    default: m.ReporteCdpsPorRubroPage,
  })),
)
const ReporteRpsPorRubroPage = React.lazy(() =>
  import('@/modules/reportes/pages/ReporteRpsPorRubroPage').then((m) => ({
    default: m.ReporteRpsPorRubroPage,
  })),
)
const ReporteMovimientosMensualesPage = React.lazy(() =>
  import('@/modules/reportes/pages/ReporteMovimientosMensualesPage').then((m) => ({
    default: m.ReporteMovimientosMensualesPage,
  })),
)
const ReporteF06Page = React.lazy(() =>
  import('@/modules/reportes/pages/ReporteF06Page').then((m) => ({ default: m.ReporteF06Page })),
)
const ReporteF07Page = React.lazy(() =>
  import('@/modules/reportes/pages/ReporteF07Page').then((m) => ({ default: m.ReporteF07Page })),
)

export const router = createBrowserRouter([
  { path: '/', element: <Navigate to="/dashboard" replace /> },
  {
    element: <RootLayout />,
    children: [
      // Dashboard
      { path: 'dashboard', element: s(DashboardPage) },

      // Rubros presupuestales
      { path: 'rubros', element: s(RubrosPage) },
      { path: 'rubros/:id', element: s(DetalleRubroPage) },

      // CDP
      { path: 'disponibilidades', element: s(DisponibilidadesPage) },
      { path: 'disponibilidades/crear', element: s(CrearCDPPage) },
      { path: 'disponibilidades/:id', element: s(DetalleCDPPage) },
      { path: 'disponibilidades/:id/editar', element: s(EditarCDPPage) },

      // RP
      { path: 'registros', element: s(RegistrosPage) },
      { path: 'registros/crear', element: s(CrearRPPage) },
      { path: 'registros/:id', element: s(DetalleRPPage) },
      { path: 'registros/:id/editar', element: s(EditarRPPage) },

      // OP
      { path: 'obligaciones', element: s(ObligacionesPage) },
      { path: 'obligaciones/crear', element: s(CrearOPPage) },
      { path: 'obligaciones/:id', element: s(DetalleOPPage) },

      // PP
      { path: 'pagos', element: s(PagosPage) },
      { path: 'pagos/crear', element: s(CrearPPPage) },
      { path: 'pagos/:id', element: s(DetallePPPage) },

      // Ingresos
      { path: 'ingresos', element: s(IngresosPage) },
      { path: 'ingresos/drxc', element: s(DrxcPage) },
      { path: 'ingresos/reintegros', element: s(ReintegrosPage) },

      // Modificaciones
      { path: 'modificaciones', element: s(ModificacionesPage) },
      { path: 'modificaciones/:id', element: s(DetalleModificacionPage) },

      // Vigencias
      { path: 'vigencias', element: s(VigenciasPage) },
      { path: 'vigencias/:id', element: s(DetalleVigenciaPage) },
      { path: 'vigencias/:id/cierre', element: s(CierreVigenciaPage) },

      // Reportes
      { path: 'reportes', element: s(ReportesIndexPage) },
      { path: 'reportes/disponibilidad', element: s(ReporteDisponibilidadPage) },
      { path: 'reportes/registro', element: s(ReporteRegistroPage) },
      { path: 'reportes/ejecucion-gastos', element: s(ReporteEjecucionGastosPage) },
      { path: 'reportes/ejecucion-ingresos', element: s(ReporteEjecucionIngresosPage) },
      { path: 'reportes/modificaciones', element: s(ReporteModificacionesPage) },
      { path: 'reportes/cdps-por-rubro', element: s(ReporteCdpsPorRubroPage) },
      { path: 'reportes/rps-por-rubro', element: s(ReporteRpsPorRubroPage) },
      { path: 'reportes/movimientos-mensuales', element: s(ReporteMovimientosMensualesPage) },
      { path: 'reportes/contraloria/f06', element: s(ReporteF06Page) },
      { path: 'reportes/contraloria/f07', element: s(ReporteF07Page) },
    ],
  },
])
