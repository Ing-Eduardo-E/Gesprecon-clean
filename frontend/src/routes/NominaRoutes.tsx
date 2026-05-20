import React from 'react';
import { Routes, Route } from 'react-router-dom';

// Lazy load de páginas de nómina
const NominaDashboard = React.lazy(() =>
  import('@/modules/nomina/pages/NominaDashboardPage')
);

const EmpleadoManagementPage = React.lazy(() =>
  import('@/modules/nomina/pages/EmpleadoManagementPage')
);

const PeriodoNominaPage = React.lazy(() =>
  import('@/modules/nomina/pages/PeriodoNominaPage')
);

const NovedadPage = React.lazy(() =>
  import('@/modules/nomina/pages/NovedadPage')
);

const PrestacionesPage = React.lazy(() =>
  import('@/modules/nomina/pages/PrestacionesPage')
);

const LiquidacionPrestacionesPage = React.lazy(() =>
  import('@/modules/nomina/pages/LiquidacionPrestacionesPage')
);

const PrestacionesPagosPage = React.lazy(() =>
  import('@/modules/nomina/pages/PrestacionesPagosPage')
);

const RetroactivosPage = React.lazy(() =>
  import('@/modules/nomina/pages/RetroactivosPage')
);

const MatrizPilaPage = React.lazy(() =>
  import('@/modules/nomina/pages/MatrizPilaPage')
);

const PlanillasPage = React.lazy(() =>
  import('@/modules/nomina/pages/PlanillasPage')
);

const ConfiguracionNominaPage = React.lazy(() =>
  import('@/modules/nomina/pages/ConfiguracionNominaPage')
);

const LiquidacionesDetallePage = React.lazy(() =>
  import('@/modules/nomina/pages/LiquidacionesDetallePage')
);

const SimuladorProyeccionPage = React.lazy(() =>
  import('@/modules/nomina/pages/SimuladorProyeccionPage')
);

const ConfiguracionRubrosPage = React.lazy(() =>
  import('@/modules/nomina/pages/ConfiguracionRubrosPage')
);

const ProrrateoCentroCostosPage = React.lazy(() =>
  import('@/modules/nomina/pages/ProrrateoCentroCostosPage')
);

const NominaElectronicaPage = React.lazy(() =>
  import('@/modules/nomina/pages/NominaElectronicaPage')
);

// Componente de carga
const LoadingFallback: React.FC<{ text?: string }> = ({ text = 'Cargando...' }) => (
  <div className="flex items-center justify-center min-h-[400px]">
    <div className="text-center">
      <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-gesprecon-primary-600 border-r-transparent mb-4"></div>
      <p className="text-gesprecon-neutral-600">{text}</p>
    </div>
  </div>
);

/**
 * Rutas del módulo de Nómina
 */
export const NominaRoutes: React.FC = () => {
  return (
    <Routes>
      {/* Dashboard principal de nómina */}
      <Route
        index
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Dashboard de Nómina..." />}>
            <NominaDashboard />
          </React.Suspense>
        }
      />

      {/* Gestión de Empleados */}
      <Route
        path="empleados"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Gestión de Empleados..." />}>
            <EmpleadoManagementPage />
          </React.Suspense>
        }
      />

      {/* Periodos de Nómina */}
      <Route
        path="liquidacion"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Liquidación de Nómina..." />}>
            <PeriodoNominaPage />
          </React.Suspense>
        }
      />

      {/* Novedades de Nómina */}
      <Route
        path="novedades"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Novedades..." />}>
            <NovedadPage />
          </React.Suspense>
        }
      />

      {/* Hub de Prestaciones Sociales Individuales */}
      <Route
        path="prestaciones"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Prestaciones Sociales..." />}>
            <PrestacionesPage />
          </React.Suspense>
        }
      />

      {/* Nueva liquidación individual */}
      <Route
        path="prestaciones/liquidar"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando formulario de liquidación..." />}>
            <LiquidacionPrestacionesPage />
          </React.Suspense>
        }
      />

      {/* Gestión de pagos individuales de una liquidación EN_PAGO */}
      <Route
        path="prestaciones/:id/pagos"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando pagos..." />}>
            <PrestacionesPagosPage />
          </React.Suspense>
        }
      />

      {/* Cálculo de Retroactivos */}
      <Route
        path="retroactivos"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Cálculo de Retroactivos..." />}>
            <RetroactivosPage />
          </React.Suspense>
        }
      />

      {/* Matriz PILA */}
      <Route
        path="pila"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Matriz PILA..." />}>
            <MatrizPilaPage />
          </React.Suspense>
        }
      />

      {/* Planillas N – Retroactivos */}
      <Route
        path="planillas"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Planillas N..." />}>
            <PlanillasPage />
          </React.Suspense>
        }
      />

      {/* Configuración de Nómina */}
      <Route
        path="configuracion"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Configuración..." />}>
            <ConfiguracionNominaPage />
          </React.Suspense>
        }
      />

      {/* Detalle de liquidación por período */}
      <Route
        path="liquidacion/:periodId"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Detalle de Liquidación..." />}>
            <LiquidacionesDetallePage />
          </React.Suspense>
        }
      />

      {/* Simulador de Proyección de Costos PILA */}
      <Route
        path="simulador"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Simulador PILA..." />}>
            <SimuladorProyeccionPage />
          </React.Suspense>
        }
      />

      {/* Configuración de Rubros Presupuestales para Nómina */}
      <Route
        path="configuracion-rubros"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Rubros Presupuestales..." />}>
            <ConfiguracionRubrosPage />
          </React.Suspense>
        }
      />

      {/* Prorrateo Centros de Costos (EICE) */}
      <Route
        path="prorrateo-cc"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Prorrateo CC..." />}>
            <ProrrateoCentroCostosPage />
          </React.Suspense>
        }
      />

      {/* Nómina Electrónica DIAN */}
      <Route
        path="electronica"
        element={
          <React.Suspense fallback={<LoadingFallback text="Cargando Nómina Electrónica..." />}>
            <NominaElectronicaPage />
          </React.Suspense>
        }
      />
    </Routes>
  );
};
