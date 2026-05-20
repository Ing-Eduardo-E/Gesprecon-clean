import React from 'react'
import { createBrowserRouter, Navigate, Outlet } from 'react-router-dom'
import { RootLayout } from '@/shared/components/RootLayout'
import { LoadingFallback } from '@/shared/components/LoadingFallback'

// ── Lazy loading por módulo (§4.5 F-Frontend) ─────────────────────────────

const DashboardPage = React.lazy(() =>
  import('@/modules/dashboard/pages/DashboardPage').then((m) => ({
    default: m.DashboardPage,
  })),
)

const ClientesPage = React.lazy(() =>
  import('@/modules/clientes/pages/ClientesPage').then((m) => ({
    default: m.ClientesPage,
  })),
)

const ClienteDetallePage = React.lazy(() =>
  import('@/modules/clientes/pages/ClienteDetallePage').then((m) => ({
    default: m.ClienteDetallePage,
  })),
)

const SuscriptoresPage = React.lazy(() =>
  import('@/modules/suscriptores/pages/SuscriptoresPage').then((m) => ({
    default: m.SuscriptoresPage,
  })),
)

const FacturasPage = React.lazy(() =>
  import('@/modules/facturas/pages/FacturasPage').then((m) => ({
    default: m.FacturasPage,
  })),
)

const FacturaDetallePage = React.lazy(() =>
  import('@/modules/facturas/pages/FacturaDetallePage').then((m) => ({
    default: m.FacturaDetallePage,
  })),
)

const RecaudosPage = React.lazy(() =>
  import('@/modules/recaudos/pages/RecaudosPage').then((m) => ({
    default: m.RecaudosPage,
  })),
)

// ── Wrapper con Suspense ───────────────────────────────────────────────────

function LazyOutlet() {
  return (
    <React.Suspense fallback={<LoadingFallback />}>
      <Outlet />
    </React.Suspense>
  )
}

// ── Router ─────────────────────────────────────────────────────────────────

export const router = createBrowserRouter([
  {
    path: '/',
    element: <RootLayout />,
    children: [
      {
        element: <LazyOutlet />,
        children: [
          { index: true, element: <Navigate to="/dashboard" replace /> },
          { path: 'dashboard', element: <DashboardPage /> },
          // Clientes
          { path: 'clientes', element: <ClientesPage /> },
          { path: 'clientes/:id', element: <ClienteDetallePage /> },
          // Suscriptores
          { path: 'suscriptores', element: <SuscriptoresPage /> },
          // Facturación
          { path: 'facturas', element: <FacturasPage /> },
          { path: 'facturas/:id', element: <FacturaDetallePage /> },
          // Recaudos
          { path: 'recaudos', element: <RecaudosPage /> },
        ],
      },
    ],
  },
  // Ruta comodín → dashboard
  { path: '*', element: <Navigate to="/dashboard" replace /> },
])
