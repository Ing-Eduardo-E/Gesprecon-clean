/**
 * Utilidades específicas para el módulo RP
 * Funciones de validación, formateo y lógica de negocio
 * Reutiliza funciones compartidas según reglas CLAUDE.md
 */

import type { RP } from '../types/rp.types'
import { EstadoRP, TipoContrato, ModalidadSeleccion, TIPOS_NO_CONTRACTUALES, esTipoNomina } from '../types/rp.types'
import { 
  formatearMonedaColombiana, 
  formatearFechaColombiana, 
  formatearFechaHoraColombiana,
  getColoresEstadoDocumento,
  getColorTipoContrato
} from '../../shared/formattersRP'

export class RPValidators {
  /**
   * Valida si un RP puede ser editado
   * Sistema inteligente de edición según dependencias
   */
  static puedeEditar(rp: RP): boolean {
    // 1. Solo se puede editar si está en estado BORRADOR
    if (rp.estado !== 'BORRADOR') return false
    
    // 2. No puede estar anulado
    if (rp.anulado) return false
    
    // 3. Debe estar en vigencia actual o siguiente
    const vigenciaActual = new Date().getFullYear()
    if (rp.vigencia_fiscal < vigenciaActual - 1) return false
    
    // 4. Si pasa todas las validaciones, puede editarse
    return true
  }

  /**
   * Determina el nivel de edición permitido según documentos derivados
   */
  static getNivelEdicion(rp: RP): 'completo' | 'parcial' | 'solo_observaciones' {
    if (rp.anulado) return 'solo_observaciones'
    
    // Nivel completo: Sin obligaciones generadas
    if (!rp.numero_obligaciones || rp.numero_obligaciones === 0) {
      return 'completo'
    }
    
    // TODO: Verificar si tiene pagos ejecutados cuando se implemente
    // Por ahora, si tiene obligaciones pero no sabemos de pagos, es parcial
    return 'parcial'
  }

  /**
   * Valida si un campo específico puede ser editado
   */
  static puedeEditarCampo(rp: RP, campo: string): boolean {
    const nivel = RPValidators.getNivelEdicion(rp)
    
    // No hay campos informativos siempre editables en el modelo actual
    
    // Campos de edición parcial (sin impacto en cronograma)
    const camposParciales = [
      'numero_contrato', 
      'fecha_contrato'
    ]
    if (nivel === 'parcial' && camposParciales.includes(campo)) return true
    
    // Campos de edición completa (pueden impactar cronograma)
    const camposCompletos = [
      'plazo_ejecucion',
      'duracion_meses', 
      'modalidad_pago',
      'tiene_anticipo',
      'valor_anticipo',
      'porcentaje_anticipo',
      'beneficiario',
      'tipo_contrato',
      'modalidad_seleccion'
    ]
    if (nivel === 'completo' && camposParciales.concat(camposCompletos).includes(campo)) {
      return true
    }
    
    return false
  }

  /**
   * Analiza el impacto de cambios propuestos
   */
  static analizarImpacto(rp: RP, cambios: Record<string, unknown>): {
    requiere_desvinculacion: boolean
    documentos_afectados: string[]
    campos_cronograma: string[]
    nivel_riesgo: 'bajo' | 'medio' | 'alto'
  } {
    const camposQueAfectanCronograma = [
      'plazo_ejecucion', 
      'duracion_meses',
      'modalidad_pago', 
      'tiene_anticipo', 
      'valor_anticipo'
    ]
    
    const campos_cronograma = Object.keys(cambios).filter(campo => 
      camposQueAfectanCronograma.includes(campo)
    )
    
    const documentos_afectados: string[] = []
    let requiere_desvinculacion = false
    
    // Si hay cambios que afectan cronograma y ya hay obligaciones
    if (campos_cronograma.length > 0 && rp.numero_obligaciones && rp.numero_obligaciones > 0) {
      requiere_desvinculacion = true
      documentos_afectados.push(`${rp.numero_obligaciones} Obligaciones`)
      
      // TODO: Agregar análisis de PPs y CEs cuando se implementen
    }
    
    // DEBUG: Para RPs sin obligaciones, no requerir desvinculación
    if (!rp.numero_obligaciones || rp.numero_obligaciones === 0) {
      requiere_desvinculacion = false
    }
    
    const nivel_riesgo = requiere_desvinculacion ? 'alto' : 
                        campos_cronograma.length > 0 ? 'medio' : 'bajo'
    
    return {
      requiere_desvinculacion,
      documentos_afectados,
      campos_cronograma,
      nivel_riesgo
    }
  }

  /**
   * Valida si un RP puede ser comprometido
   */
  static puedeComprometer(rp: RP): boolean {
    return rp.estado === EstadoRP.BORRADOR
  }

