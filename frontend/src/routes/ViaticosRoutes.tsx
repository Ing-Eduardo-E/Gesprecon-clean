import React from 'react'
import { Routes, Route } from 'react-router-dom'

// Lazy load de páginas de viáticos
const ViaticoDashboard = React.lazy(
  () => import('@/modules/viaticos/pages/ViaticoDashboardPage')
)
const NuevaComision = React.lazy(
  () => import('@/modules/viaticos/pages/NuevaComisionPage')
)

// Componente de carga
const LoadingFallback: React.FC<{ text?: string }> = ({ text = 'Cargando...' }) => (
  <div className="flex items-center justify-center min-h-[400px]">
    <div className="text-center">
      <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-emerald-600 border-r-transparent mb-4" />
      <p className="text-viat-text-secondary">{text}</p>
    </div>
  </div>
)

/**
 * Rutas del módulo de Viáticos
 */
export const ViaticosRoutes: React.FC = () => {
  return (
    <Routes>
      {/* Dashboard principal */}
      <Route
        index
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Dashboard de Viáticos..." />}>
            <ViaticoDashboard />
          </React.Suspense>
        }
      />

      {/* Comisiones de servicio */}
      <Route path="comisiones">
        <Route
          index
          element={
            <React.Suspense fallback={<LoadingFallback text="Cargando Comisiones..." />}>
              <ViaticoDashboard />
            </React.Suspense>
          }
        />
        <Route
          path="nueva"
          element={
            <React.Suspense fallback={<LoadingFallback text="Cargando formulario..." />}>
              <NuevaComision />
            </React.Suspense>
          }
        />
      </Route>

      {/* Escala de viáticos */}
      <Route
        path="escala/*"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Escala de Viáticos..." />}>
            <ViaticoDashboard />
          </React.Suspense>
        }
      />

      {/* Configuración */}
      <Route
        path="configuracion/*"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Configuración..." />}>
            <ViaticoDashboard />
          </React.Suspense>
        }
      />
    </Routes>
  )
}

export default ViaticosRoutes
