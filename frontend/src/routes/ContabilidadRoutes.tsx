/**
 * Rutas del Módulo de Contabilidad Pública RCP-CGN
 * Base: /dashboard/contabilidad/*
 */

import React from 'react'
import { Routes, Route } from 'react-router-dom'
import { ProtectedRoute } from '@/components/auth'
import { ContabilidadThemeProvider } from '@/modules/contabilidad/contexts/ContabilidadThemeContext'

// Lazy imports
const ContabilidadDashboardPage = React.lazy(() =>
  import('@/modules/contabilidad/pages/ContabilidadDashboardPage')
)

const AsientosContablesPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.AsientosContablesPage }))
)

const PlanCuentasPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.PlanCuentasPage }))
)

const LibroMayorPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.LibroMayorPage }))
)

const PeriodosContablesPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.PeriodosContablesPage }))
)

const EstadosFinancierosPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.EstadosFinancierosPage }))
)

const HomologacionContablePage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.HomologacionContablePage }))
)

const MapeoSUIPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.MapeoSUIPage }))
)

// Nuevas páginas RCP
const ContabilidadInicialPage = React.lazy(() =>
  import('@/modules/contabilidad/pages/ContabilidadInicialPage')
)

const LibroDiarioPage = React.lazy(() =>
  import('@/modules/contabilidad/pages/LibroDiarioPage')
)

const BalanceComprobacionPage = React.lazy(() =>
  import('@/modules/contabilidad/pages/BalanceComprobacionPage')
)

const SoportesContablesPage = React.lazy(() =>
  import('@/modules/contabilidad/pages/SoportesContablesPage')
)

const PoliticasContablesPage = React.lazy(() =>
  import('@/modules/contabilidad/pages/PoliticasContablesPage')
)

const NotasEFPage = React.lazy(() =>
  import('@/modules/contabilidad/pages/NotasEFPage')
)

const InformacionRCPPage = React.lazy(() =>
  import('@/modules/contabilidad/pages/InformacionRCPPage')
)

const ComprobantesNominaPage = React.lazy(() =>
  import('@/modules/contabilidad/pages/ComprobantesNominaPage')
)

const ChipCambiosRelevantesPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.ChipCambiosRelevantesPage }))
)

const LoadingFallback: React.FC<{ text?: string }> = ({ text = 'Cargando...' }) => (
  <div className="flex items-center justify-center min-h-[400px]">
    <div className="text-center">
      <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-purple-400 border-r-transparent mb-4" />
      <p className="text-sm text-[var(--cont-sidebar-text-muted)]">
        {text}
      </p>
    </div>
  </div>
)

export const ContabilidadRoutes: React.FC = () => {
  return (
    <ContabilidadThemeProvider>
      <Routes>
      {/* Dashboard principal */}
      <Route
        index
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Contabilidad..." />}>
              <ContabilidadDashboardPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* ── Apertura ── */}
      <Route
        path="contabilidad-inicial"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Contabilidad Inicial..." />}>
              <ContabilidadInicialPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="periodos"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Períodos Contables..." />}>
              <PeriodosContablesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* ── Movimientos ── */}
      <Route
        path="asientos"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Asientos Contables..." />}>
              <AsientosContablesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="libro-diario"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Libro Diario..." />}>
              <LibroDiarioPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="libro-mayor"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Libro Mayor..." />}>
              <LibroMayorPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="balance-comprobacion"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Balance de Comprobación..." />}>
              <BalanceComprobacionPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* ── Estados Financieros ── */}
      <Route
        path="estados-financieros"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Estados Financieros..." />}>
              <EstadosFinancierosPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="notas"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Notas a los EF..." />}>
              <NotasEFPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* ── Catálogo ── */}
      <Route
        path="plan-cuentas"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Plan de Cuentas..." />}>
              <PlanCuentasPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="soportes"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Soportes Contables..." />}>
              <SoportesContablesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* ── Configuración ── */}
      <Route
        path="politicas"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Políticas Contables..." />}>
              <PoliticasContablesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="informacion-rcp"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Información RCP..." />}>
              <InformacionRCPPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="homologacion"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Homologación SUI..." />}>
              <HomologacionContablePage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="mapeo-sui"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Mapeo SUI..." />}>
              <MapeoSUIPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* ── Nómina ── */}
      <Route
        path="comprobantes-nomina"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Comprobantes de Nómina..." />}>
              <ComprobantesNominaPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* ── Exportación CHIP ── */}
      <Route
        path="chip-cambios-relevantes"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Cambios Relevantes..." />}>
              <ChipCambiosRelevantesPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />
      </Routes>
    </ContabilidadThemeProvider>
  )
}