  /**
   * Valida si un RP puede ser anulado
   */
  static puedeAnular(rp: RP): boolean {
    return (rp.estado === EstadoRP.BORRADOR || rp.estado === EstadoRP.EXPEDIDO)
  }

  /**
   * Valida si un RP puede generar obligaciones
   */
  static puedeGenerarObligaciones(rp: RP): boolean {
    return rp.estado === EstadoRP.EXPEDIDO
  }

  /**
   * Valida si un RP puede liberar diferencias
   * Solo si está en EXPEDIDO y tiene diferencias positivas pendientes
   */
  static puedeLiberarDiferencias(rp: RP): boolean {
    // Solo se puede liberar en estado EXPEDIDO
    if (rp.estado !== EstadoRP.EXPEDIDO) {
      return false
    }

    // No puede estar anulado
    if (rp.anulado) {
      return false
    }

    // Debe tener diferencias positivas por liberar
    // Usar el campo valor_diferencia que el backend actualiza a 0 después de liberar
    if (!rp.valor_diferencia || rp.valor_diferencia <= 0) {
      return false
    }

    return true
  }
}

export class RPFormatters {
  /**
   * Formatea un valor monetario en formato colombiano
   * Reutiliza función compartida
   */
  static formatearValor(valor: number): string {
    return formatearMonedaColombiana(valor)
  }

  /**
   * Formatea una fecha en formato colombiano
   * Reutiliza función compartida
   */
  static formatearFecha(fecha: string): string {
    return formatearFechaColombiana(fecha)
  }

  /**
   * Formatea una fecha y hora en formato colombiano
   * Reutiliza función compartida
   */
  static formatearFechaHora(fecha: string): string {
    return formatearFechaHoraColombiana(fecha)
  }
}

export class RPCalculators {
  /**
   * Calcula el porcentaje de ejecución de un RP
   */
  static calcularPorcentajeEjecucion(valorTotal: number, valorEjecutado: number): number {
    if (valorTotal <= 0) return 0
    return Math.round((valorEjecutado / valorTotal) * 100)
  }

  /**
   * Calcula la diferencia entre CDP y contrato
   */
  static calcularDiferenciaCDP(valorCDP: number, valorContrato: number): number {
    return valorCDP - valorContrato
  }

  /**
   * Calcula retenciones automáticas según tipo de contrato
   */
  static calcularRetenciones(valorContrato: number, tipoContrato: TipoContrato) {
    const porcentajes = {
      retencionFuente: RPCalculators.getPorcentajeRetencionFuente(tipoContrato),
      retencionIVA: 15, // 15% estándar
      retencionICA: 1.0 // 1% estándar
    }

    return {
      retencionFuente: (valorContrato * porcentajes.retencionFuente) / 100,
      retencionIVA: (valorContrato * porcentajes.retencionIVA) / 100,
      retencionICA: (valorContrato * porcentajes.retencionICA) / 100,
      valorNeto: valorContrato - (
        (valorContrato * porcentajes.retencionFuente) / 100 +
        (valorContrato * porcentajes.retencionIVA) / 100 +
        (valorContrato * porcentajes.retencionICA) / 100
      )
    }
  }

  private static getPorcentajeRetencionFuente(tipoContrato: TipoContrato): number {
    const porcentajes = {
      [TipoContrato.PRESTACION_SERVICIOS]: 11,
      [TipoContrato.CONSULTORIA]: 11,
      [TipoContrato.ARRENDAMIENTO]: 3.5,
      [TipoContrato.SUMINISTRO]: 2.5,
      [TipoContrato.OBRA_PUBLICA]: 2,
      [TipoContrato.CONCESION]: 2,
      [TipoContrato.INTERADMINISTRATIVO]: 0
    }
    return porcentajes[tipoContrato as keyof typeof porcentajes] || 11
  }
}

export class RPHelpers {
  /**
   * Obtiene el color CSS para un estado de RP
   * Reutiliza función compartida
   */
  static getColorEstado(estado: EstadoRP): string {
    return getColoresEstadoDocumento(estado)
  }

  /**
   * Obtiene el color CSS para un tipo de contrato
   * Reutiliza función compartida
   */
  static getColorTipoContrato(tipo: TipoContrato): string {
    return getColorTipoContrato(tipo)
  }

  /**
   * Obtiene la etiqueta de un tipo de contrato
   */
  static getEtiquetaTipoContrato(tipo: TipoContrato): string {
    const etiquetas = {
      [TipoContrato.PRESTACION_SERVICIOS]: 'Prestación de Servicios',
      [TipoContrato.OBRA_PUBLICA]: 'Obra Pública',
      [TipoContrato.SUMINISTRO]: 'Suministro',
      [TipoContrato.CONSULTORIA]: 'Consultoría',
      [TipoContrato.CONCESION]: 'Concesión',
      [TipoContrato.INTERADMINISTRATIVO]: 'Interadministrativo',
      [TipoContrato.ARRENDAMIENTO]: 'Arrendamiento'
    }
    return etiquetas[tipo as keyof typeof etiquetas] || tipo
  }

