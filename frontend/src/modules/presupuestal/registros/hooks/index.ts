/**
 * Hooks para gestión de Registros Presupuestales
 * Exportaciones centralizadas para fácil importación
 */

export {
  useRPs,
  useRP,
  useEstadisticasRP,
  useCDPsDisponibles,
  useCrearRP,
  useActualizarRP,
  useExpedirRP,
  useAnularRP,
  useEliminarRP,
  useCronogramaPagos,
  useSimularLiberacion,
  useLiberarDiferencias,
  useDiferenciasPendientes,
  useLiberarDiferenciasMasivo,
  useGenerarObligacion
} from './useRPs'

export {
  useImportarRPExcel,
  useDescargarPlantillaRP
} from './useImportarRP'

export { useExportarRPs } from './useExportarRPs'
export { useRegistrosPageState } from './useRegistrosPageState'