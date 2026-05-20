/**
 * Rutas del Módulo de Contratación Pública
 * Base: /dashboard/contratacion/*
 */

import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { ProtectedRoute } from '@/components/auth';

// ── Lazy imports ──────────────────────────────────────────────────────────────
const ContratacionDashboardPage = React.lazy(() =>
  import('@/modules/contratacion/pages/ContratacionDashboardPage').then(m => ({
    default: m.ContratacionDashboardPage,
  }))
);

const ProcesosContratacionPage = React.lazy(() =>
  import('@/modules/contratacion/procesos/pages/ProcesosContratacionPage').then(m => ({
    default: m.ProcesosContratacionPage,
  }))
);

const ContratosPage = React.lazy(() =>
  import('@/modules/contratacion/contratos/pages/ContratosPage').then(m => ({
    default: m.ContratosPage,
  }))
);

const ProcesoDetailPage = React.lazy(() =>
  import('@/modules/contratacion/procesos/pages/ProcesoDetailPage').then(m => ({
    default: m.ProcesoDetailPage,
  }))
);

const ConfiguracionContratacionPage = React.lazy(() =>
  import('@/modules/contratacion/pages/ConfiguracionContratacionPage').then(m => ({
    default: m.ConfiguracionContratacionPage,
  }))
);

// ── Loading fallback ──────────────────────────────────────────────────────────
const LoadingFallback: React.FC<{ text?: string }> = ({ text = 'Cargando...' }) => (
  <div className="flex items-center justify-center min-h-[400px]">
    <div className="text-center">
      <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-teal-500 border-r-transparent mb-4" />
      <p className="text-sm text-muted-foreground">{text}</p>
    </div>
  </div>
);

// ── Componente de rutas ───────────────────────────────────────────────────────
export function ContratacionRoutes() {
  return (
    <Routes>
      {/* Dashboard principal */}
      <Route
        index
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Contratación..." />}>
              <ContratacionDashboardPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* ── Procesos precontractuales ── */}
      <Route
        path="procesos"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Procesos..." />}>
              <ProcesosContratacionPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* ── Detalle de proceso ── */}
      <Route
        path="procesos/:id"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando proceso..." />}>
              <ProcesoDetailPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* ── Contratos ── */}
      <Route
        path="contratos"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Contratos..." />}>
              <ContratosPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* ── Configuración ── */}
      <Route
        path="configuracion"
        element={
          <ProtectedRoute>
            <React.Suspense fallback={<LoadingFallback text="Cargando Configuración..." />}>
              <ConfiguracionContratacionPage />
            </React.Suspense>
          </ProtectedRoute>
        }
      />

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/dashboard/contratacion" replace />} />
    </Routes>
  );
}