  /**
   * Obtiene la etiqueta de una modalidad de selección
   */
  static getEtiquetaModalidadSeleccion(modalidad: ModalidadSeleccion): string {
    const etiquetas = {
      [ModalidadSeleccion.LICITACION_PUBLICA]: 'Licitación Pública',
      [ModalidadSeleccion.SELECCION_ABREVIADA]: 'Selección Abreviada',
      [ModalidadSeleccion.CONCURSO_MERITOS]: 'Concurso de Méritos',
      [ModalidadSeleccion.MINIMA_CUANTIA]: 'Mínima Cuantía',
      [ModalidadSeleccion.CONTRATACION_DIRECTA]: 'Contratación Directa',
      [ModalidadSeleccion.SUBASTA_INVERSA]: 'Subasta Inversa',
      [ModalidadSeleccion.REGIMEN_ESPECIAL]: 'Régimen Especial',
      [ModalidadSeleccion.OTRA_MODALIDAD]: 'Otra Modalidad'
    }
    return etiquetas[modalidad as keyof typeof etiquetas] || modalidad
  }

  /**
   * Genera un número de RP automático
   */
  static generarNumeroRP(vigencia: number, secuencia: number): string {
    return `RP-${vigencia}-${secuencia.toString().padStart(4, '0')}`
  }

  /**
   * Determina si un tipo de contrato es no contractual
   */
  static esTipoNoContractual(tipo: TipoContrato): boolean {
    return TIPOS_NO_CONTRACTUALES.has(tipo)
  }

  /**
   * Determina si un tipo es nómina o seguridad social
   */
  static esTipoNominaOSeguridad(tipo: TipoContrato): boolean {
    return esTipoNomina(tipo)
  }

  /**
   * Obtiene el tipo de compromiso según el tipo de contrato
   */
  static getTipoCompromiso(tipo: TipoContrato): 'CONTRACTUAL' | 'NO_CONTRACTUAL' {
    return TIPOS_NO_CONTRACTUALES.has(tipo) ? 'NO_CONTRACTUAL' : 'CONTRACTUAL'
  }
}

// Exportación unificada como objeto, no como clases
export const RPUtils = {
  // Validadores
  puedeEditar: RPValidators.puedeEditar,
  getNivelEdicion: RPValidators.getNivelEdicion,
  puedeEditarCampo: RPValidators.puedeEditarCampo,
  analizarImpacto: RPValidators.analizarImpacto,
  puedeComprometer: RPValidators.puedeComprometer,
  puedeAnular: RPValidators.puedeAnular,
  puedeGenerarObligaciones: RPValidators.puedeGenerarObligaciones,
  puedeLiberarDiferencias: RPValidators.puedeLiberarDiferencias,
  
  // Formateadores
  formatearValor: RPFormatters.formatearValor,
  formatearFecha: RPFormatters.formatearFecha,
  formatearFechaHora: RPFormatters.formatearFechaHora,
  
  // Calculadores
  calcularPorcentajeEjecucion: RPCalculators.calcularPorcentajeEjecucion,
  calcularDiferenciaCDP: RPCalculators.calcularDiferenciaCDP,
  calcularRetenciones: RPCalculators.calcularRetenciones,
  
  // Helpers
  getColorEstado: RPHelpers.getColorEstado,
  getEtiquetaTipoContrato: RPHelpers.getEtiquetaTipoContrato,
  getEtiquetaModalidadSeleccion: RPHelpers.getEtiquetaModalidadSeleccion,
  generarNumeroRP: RPHelpers.generarNumeroRP,
  esTipoNoContractual: RPHelpers.esTipoNoContractual,
  esTipoNominaOSeguridad: RPHelpers.esTipoNominaOSeguridad,
  getTipoCompromiso: RPHelpers.getTipoCompromiso
}
/**
 * Utilidades para manejo de fechas en zona horaria de Bogotá
 * Evita problemas de conversión UTC que causan retroceso de días
 */
export class DateUtils {
  /**
   * Parsea una fecha en formato YYYY-MM-DD a Date en zona horaria local
   * Evita interpretación como UTC que causa cambios de fecha
   * @param dateString - Fecha en formato YYYY-MM-DD
   * @returns Date object en zona horaria local
   */
  static parseLocalDate(dateString: string): Date {
    if (!dateString) return new Date()
    const [year, month, day] = dateString.split('-').map(Number)
    return new Date(year, month - 1, day) // month es 0-indexed
  }

