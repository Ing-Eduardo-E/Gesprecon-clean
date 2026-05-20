/**
 * Exportaciones principales del módulo presupuestal
 * Punto de entrada único - TODO relacionado con presupuesto está aquí
 * Incluye componentes, páginas, hooks, servicios y tipos
 * 
 * NOTA: Módulos adicionales (CDP, RP, OP, PP, CE) temporalmente deshabilitados
 * para resolver errores de imports. Solo módulo PRESUPUESTO activo.
 */

// ===== FUNCIONALIDAD EXISTENTE =====
// Funciones de cálculos jerárquicos reutilizables
export * from './shared/utils/calculosJerarquicos'

// Páginas principales del módulo
export { RubrosPresupuestalesPage } from './presupuesto/pages/RubrosPresupuestalesPage'

// ===== PÁGINAS DE DOCUMENTOS PRESUPUESTALES =====
// CDP - Certificado de Disponibilidad Presupuestal
export { DisponibilidadesPage } from './disponibilidades'

// RP - Registro Presupuestal
// ✅ ACTIVADO - Módulo de Registros Presupuestales
export { RegistrosPresupuestalesPage } from './registros'

// OP - Obligación Presupuestal
// ✅ ACTIVADO - Módulo de Obligaciones Presupuestales
export { ObligacionesPresupuestalesPage } from './obligaciones'

// PP - Pago Presupuestal
// ✅ ACTIVADO - Módulo de Pagos Presupuestales
export { PagosPresupuestalesPage } from './pagos'
export { PACPage } from './pagos/pages/PACPage'

// Reservas Presupuestales y Cuentas por Pagar - Art. 89 D.111/96
export { ReservasPresupuestalesPage } from './reservas'



// ===== COMPONENTES DE GESTIÓN DE PRESUPUESTOS =====
// Formularios para embeber en dashboard principal
export { ConsultaIngresosForm } from './presupuesto/components/forms/ConsultaIngresosForm'
export { ConsultaGastosForm } from './presupuesto/components/forms/ConsultaGastosForm'
export { GestionRubrosForm } from './presupuesto/components/forms/GestionRubrosForm'

// ===== FORMULARIOS DE DOCUMENTOS PRESUPUESTALES =====


// Componentes UI
export { TablaCatalogos } from './presupuesto/components/ui/TablaCatalogos'
export { ResumenPresupuestal } from './presupuesto/components/ui/ResumenPresupuestal'

// Responsables de documentos
export { ResponsablesPage } from './responsables'

// ===== MODIFICACIONES PRESUPUESTALES =====
// Módulo de gestión de modificaciones presupuestales (adiciones, reducciones, créditos, etc.)
export { ModificacionesPresupuestalesPage } from './modificaciones'

// Componentes de formularios refactorizados
export { CamposFormularioRubro, IndicadoresCatalogo } from './presupuesto/components/ui'


// Hooks
export {
  useCatalogos,
  useEstadoCatalogos,
  useTiposDisponibles
} from './hooks/useCatalogos'
export { useRubros } from './hooks/useRubros'
export { useResumenPresupuestal } from './hooks/useResumenPresupuestal'

// ===== DOCUMENTOS PRESUPUESTALES - TIPOS =====
// CDP - Certificado de Disponibilidad Presupuestal
export type { DisponibilidadPresupuestal, CDPFormData } from './disponibilidades/types/cdp.types'
export { EstadoCDP, TipoOperacionCDP, ESTADO_CDP_COLORS } from './disponibilidades/types/cdp.types'

// RP - Registro Presupuestal
// ✅ ACTIVADO - Tipos de Registros Presupuestales
export type { RP, CrearRPData } from './registros/types/rp.types'
export { EstadoRP, TipoContrato } from './registros/types/rp.types'

// OP - Obligación Presupuestal
// ✅ ACTIVADO - Tipos de Obligaciones Presupuestales
export type { OP, CrearOPData } from './obligaciones/types/op.types'
export { EstadoOP, COLORES_ESTADO_OP } from './obligaciones/types/op.types'

// PP - Pago Presupuestal
// ✅ ACTIVADO - Tipos de Pagos Presupuestales
export type { PP, CrearPPData } from './pagos/types/pp.types'
export { EstadoPP, MedioPago, COLORES_ESTADO_PP } from './pagos/types/pp.types'

// Reservas Presupuestales - Tipos
export type { ReservaPresupuestal, ResumenReservas } from './reservas/types/reserva.types'
export { TipoReserva, EstadoReserva, TipoGastoReserva } from './reservas/types/reserva.types'



// Hooks refactorizados del formulario
export { useFormularioRubroInline } from './hooks/useFormularioRubroInline'
export { useBusquedaCatalogo } from './hooks/useBusquedaCatalogo'

// Servicios principales
export { catalogosService } from './services/catalogosService'
export { rubrosService } from './presupuesto/services/rubrosService'

// Tipos y interfaces principales
export type {
  CatalogoPresupuestal,
  CatalogosResponse,
  EmpresaInfo,
  UsuarioContexto,
  ConsultaCatalogosProps,
  EstadoCarga,
  RubroPresupuestal,
  CrearRubroData,
  BusquedaCatalogoResponse,
  CreacionRubrosFormProps
} from './shared/types/presupuestal.types'

export {
  TipoEmpresa,
  TipoPresupuesto,
  TipoCuenta
} from './shared/types/presupuestal.types'

// ===== SUBMÓDULO PRESUPUESTOS =====
// Exportación del submódulo completo para gestión de presupuestos
export * from './presupuesto'

// ===== MÓDULO DE REPORTES =====
// 🚧 TEMPORALMENTE DESHABILITADO - Depende de módulos deshabilitados
// Sistema completo de generación de reportes presupuestales en PDF
// export * from './reportes'

// Exportaciones principales de reportes para fácil acceso
// export { 
//   reporteCDPService,
//   solicitudCDPService,
//   configuracionEmpresaService,
//   VistaPreviewCDP,
//   valorEnLetras,
//   formatearMoneda,
//   numeroALetras
// } from './reportes'