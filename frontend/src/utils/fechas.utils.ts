/**
 * fechas.utils.ts
 * Sistema GESPRECON - Utilidades de Fechas
 *
 * Funciones específicas para manejo de fechas en formato colombiano
 * Formatos soportados:
 * - ISO: yyyy-MM-dd (estándar para backend)
 * - Colombiano: dd-MM-yyyy (formato de entrada/visualización)
 */

// ============================================================================
// CONSTANTES
// ============================================================================

/**
 * Expresión regular para validar formato colombiano dd-MM-yyyy
 */
const REGEX_FECHA_COLOMBIANA = /^(0[1-9]|[12][0-9]|3[01])-(0[1-9]|1[0-2])-(\d{4})$/

/**
 * Expresión regular para validar formato ISO yyyy-MM-dd
 */
const REGEX_FECHA_ISO = /^(\d{4})-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$/

// ============================================================================
// CONVERSIÓN DE FORMATOS
// ============================================================================

/**
 * Convierte una fecha de formato colombiano (dd-MM-yyyy) a formato ISO (yyyy-MM-dd)
 *
 * @param fechaColombiana - Fecha en formato dd-MM-yyyy
 * @returns Fecha en formato yyyy-MM-dd o string vacío si es inválida
 *
 * @example
 * convertirAFormatoISO('15-03-2024') // '2024-03-15'
 * convertirAFormatoISO('32-13-2024') // '' (fecha inválida)
 */
export function convertirAFormatoISO(fechaColombiana: string): string {
  if (!fechaColombiana) return ''

  // Validar formato
  if (!REGEX_FECHA_COLOMBIANA.test(fechaColombiana)) {
    return ''
  }

  const [dia, mes, anio] = fechaColombiana.split('-')

  // Validar que sea una fecha real
  const fecha = new Date(`${anio}-${mes}-${dia}`)
  if (isNaN(fecha.getTime())) {
    return ''
  }

  return `${anio}-${mes}-${dia}`
}

/**
 * Convierte una fecha de formato ISO (yyyy-MM-dd) a formato colombiano (dd-MM-yyyy)
 *
 * @param fechaISO - Fecha en formato yyyy-MM-dd
 * @returns Fecha en formato dd-MM-yyyy o string vacío si es inválida
 *
 * @example
 * convertirDeFormatoISO('2024-03-15') // '15-03-2024'
 * convertirDeFormatoISO('2024-13-32') // '' (fecha inválida)
 */
export function convertirDeFormatoISO(fechaISO: string): string {
  if (!fechaISO) return ''

  // Extraer solo la parte de la fecha si viene con hora
  const soloFecha = fechaISO.split('T')[0]

  // Validar formato
  if (!REGEX_FECHA_ISO.test(soloFecha)) {
    return ''
  }

  const [anio, mes, dia] = soloFecha.split('-')

  // Validar que sea una fecha real
  const fecha = new Date(`${anio}-${mes}-${dia}`)
  if (isNaN(fecha.getTime())) {
    return ''
  }

  return `${dia}-${mes}-${anio}`
}

// ============================================================================
// FORMATEO
// ============================================================================

/**
 * Formatea una fecha a formato colombiano legible (dd de MMMM de yyyy)
 *
 * @param fechaISO - Fecha en formato ISO (yyyy-MM-dd)
 * @returns Fecha formateada o string vacío si es inválida
 *
 * @example
 * formatearFechaColombiana('2024-03-15') // '15 de marzo de 2024'
 */
export function formatearFechaColombiana(fechaISO: string): string {
  if (!fechaISO) return ''

  try {
    const fecha = new Date(fechaISO + 'T00:00:00')

    if (isNaN(fecha.getTime())) {
      return ''
    }

    return fecha.toLocaleDateString('es-CO', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    })
  } catch {
    return ''
  }
}

/**
 * Formatea una fecha a formato corto dd/MM/yyyy
 *
 * @param fechaISO - Fecha en formato ISO (yyyy-MM-dd)
 * @returns Fecha en formato dd/MM/yyyy o string vacío si es inválida
 *
 * @example
 * formatearFechaCorta('2024-03-15') // '15/03/2024'
 */
export function formatearFechaCorta(fechaISO: string): string {
  if (!fechaISO) return ''

  const fechaColombiana = convertirDeFormatoISO(fechaISO)
  if (!fechaColombiana) return ''

  return fechaColombiana.replace(/-/g, '/')
}

