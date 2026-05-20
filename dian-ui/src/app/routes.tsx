import React, { Suspense } from 'react'
import { createBrowserRouter, Navigate } from 'react-router-dom'
import { RootLayout } from '@/shared/components/RootLayout'
import { LoadingFallback } from '@/shared/components/LoadingFallback'

const DashboardPage = React.lazy(
  () => import('@/modules/dashboard/pages/DashboardPage'),
)

const NominaElectronicaPage = React.lazy(
  () => import('@/modules/nomina/pages/NominaElectronicaPage'),
)
const DetalleNominaPage = React.lazy(
  () => import('@/modules/nomina/pages/DetalleNominaPage'),
)

const DocumentosSoportePage = React.lazy(
  () => import('@/modules/documentos-soporte/pages/DocumentosSoportePage'),
)
const DetalleDocumentoSoportePage = React.lazy(
  () => import('@/modules/documentos-soporte/pages/DetalleDocumentoSoportePage'),
)

const NotasPage = React.lazy(
  () => import('@/modules/notas/pages/NotasPage'),
)
const DetalleNotaPage = React.lazy(
  () => import('@/modules/notas/pages/DetalleNotaPage'),
)

const TrackingPage = React.lazy(
  () => import('@/modules/tracking/pages/TrackingPage'),
)

function wrap(element: React.ReactNode, text?: string) {
  return (
    <Suspense fallback={<LoadingFallback text={text} />}>
      {element}
    </Suspense>
  )
}

export const router = createBrowserRouter([
  {
    path: '/',
    element: <RootLayout />,
    children: [
      { index: true, element: <Navigate to="/nomina-electronica" replace /> },
      {
        path: 'dashboard',
        element: wrap(<DashboardPage />, 'Cargando dashboard...'),
      },
      {
        path: 'nomina-electronica',
        element: wrap(<NominaElectronicaPage />, 'Cargando nómina electrónica...'),
      },
      {
        path: 'nomina-electronica/:id',
        element: wrap(<DetalleNominaPage />, 'Cargando detalle...'),
      },
      {
        path: 'documentos-soporte',
        element: wrap(<DocumentosSoportePage />, 'Cargando documentos soporte...'),
      },
      {
        path: 'documentos-soporte/:id',
        element: wrap(<DetalleDocumentoSoportePage />, 'Cargando detalle...'),
      },
      {
        path: 'notas',
        element: wrap(<NotasPage />, 'Cargando notas...'),
      },
      {
        path: 'notas/:id',
        element: wrap(<DetalleNotaPage />, 'Cargando detalle...'),
      },
      {
        path: 'tracking',
        element: wrap(<TrackingPage />, 'Cargando tracking...'),
      },
    ],
  },
])
