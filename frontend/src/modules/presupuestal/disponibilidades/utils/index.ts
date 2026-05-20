/**
 * Exportaciones centralizadas de utilidades CDP
 * Facilita importaciones desde otros módulos
 */

// Utilidades de formato de moneda
export {
  formatearValor,
  formatearNumero,
  parsearValorFormateado,
  esValorValidoCDP,
  redondearValor,
  calcularDiferencia
} from './formatoCurrency'

// Utilidades de validación
export {
  validarFormularioCDP,
  validarVigenciaFiscal,
  validarRubrosYValores,
  validarTextoMinimo,
  validarDiasVigencia,
  puedeEditarseCDP,
  puedeAnularseCDP,
  validarFecha,
  validarFechaNoAnterior,
  calcularFechaVencimiento,
  estaProximoAVencer,
  type ErroresValidacion
} from './validacionesCDP'

// Utilidades de cálculos
export {
  sumarValores,
  sumarDetallesMultirrubro,
  calcularDisponibilidad,
  calcularEstadisticasCDPs,
  calcularPorcentajeEjecucion,
  calcularDiferenciaPorcentual,
  validarSumaMultirrubro,
  distribuirValorProporcional,
  aplicarPorcentaje,
  calcularDiasTranscurridos,
  type DisponibilidadCalculada
} from './calculos'

// Utilidades existentes
export * from './transformarDatosReporte'
export * from './detectarTipoOperacion'
export * from './listaCdpUtils'