// ============================================================================
// VALIDACIÓN
// ============================================================================

/**
 * Valida si una fecha está en formato colombiano válido (dd-MM-yyyy)
 *
 * @param fecha - Fecha a validar
 * @returns true si es válida, false si no
 *
 * @example
 * validarFormatoFechaColombiana('15-03-2024') // true
 * validarFormatoFechaColombiana('32-13-2024') // false
 * validarFormatoFechaColombiana('2024-03-15') // false (formato ISO, no colombiano)
 */
export function validarFormatoFechaColombiana(fecha: string): boolean {
  if (!fecha || !REGEX_FECHA_COLOMBIANA.test(fecha)) {
    return false
  }

  const [dia, mes, anio] = fecha.split('-').map(Number)

  // Validar rangos básicos
  if (mes < 1 || mes > 12) return false
  if (dia < 1 || dia > 31) return false
  if (anio < 1900 || anio > 2100) return false

  // Validar fecha real usando objeto Date
  const fechaObj = new Date(anio, mes - 1, dia)
  return (
    fechaObj.getFullYear() === anio &&
    fechaObj.getMonth() === mes - 1 &&
    fechaObj.getDate() === dia
  )
}

/**
 * Valida si una fecha está en formato ISO válido (yyyy-MM-dd)
 *
 * @param fecha - Fecha a validar
 * @returns true si es válida, false si no
 *
 * @example
 * validarFormatoISO('2024-03-15') // true
 * validarFormatoISO('2024-13-32') // false
 * validarFormatoISO('15-03-2024') // false (formato colombiano, no ISO)
 */
export function validarFormatoISO(fecha: string): boolean {
  if (!fecha) return false

  // Extraer solo la parte de la fecha si viene con hora
  const soloFecha = fecha.split('T')[0]

  if (!REGEX_FECHA_ISO.test(soloFecha)) {
    return false
  }

  const [anio, mes, dia] = soloFecha.split('-').map(Number)

  // Validar rangos básicos
  if (mes < 1 || mes > 12) return false
  if (dia < 1 || dia > 31) return false
  if (anio < 1900 || anio > 2100) return false

  // Validar fecha real usando objeto Date
  const fechaObj = new Date(anio, mes - 1, dia)
  return (
    fechaObj.getFullYear() === anio &&
    fechaObj.getMonth() === mes - 1 &&
    fechaObj.getDate() === dia
  )
}

// ============================================================================
// UTILIDADES
// ============================================================================

/**
 * Obtiene la fecha actual en formato ISO (yyyy-MM-dd)
 *
 * @returns Fecha actual en formato ISO
 *
 * @example
 * obtenerFechaActualISO() // '2024-03-15'
 */
export function obtenerFechaActualISO(): string {
  const hoy = new Date()
  const anio = hoy.getFullYear()
  const mes = String(hoy.getMonth() + 1).padStart(2, '0')
  const dia = String(hoy.getDate()).padStart(2, '0')

  return `${anio}-${mes}-${dia}`
}

/**
 * Obtiene la fecha actual en formato colombiano (dd-MM-yyyy)
 *
 * @returns Fecha actual en formato colombiano
 *
 * @example
 * obtenerFechaActualColombiana() // '15-03-2024'
 */
export function obtenerFechaActualColombiana(): string {
  return convertirDeFormatoISO(obtenerFechaActualISO())
}

/**
 * Calcula la diferencia en días entre dos fechas
 *
 * @param fechaInicio - Fecha inicial en formato ISO
 * @param fechaFin - Fecha final en formato ISO
 * @returns Diferencia en días (puede ser negativo si fechaFin es anterior)
 *
 * @example
 * calcularDiferenciaEnDias('2024-03-01', '2024-03-15') // 14
 * calcularDiferenciaEnDias('2024-03-15', '2024-03-01') // -14
 */
export function calcularDiferenciaEnDias(fechaInicio: string, fechaFin: string): number {
  const inicio = new Date(fechaInicio + 'T00:00:00')
  const fin = new Date(fechaFin + 'T00:00:00')

  if (isNaN(inicio.getTime()) || isNaN(fin.getTime())) {
    return 0
  }

  const diferencia = fin.getTime() - inicio.getTime()
  return Math.floor(diferencia / (1000 * 60 * 60 * 24))
}

