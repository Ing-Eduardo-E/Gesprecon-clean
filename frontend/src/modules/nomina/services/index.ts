/**
 * Exportaciones de servicios para el módulo de Nómina
 * Sistema de Nómina para entidades públicas colombianas
 */

// Servicios principales
export { empleadoService } from './empleadoService';
export { 
  novedadService, 
  deduccionFijaService, 
  prestamoService, 
  embargoService 
} from './novedadService';
export { 
  periodoNominaService, 
  nominaEmpleadoService 
} from './periodoNominaService';
export { 
  liquidacionPrestacionesService,
  controlVacacionesService,
  solicitudVacacionesService,
  retroactivoService,
} from './prestacionesService';
export { reportesService } from './reportesService';
// Servicio de entidades de seguridad social enriquecidas (con PILA, NIT, regional)
export { entidadesSeguridadSocialService } from './entidadesSeguridadSocialService';

export { 
  catalogosService,
  epsService,
  fondoPensionService,
  fondoCesantiasService,
  cajaCompensacionService,
  arlService,
  bancoNominaService,
  configuracionNominaService,
  parametrosAnualesService,
} from './catalogosService';
// ========================================
// SERVICIOS DE NÓMINA ELECTRÓNICA DIAN
// ========================================
export { nominaElectronicaService } from './nominaElectronicaService';