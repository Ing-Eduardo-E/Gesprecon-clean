// Modulo Configuracion - GESPRECON
// Exportaciones publicas del modulo

// Paginas
export { ConfiguracionPage } from './pages/ConfiguracionPage';
export { CentrosCostosPage } from './pages/CentrosCostosPage';
export { InformacionEntidadPage } from './pages/InformacionEntidadPage';
export { ResponsablesConfigPage } from './pages/ResponsablesConfigPage';
export { DiasHabilesPage } from './pages/DiasHabilesPage';

// Componentes
export { DistribucionPorcentajesForm } from './components/DistribucionPorcentajesForm';
export { FechaHabilPicker } from './components/FechaHabilPicker';

// Hooks
export {
  useCentrosCostoCatalogo,
  useServiciosPublicos,
  useDistribucionVigencia,
  useGuardarDistribucion,
  useCopiarDistribucionVigencia,
} from './hooks/useCentrosCostos';

export { default as useResponsablesConfig } from './hooks/useResponsablesConfig';
export type { Responsable, UseResponsablesConfigReturn } from './hooks/useResponsablesConfig';

// Hooks de días hábiles
export {
  useFestivosNacionales,
  useTodosFestivos,
  useFestivosEmpresa,
  useCalendarioMes,
  useCreateFestivoEmpresa,
  useUpdateFestivoEmpresa,
  useDeleteFestivoEmpresa,
  festivoKeys,
} from './hooks/useFestivos';

export {
  useValidarFecha,
  useCalcularDiasHabiles,
  useContarDiasHabiles,
  useFechaHabilValidator,
  useDiasSemana,
  useFinDeSemana,
  diasHabilesKeys,
} from './hooks/useDiasHabiles';

// Servicios
export { centrosCostosService } from './services/centrosCostosService';
export { festivoService } from './services/festivoService';

// Tipos
export type {
  TipoEntidad,
  CodigoCentroCosto,
  CentroCostoCatalogo,
  CentroCostoCatalogoRaw,
  DistribucionItem,
  DistribucionResumen,
  GuardarDistribucionPayload,
} from './types/centrosCostos.types';

export { NOMBRE_CENTRO, COLOR_CENTRO, BADGE_COLOR_CENTRO } from './types/centrosCostos.types';

// Tipos de festivos
export type * from './types/festivo.types';