/**
 * Suma días a una fecha ISO
 *
 * @param fechaISO - Fecha base en formato ISO
 * @param dias - Cantidad de días a sumar (puede ser negativo para restar)
 * @returns Nueva fecha en formato ISO
 *
 * @example
 * sumarDias('2024-03-15', 7) // '2024-03-22'
 * sumarDias('2024-03-15', -7) // '2024-03-08'
 */
export function sumarDias(fechaISO: string, dias: number): string {
  const fecha = new Date(fechaISO + 'T00:00:00')

  if (isNaN(fecha.getTime())) {
    return ''
  }

  fecha.setDate(fecha.getDate() + dias)

  const anio = fecha.getFullYear()
  const mes = String(fecha.getMonth() + 1).padStart(2, '0')
  const dia = String(fecha.getDate()).padStart(2, '0')

  return `${anio}-${mes}-${dia}`
}

/**
 * Verifica si una fecha es anterior a otra
 *
 * @param fecha1 - Primera fecha en formato ISO
 * @param fecha2 - Segunda fecha en formato ISO
 * @returns true si fecha1 es anterior a fecha2
 *
 * @example
 * esAnterior('2024-03-01', '2024-03-15') // true
 * esAnterior('2024-03-15', '2024-03-01') // false
 */
export function esAnterior(fecha1: string, fecha2: string): boolean {
  const f1 = new Date(fecha1 + 'T00:00:00')
  const f2 = new Date(fecha2 + 'T00:00:00')

  if (isNaN(f1.getTime()) || isNaN(f2.getTime())) {
    return false
  }

  return f1.getTime() < f2.getTime()
}

/**
 * Verifica si una fecha está en un rango
 *
 * @param fecha - Fecha a verificar en formato ISO
 * @param fechaInicio - Fecha inicio del rango en formato ISO
 * @param fechaFin - Fecha fin del rango en formato ISO
 * @returns true si la fecha está en el rango (inclusive)
 *
 * @example
 * estaEnRango('2024-03-10', '2024-03-01', '2024-03-31') // true
 * estaEnRango('2024-04-01', '2024-03-01', '2024-03-31') // false
 */
export function estaEnRango(fecha: string, fechaInicio: string, fechaFin: string): boolean {
  const f = new Date(fecha + 'T00:00:00')
  const inicio = new Date(fechaInicio + 'T00:00:00')
  const fin = new Date(fechaFin + 'T00:00:00')

  if (isNaN(f.getTime()) || isNaN(inicio.getTime()) || isNaN(fin.getTime())) {
    return false
  }

  return f.getTime() >= inicio.getTime() && f.getTime() <= fin.getTime()
}

/**
 * Obtiene información detallada del día de la semana para una fecha
 *
 * @param fechaISO - Fecha en formato ISO
 * @returns Objeto con información del día
 *
 * @example
 * obtenerInfoDia('2024-03-15') // { nombre: 'viernes', numero: 5, esFinDeSemana: false }
 */
export function obtenerInfoDia(fechaISO: string): { nombre: string; numero: number; esFinDeSemana: boolean } {
  const fecha = new Date(fechaISO + 'T00:00:00')

  if (isNaN(fecha.getTime())) {
    return { nombre: '', numero: 0, esFinDeSemana: false }
  }

  const diasSemana = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado']
  const numeroDia = fecha.getDay()

  return {
    nombre: diasSemana[numeroDia],
    numero: numeroDia,
    esFinDeSemana: numeroDia === 0 || numeroDia === 6
  }
}

/**
 * Calcula fecha de pago optimizada evitando fines de semana
 *
 * @param fechaBase - Fecha base en formato ISO
 * @param diasASumar - Días a sumar desde la fecha base
 * @returns Fecha optimizada en formato ISO (si cae en fin de semana, se mueve al lunes)
 *
 * @example
 * calcularFechaPagoOptimizada('2024-03-14', 5) // Si cae sábado, retorna el lunes siguiente
 */
export function calcularFechaPagoOptimizada(fechaBase: string, diasASumar: number): string {
  let fechaCalculada = sumarDias(fechaBase, diasASumar)
  
  if (!fechaCalculada) return ''

  const infodia = obtenerInfoDia(fechaCalculada)

  // Si cae en fin de semana, mover al lunes siguiente
  if (infodia.esFinDeSemana) {
    const diasHastaLunes = infodia.numero === 0 ? 1 : 2 // Domingo +1, Sábado +2
    fechaCalculada = sumarDias(fechaCalculada, diasHastaLunes)
  }

  return fechaCalculada
}
