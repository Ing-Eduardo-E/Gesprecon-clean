/**
 * Exportaciones de formularios presupuestales
 */

export { ConsultaGastosForm } from './ConsultaGastosForm'
export { ConsultaIngresosForm } from './ConsultaIngresosForm'
export { default as FormularioRubroInline } from './FormularioRubroInline'
export { default as TablaRubros } from './TablaRubros'
export { default as GestionRubrosForm } from './GestionRubrosForm'
export { default as CreacionPresupuestos } from './CreacionPresupuestos'
export { default as FormularioPresupuestoGastos } from './FormularioPresupuestoGastos'
export { default as FormularioPresupuestoIngresos } from './FormularioPresupuestoIngresos'
export { default as TablaPresupuestoDisponibilidad } from './TablaPresupuestoDisponibilidad'  // ✅ COMPONENTE PRINCIPAL
// FormularioModificacionPresupuestal movido a ../../../modificaciones/components/forms/
// VisualizarModificacion movido a ../../../modificaciones/components/forms/
// FormularioAprobacion movido a ../../../modificaciones/components/
export { default as FormularioReportesPresupuestales } from './FormularioReportesPresupuestales'  // ✅ COMPONENTE REPORTES
// ModificacionesIngresos movido a ../../../modificaciones/components/forms/
// ModificacionesGastos movido a ../../../modificaciones/components/forms/
export { ResumenPresupuestalGastos } from './ResumenPresupuestalGastos'
export { TablaRubrosGastos } from './TablaRubrosGastos'
export { FormularioCuentasFinalesGastos } from './FormularioCuentasFinalesGastos'
// FormularioRubroSimple.tsx -> ELIMINADO, reemplazado por FormularioRubroInline.tsx (más compacto)
// CreacionRubros.tsx -> ELIMINADO, funcionalidad integrada en TablaRubros.tsx
// CreacionRubrosIngresosForm eliminado - duplicado
// FormularioRubrosMejorado eliminado - duplicado