import React, { Suspense } from 'react'
import { createBrowserRouter, Navigate } from 'react-router-dom'
import { RootLayout } from '@/shared/components/RootLayout'
import { LoadingFallback } from '@/shared/components/LoadingFallback'

// ── Lazy imports — un chunk por módulo ──────────────────────────────────────

const DashboardPage = React.lazy(
  () => import('@/modules/dashboard/pages/DashboardPage'),
)

const EmpleadosPage = React.lazy(
  () => import('@/modules/empleados/pages/EmpleadosPage'),
)
const DetalleEmpleadoPage = React.lazy(
  () => import('@/modules/empleados/pages/DetalleEmpleadoPage'),
)

const PeriodosPage = React.lazy(
  () => import('@/modules/periodos/pages/PeriodosPage'),
)
const DetallePeriodoPage = React.lazy(
  () => import('@/modules/periodos/pages/DetallePeriodoPage'),
)

const NovedadesPage = React.lazy(
  () => import('@/modules/novedades/pages/NovedadesPage'),
)

const PrestacionesPage = React.lazy(
  () => import('@/modules/prestaciones/pages/PrestacionesPage'),
)

const RetroactivosPage = React.lazy(
  () => import('@/modules/retroactivos/pages/RetroactivosPage'),
)

const PilaPage = React.lazy(() => import('@/modules/pila/pages/PilaPage'))

const PlanillasPage = React.lazy(
  () => import('@/modules/planillas/pages/PlanillasPage'),
)

const ConfiguracionPage = React.lazy(
  () => import('@/modules/configuracion/pages/ConfiguracionPage'),
)

const ConfiguracionRubrosPage = React.lazy(
  () => import('@/modules/configuracion-rubros/pages/ConfiguracionRubrosPage'),
)

const SimuladorPage = React.lazy(
  () => import('@/modules/simulador/pages/SimuladorPage'),
)

const ReportesPage = React.lazy(
  () => import('@/modules/reportes/pages/ReportesPage'),
)

// ── Helper para envolver en Suspense ────────────────────────────────────────

function lazy(Component: React.ComponentType, text?: string) {
  return (
    <Suspense fallback={<LoadingFallback text={text} />}>
      <Component />
    </Suspense>
  )
}

// ── Router ───────────────────────────────────────────────────────────────────

export const router = createBrowserRouter([
  {
    path: '/',
    element: <RootLayout />,
    children: [
      { index: true, element: <Navigate to="/dashboard" replace /> },
      {
        path: 'dashboard',
        element: lazy(DashboardPage, 'Cargando dashboard...'),
      },
      {
        path: 'empleados',
        element: lazy(EmpleadosPage, 'Cargando empleados...'),
      },
      {
        path: 'empleados/:id',
        element: lazy(DetalleEmpleadoPage, 'Cargando detalle de empleado...'),
      },
      {
        path: 'liquidacion',
        element: lazy(PeriodosPage, 'Cargando períodos de nómina...'),
      },
      {
        path: 'liquidacion/:id',
        element: lazy(DetallePeriodoPage, 'Cargando período...'),
      },
      {
        path: 'novedades',
        element: lazy(NovedadesPage, 'Cargando novedades...'),
      },
      {
        path: 'prestaciones',
        element: lazy(PrestacionesPage, 'Cargando prestaciones...'),
      },
      {
        path: 'retroactivos',
        element: lazy(RetroactivosPage, 'Cargando retroactivos...'),
      },
      {
        path: 'pila',
        element: lazy(PilaPage, 'Cargando PILA...'),
      },
      {
        path: 'planillas',
        element: lazy(PlanillasPage, 'Cargando planillas...'),
      },
      {
        path: 'configuracion',
        element: lazy(ConfiguracionPage, 'Cargando configuración...'),
      },
      {
        path: 'configuracion-rubros',
        element: lazy(ConfiguracionRubrosPage, 'Cargando configuración de rubros...'),
      },
      {
        path: 'simulador',
        element: lazy(SimuladorPage, 'Cargando simulador...'),
      },
      {
        path: 'reportes',
        element: lazy(ReportesPage, 'Cargando reportes...'),
      },
    ],
  },
])
