import React, { Suspense } from 'react'
import { createBrowserRouter, Navigate } from 'react-router-dom'
import { RootLayout } from '@/shared/components/RootLayout'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { ModuloEnConstruccion } from '@/shared/components/ModuloEnConstruccion'

// ── Lazy modules ──────────────────────────────────────────────────────────────

function lazy(importFn: () => Promise<{ default: React.ComponentType }>, text?: string) {
  const LazyComponent = React.lazy(importFn)
  return (
    <Suspense fallback={<LoadingFallback text={text} />}>
      <LazyComponent />
    </Suspense>
  )
}

const DashboardPage = () =>
  lazy(
    () => import('@/modules/dashboard/pages/DashboardPage').then(m => ({ default: m.DashboardPage })),
    'Cargando tablero...',
  )

const PlanCuentasPage = () =>
  lazy(
    () => import('@/modules/plan-cuentas/pages/PlanCuentasPage').then(m => ({ default: m.PlanCuentasPage })),
    'Cargando plan de cuentas...',
  )

const PeriodosContablesPage = () =>
  lazy(
    () => import('@/modules/periodos/pages/PeriodosContablesPage').then(m => ({ default: m.PeriodosContablesPage })),
    'Cargando períodos contables...',
  )

const AsientosPage = () =>
  lazy(
    () => import('@/modules/asientos/pages/AsientosPage').then(m => ({ default: m.AsientosPage })),
    'Cargando asientos...',
  )

const DetalleAsientoPage = () =>
  lazy(
    () => import('@/modules/asientos/pages/DetalleAsientoPage').then(m => ({ default: m.DetalleAsientoPage })),
    'Cargando asiento...',
  )

const LibroMayorPage = () =>
  lazy(
    () => import('@/modules/libros/pages/LibroMayorPage').then(m => ({ default: m.LibroMayorPage })),
    'Cargando libro mayor...',
  )

const BalanceComprobacionPage = () =>
  lazy(
    () => import('@/modules/balance/pages/BalanceComprobacionPage').then(m => ({ default: m.BalanceComprobacionPage })),
    'Cargando balance de comprobación...',
  )

const EstadosFinancierosPage = () =>
  lazy(
    () => import('@/modules/estados/pages/EstadosFinancierosPage').then(m => ({ default: m.EstadosFinancierosPage })),
    'Cargando estados financieros...',
  )

const ComprobantesNominaPage = () =>
  lazy(
    () =>
      import('@/modules/comprobantes-nomina/pages/ComprobantesNominaPage').then(m => ({
        default: m.ComprobantesNominaPage,
      })),
    'Cargando comprobantes de nómina...',
  )

const ReportesContPage = () =>
  lazy(
    () => import('@/modules/reportes/pages/ReportesContPage').then(m => ({ default: m.ReportesContPage })),
    'Cargando reportes...',
  )

// ── Router ────────────────────────────────────────────────────────────────────

export const router = createBrowserRouter([
  {
    path: '/',
    element: <RootLayout />,
    children: [
      { index: true, element: <Navigate to="/dashboard" replace /> },
      { path: 'dashboard', element: <DashboardPage /> },
      { path: 'plan-cuentas', element: <PlanCuentasPage /> },
      { path: 'periodos', element: <PeriodosContablesPage /> },
      { path: 'asientos', element: <AsientosPage /> },
      { path: 'asientos/:id', element: <DetalleAsientoPage /> },
      { path: 'libro-mayor', element: <LibroMayorPage /> },
      { path: 'balance-comprobacion', element: <BalanceComprobacionPage /> },
      { path: 'estados-financieros', element: <EstadosFinancierosPage /> },
      { path: 'comprobantes-nomina', element: <ComprobantesNominaPage /> },
      { path: 'reportes', element: <ReportesContPage /> },
      // Stubs pendientes
      { path: 'libro-diario', element: <ModuloEnConstruccion titulo="Libro Diario" /> },
      { path: 'homologacion', element: <ModuloEnConstruccion titulo="Homologación" /> },
      { path: 'mapeo-sui', element: <ModuloEnConstruccion titulo="Mapeo SUI" /> },
    ],
  },
])