  /**
   * Formatea una Date a string YYYY-MM-DD sin conversión de zona horaria
   * @param date - Date object
   * @returns String en formato YYYY-MM-DD
   */
  static formatLocalDate(date: Date): string {
    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    const day = String(date.getDate()).padStart(2, '0')
    return `${year}-${month}-${day}`
  }

  /**
   * Obtiene la fecha actual en zona horaria de Bogotá (UTC-5)
   * @returns String en formato YYYY-MM-DD
   */
  static getTodayBogota(): string {
    const now = new Date()
    // Ajustar a zona horaria de Bogotá (UTC-5)
    const bogotaTime = new Date(now.toLocaleString('en-US', { timeZone: 'America/Bogota' }))
    return this.formatLocalDate(bogotaTime)
  }

  /**
   * Calcula fecha fin desde fecha inicio y duración en meses
   * @param fechaInicio - Fecha de inicio en formato YYYY-MM-DD
   * @param duracionMeses - Duración en meses
   * @returns Fecha fin en formato YYYY-MM-DD (último día del período)
   */
  static calcularFechaFin(fechaInicio: string, duracionMeses: number): string {
    if (!fechaInicio || !duracionMeses) {
      return ''
    }
    
    const fecha = this.parseLocalDate(fechaInicio)
    fecha.setMonth(fecha.getMonth() + duracionMeses)
    fecha.setDate(fecha.getDate() - 1) // Último día del período
    return this.formatLocalDate(fecha)
  }

  /**
   * Calcula los días de diferencia entre dos fechas
   * @param fechaInicio - Fecha de inicio en formato YYYY-MM-DD
   * @param fechaFin - Fecha fin en formato YYYY-MM-DD
   * @returns Número de días entre las fechas
   */
  static calcularDiasEntreFechas(fechaInicio: string, fechaFin: string): number {
    const inicio = this.parseLocalDate(fechaInicio)
    const fin = this.parseLocalDate(fechaFin)
    
    // Calcular diferencia en milisegundos y convertir a días
    const diferenciaMs = fin.getTime() - inicio.getTime()
    const dias = Math.ceil(diferenciaMs / (1000 * 60 * 60 * 24))
    
    return dias
  }

  /**
   * Calcula los meses de diferencia entre dos fechas (redondeado a entero)
   * Regla especial: Si el contrato inicia en los primeros 10 días del mes
   * y termina en el último día de un mes, el mes inicial cuenta como completo
   * @param fechaInicio - Fecha de inicio en formato YYYY-MM-DD
   * @param fechaFin - Fecha fin en formato YYYY-MM-DD
   * @returns Número de meses (entero) entre las fechas
   */
  static calcularMesesEntreFechas(fechaInicio: string, fechaFin: string): number {
    const inicio = this.parseLocalDate(fechaInicio)
    const fin = this.parseLocalDate(fechaFin)
    
    // Calcular diferencia básica en meses
    const mesesDiferencia = (fin.getFullYear() - inicio.getFullYear()) * 12 + (fin.getMonth() - inicio.getMonth())
    
    // Verificar si aplica la regla especial:
    // 1. Contrato inicia en los primeros 10 días del mes
    const iniciaEnPrimeros10Dias = inicio.getDate() <= 10
    
    // 2. Contrato termina en el último día del mes
    const ultimoDiaDelMes = new Date(fin.getFullYear(), fin.getMonth() + 1, 0).getDate()
    const terminaEnUltimoDia = fin.getDate() === ultimoDiaDelMes
    
    // Si aplica la regla especial, contar el mes completo
    if (iniciaEnPrimeros10Dias && terminaEnUltimoDia) {
      // Sumar 1 para contar el mes inicial como completo
      return mesesDiferencia + 1
    }
    
    // Si no aplica la regla especial, usar la lógica normal
    const diasDiferencia = fin.getDate() - inicio.getDate()
    
    // Si la diferencia de días es negativa, no completó el mes
    const mesesAjustados = diasDiferencia < 0 ? mesesDiferencia : mesesDiferencia + 1
    
    // Retornar como entero (mínimo 1)
    return Math.max(1, mesesAjustados)
  }

  /**
   * Valida que una fecha fin sea posterior a fecha inicio
   * @param fechaInicio - Fecha de inicio en formato YYYY-MM-DD
   * @param fechaFin - Fecha fin en formato YYYY-MM-DD
   * @returns true si fechaFin > fechaInicio
   */
  static validarRangoFechas(fechaInicio: string, fechaFin: string): boolean {
    const inicio = this.parseLocalDate(fechaInicio)
    const fin = this.parseLocalDate(fechaFin)
    return fin > inicio
  }
}