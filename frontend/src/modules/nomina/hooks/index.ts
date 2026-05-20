/**
 * Exportaciones de hooks para el módulo de Nómina
 * Sistema de Nómina para entidades públicas colombianas
 */

// Hooks de empleados
export * from './useEmpleados';
export { useEmpleado } from './useEmpleado';
export { useEmpleadoMutation } from './useEmpleadoMutation';

// Hooks de catálogos
export * from './useCatalogos';
export { useCatalogosNomina } from './useCatalogosNomina';

// Hooks de novedades
export { useNovedades } from './useNovedades';

// Hooks de períodos y nómina
export { useNominaPeriodos, type NominaPeriodo } from './useNominaPeriodos';

// Hooks de vacaciones y prestaciones
export { useVacaciones } from './useVacaciones';
export {
  prestacionesQueryKeys,
  useHistorialLiquidaciones,
  useDetalleLiquidacion,
  useSimularLiquidacion,
  useCrearLiquidacion,
  useEliminarLiquidacion,
} from './usePrestaciones';

// Hooks de reportes
export { useReportes } from './useReportes';

// Hooks utilitarios
export { useLazyLoad } from './useLazyLoad';

// Hooks de entidades de seguridad social (EPS, AFP, CCF, ARL, Cesantías)
export {
  useEPS,
  useAFP,
  useFondosCesantias,
  useCajasCompensacion,
  useARL,
} from './useEntidadesSeguridadSocial';

// Hooks de nómina electrónica DIAN
export {
  useDocumentosNE,
  useDocumentoNEDetalle,
  useConfigNE,
  useEstadisticasNE,
  useNEOperaciones,
  useNominaElectronica,
} from './useNominaElectronica';
