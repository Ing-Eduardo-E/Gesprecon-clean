import React from 'react';
import { Routes, Route } from 'react-router-dom';

const ConfiguracionPage = React.lazy(() =>
  import('@/modules/configuracion/pages/ConfiguracionPage')
);

const CentrosCostosPage = React.lazy(() =>
  import('@/modules/configuracion/pages/CentrosCostosPage')
);

const InformacionEntidadPage = React.lazy(() =>
  import('@/modules/configuracion/pages/InformacionEntidadPage')
);

const ResponsablesConfigPage = React.lazy(() =>
  import('@/modules/configuracion/pages/ResponsablesConfigPage')
);

const DiasHabilesPage = React.lazy(() =>
  import('@/modules/configuracion/pages/DiasHabilesPage')
)

const EstampillasPage = React.lazy(() =>
  import('@/modules/configuracion/pages/EstampillasPage')
);

const RetencionesPage = React.lazy(() =>
  import('@/modules/configuracion/pages/RetencionesPage')
);

const Spinner: React.FC = () => (
  <div className='flex items-center justify-center min-h-[400px]'>
    <div className='h-8 w-8 animate-spin rounded-full border-4 border-primary border-r-transparent' />
  </div>
);

const Wrap: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <React.Suspense fallback={<Spinner />}>{children}</React.Suspense>
);

export const ConfiguracionRoutes: React.FC = () => (
  <Routes>
    <Route
      index
      element={<Wrap><ConfiguracionPage /></Wrap>}
    />
    <Route
      path='entidad'
      element={<Wrap><InformacionEntidadPage /></Wrap>}
    />
    <Route
      path='responsables'
      element={<Wrap><ResponsablesConfigPage /></Wrap>}
    />
    <Route
      path='centros-costos'
      element={<Wrap><CentrosCostosPage /></Wrap>}
    />
    <Route
      path='dias-habiles'
      element={<Wrap><DiasHabilesPage /></Wrap>}
    />
    <Route
      path='estampillas'
      element={<Wrap><EstampillasPage /></Wrap>}
    />
    <Route
      path='retenciones'
      element={<Wrap><RetencionesPage /></Wrap>}
    />
  </Routes>
);
