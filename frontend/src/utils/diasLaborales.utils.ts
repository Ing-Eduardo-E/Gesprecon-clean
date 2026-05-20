/**
 * Utilidades para manejo de días laborales y ajuste de fechas
 * Sistema GESPRECON - Módulo Presupuestal
 * 
 * Funcionalidades:
 * - Verificar si una fecha es día laboral según configuración de empresa
 * - Ajustar fechas a días laborales
 * - Calcular fecha de pago dentro del rango 25-30 del mes
 * - Manejo especial para contratos firmados en primeros días del mes
 * - Integración con festivos colombianos
 */

import { esFestivoColombiano } from './festivosColombianos.utils'
import { toISODateString } from './dateUtils'
import { logger } from '@/utils/logger'

/**
 * Configuración de días laborales de una empresa
 */
export interface ConfigDiasLaborales {
  lunes: boolean
  martes: boolean
  miercoles: boolean
  jueves: boolean
  viernes: boolean
  sabado: boolean
  domingo: boolean
}

/**
 * Configuración completa de ajuste de fechas
 */
export interface ConfigAjusteFechas {
  diasLaborales: ConfigDiasLaborales
  ajustarPagosPrimerosDias: boolean
  diaLimitePagoMes: number
  /** Día de inicio del rango de pago (default: 25) */
  diaInicioRangoPago?: number
  /** Día de fin del rango de pago (default: 30) */
  diaFinRangoPago?: number
}

/**
 * Obtiene el nombre del día de la semana en español (lowercase)
 */
function obtenerNombreDia(fecha: Date): keyof ConfigDiasLaborales {
  const dias: (keyof ConfigDiasLaborales)[] = ['domingo', 'lunes', 'martes', 'miercoles', 'jueves', 'viernes', 'sabado']
  return dias[fecha.getDay()]
}

/**
 * Verifica si una fecha es día laboral según configuración de empresa
 * También verifica que no sea festivo colombiano
 * 
 * @param fecha - Fecha a verificar (Date o string ISO)
 * @param config - Configuración de días laborales
 * @returns true si es día laboral, false si no
 */
export function esDiaLaboral(
  fecha: Date | string,
  config: ConfigDiasLaborales
): boolean {
  // Convertir string a Date si es necesario
  const fechaObj = typeof fecha === 'string' ? new Date(fecha + 'T00:00:00') : fecha
  
  // Verificar si es festivo colombiano
  if (esFestivoColombiano(fechaObj)) {
    return false
  }
  
  // Verificar según configuración de días laborales de la empresa
  const nombreDia = obtenerNombreDia(fechaObj)
  return config[nombreDia] === true
}

/**
 * Ajusta una fecha al día laboral más cercano
 * 
 * @param fecha - Fecha a ajustar
 * @param config - Configuración de días laborales
 * @param direccion - 'siguiente' busca hacia adelante, 'anterior' hacia atrás
 * @returns Fecha ajustada al día laboral más cercano
 */
export function ajustarADiaLaboral(
  fecha: Date | string,
  config: ConfigDiasLaborales,
  direccion: 'siguiente' | 'anterior' = 'siguiente'
): Date {
  // Convertir string a Date si es necesario
  let fechaActual = typeof fecha === 'string' ? new Date(fecha + 'T00:00:00') : new Date(fecha)
  
  // Si ya es día laboral, retornar
  if (esDiaLaboral(fechaActual, config)) {
    return fechaActual
  }
  
  // Buscar el día laboral más cercano
  const incremento = direccion === 'siguiente' ? 1 : -1
  let intentos = 0
  const maxIntentos = 14 // Máximo 2 semanas de búsqueda
  
  while (intentos < maxIntentos) {
    fechaActual = new Date(fechaActual)
    fechaActual.setDate(fechaActual.getDate() + incremento)
    
    if (esDiaLaboral(fechaActual, config)) {
      return fechaActual
    }
    
    intentos++
  }
  
  // Si no encuentra en 2 semanas, retornar fecha original
  return typeof fecha === 'string' ? new Date(fecha + 'T00:00:00') : new Date(fecha)
}

/**
 * Verifica si un contrato fue firmado en los primeros días del mes
 * 
 * @param fechaContrato - Fecha del contrato
 * @param diasUmbral - Número de días que se consideran "primeros días" (default: 5)
 * @returns true si fue firmado en primeros días
 */
export function esPrimerosDiasMes(fechaContrato: Date | string, diasUmbral: number = 5): boolean {
  const fecha = typeof fechaContrato === 'string' ? new Date(fechaContrato + 'T00:00:00') : fechaContrato
  const dia = fecha.getDate()
  return dia >= 1 && dia <= diasUmbral
}

/**
 * Ajusta una fecha de pago según regla de primeros días del mes
 * 
 * REGLA PRINCIPAL:
 * - Si contrato firmado días 1-5: Pagos en uno de los últimos 2 días hábiles del mes anterior
 * - Si contrato firmado después del día 5: Pagos según fecha normal (día del contrato)
 * - EXCEPCIÓN: Si último pago se pasa al año nuevo, ajustar a últimos 2 días del año anterior
 * 
 * Ejemplo 1 (contrato 03-01-2025):
 * - Pago calculado: 03-02-2025 → Ajustado: 30/31-01-2025 (últimos 2 días hábiles enero)
 * - Pago calculado: 03-03-2025 → Ajustado: 27/28-02-2025 (últimos 2 días hábiles febrero)
 * 
 * Ejemplo 2 (contrato 15-01-2025):
 * - Pago calculado: 15-02-2025 → Ajustado: 17-02-2025 (solo ajusta a día laboral)
 * 
 * @param fechaPago - Fecha de pago calculada
 * @param fechaContrato - Fecha del contrato
 * @param config - Configuración completa de ajuste
 * @param esUltimoPago - Indica si es el último pago del cronograma
 * @returns Fecha ajustada según regla
 */
export function ajustarFechaPagoPrimerosDias(
  fechaPago: Date | string,
  fechaContrato: Date | string,
  config: ConfigAjusteFechas,
  esUltimoPago: boolean = false
): Date {
  const fechaPagoDate = typeof fechaPago === 'string' ? new Date(fechaPago + 'T00:00:00') : new Date(fechaPago)
  const fechaContratoDate = typeof fechaContrato === 'string' ? new Date(fechaContrato + 'T00:00:00') : new Date(fechaContrato)
  
  // Si NO está habilitado el ajuste, retornar fecha original ajustada solo a día laboral
  if (!config.ajustarPagosPrimerosDias) {
    return ajustarADiaLaboral(fechaPagoDate, config.diasLaborales, 'siguiente')
  }
  
  const añoPago = fechaPagoDate.getFullYear()
  const mesPago = fechaPagoDate.getMonth()
  const añoContrato = fechaContratoDate.getFullYear()
  
  // EXCEPCIÓN: Si es el último pago y se pasa al año nuevo, ajustar a últimos 2 días del año anterior
  if (esUltimoPago && añoPago > añoContrato) {
    // Últimos 2 días hábiles de diciembre del año del contrato
    const ultimosDias = obtenerUltimosDiasHabilesMes(añoContrato, 11, config.diasLaborales, 2)
    // Retornar uno de los últimos 2 días (el primero es el más reciente)
    return ultimosDias[0] || new Date(añoContrato, 11, 31)
  }
  
  // Verificar si contrato fue firmado en primeros días del mes
  if (!esPrimerosDiasMes(fechaContratoDate, 5)) {
    // No aplica regla de primeros días, solo ajustar a día laboral
    return ajustarADiaLaboral(fechaPagoDate, config.diasLaborales, 'siguiente')
  }
  
  // REGLA PRIMEROS DÍAS: Pagar en uno de los últimos 2 días hábiles del mes anterior
  // Retroceder un mes desde la fecha de pago
  const mesAnterior = mesPago - 1
  const añoAjustado = mesAnterior < 0 ? añoPago - 1 : añoPago
  const mesAjustado = mesAnterior < 0 ? 11 : mesAnterior
  
  // Obtener los últimos 2 días hábiles del mes anterior
  const ultimosDias = obtenerUltimosDiasHabilesMes(añoAjustado, mesAjustado, config.diasLaborales, 2)
  
  // Retornar el primero de los últimos 2 días (el más reciente)
  if (ultimosDias.length > 0) {
    return ultimosDias[0]
  }
  
  // Fallback: si no se encuentran días hábiles, usar último día del mes
  return new Date(añoAjustado, mesAjustado + 1, 0)
}

/**
 * Ajusta todas las fechas de un cronograma a días laborales
 * 
 * @param cronograma - Array de cuotas con fechas
 * @param config - Configuración de días laborales
 * @returns Cronograma con fechas ajustadas
 */
export function ajustarCronogramaADiasLaborales<T extends { fecha_pago: string }>(
  cronograma: T[],
  config: ConfigDiasLaborales
): T[] {
  return cronograma.map(cuota => {
    const fechaOriginal = new Date(cuota.fecha_pago)
    const fechaAjustada = ajustarADiaLaboral(fechaOriginal, config, 'siguiente')
    
    return {
      ...cuota,
      fecha_pago: toISODateString(fechaAjustada) || ''
    }
  })
}

/**
 * Calcula el último día hábil de un mes específico
 * Útil para pagos mensuales que deben realizarse antes de fin de mes
 * 
 * @param año - Año
 * @param mes - Mes (0-11, como en Date)
 * @param config - Configuración de días laborales
 * @param diaLimite - Día límite del mes (default: 28 para evitar problemas con febrero)
 * @returns Último día hábil del mes
 */
export function ultimoDiaHabilMes(
  año: number,
  mes: number,
  config: ConfigDiasLaborales,
  diaLimite: number = 28
): Date {
  // Empezar desde el día límite o el último día del mes (el que sea menor)
  const ultimoDiaMes = new Date(año, mes + 1, 0).getDate() // Último día real del mes
  const diaInicio = Math.min(diaLimite, ultimoDiaMes)
  
  const fecha = new Date(año, mes, diaInicio)
  
  // Buscar hacia atrás el primer día hábil
  return ajustarADiaLaboral(fecha, config, 'anterior')
}

/**
 * Obtiene los últimos N días hábiles de un mes
 * 
 * @param año - Año
 * @param mes - Mes (0-11, como en Date)
 * @param config - Configuración de días laborales
 * @param cantidadDias - Cantidad de días hábiles a obtener (default: 2)
 * @returns Array de fechas de los últimos días hábiles (ordenados de más reciente a más antiguo)
 */
export function obtenerUltimosDiasHabilesMes(
  año: number,
  mes: number,
  config: ConfigDiasLaborales,
  cantidadDias: number = 2
): Date[] {
  const diasHabiles: Date[] = []
  
  // Empezar desde el último día del mes
  const ultimoDia = new Date(año, mes + 1, 0).getDate()
  let diaActual = ultimoDia
  
  // Buscar hacia atrás hasta encontrar la cantidad de días hábiles necesarios
  let intentos = 0
  const maxIntentos = 31 // Máximo un mes completo
  
  while (diasHabiles.length < cantidadDias && intentos < maxIntentos && diaActual >= 1) {
    const fechaActual = new Date(año, mes, diaActual)
    
    if (esDiaLaboral(fechaActual, config)) {
      diasHabiles.push(fechaActual)
    }
    
    // Retroceder un día
    diaActual--
    intentos++
  }
  
  return diasHabiles
}

/**
 * Genera resumen de configuración de días laborales para mostrar al usuario
 * 
 * @param config - Configuración de días laborales
 * @returns String describiendo los días laborales (ej: "Lunes a Viernes")
 */
export function obtenerResumenDiasLaborales(config: ConfigDiasLaborales): string {
  const dias: (keyof ConfigDiasLaborales)[] = ['lunes', 'martes', 'miercoles', 'jueves', 'viernes', 'sabado', 'domingo']
  const diasActivos = dias.filter(dia => config[dia])
  
  if (diasActivos.length === 0) return 'Ningún día configurado'
  if (diasActivos.length === 7) return 'Todos los días'
  
  // Detectar patrones comunes
  const esLunesViernes = 
    config.lunes && config.martes && config.miercoles && config.jueves && config.viernes &&
    !config.sabado && !config.domingo
  
  if (esLunesViernes) return 'Lunes a Viernes'
  
  const esLunesSabado = 
    config.lunes && config.martes && config.miercoles && config.jueves && config.viernes &&
    config.sabado && !config.domingo
  
  if (esLunesSabado) return 'Lunes a Sábado'
  
  const esMartesSabado = 
    !config.lunes && config.martes && config.miercoles && config.jueves && config.viernes &&
    config.sabado && !config.domingo
  
  if (esMartesSabado) return 'Martes a Sábado'
  
  // Si no coincide con patrones, listar días activos
  const nombresCapitalizados = diasActivos.map(dia => 
    dia.charAt(0).toUpperCase() + dia.slice(1)
  )
  
  if (nombresCapitalizados.length <= 3) {
    return nombresCapitalizados.join(', ')
  }
  
  return `${nombresCapitalizados.length} días por semana`
}

/**
 * Obtiene el último día de un mes
 * 
 * @param año - Año
 * @param mes - Mes (0-11, como en Date)
 * @returns Último día del mes
 */
export function obtenerUltimoDiaMes(año: number, mes: number): number {
  // Usar el día 1 del mes siguiente y restar 1
  return new Date(año, mes + 1, 0).getDate()
}

/**
 * Calcula la fecha de pago dentro del rango especificado (ej: 25-30 del mes).
 * Busca el primer día hábil dentro del rango, o el último día hábil antes del rango
 * si no hay días hábiles en el rango.
 * 
 * REGLA PRINCIPAL:
 * - Buscar primer día hábil entre diaInicioRango y diaFinRango
 * - Si no hay día hábil en el rango, retroceder al último día hábil anterior
 * - Nunca pasar al mes siguiente
 * 
 * @param año - Año del pago
 * @param mes - Mes del pago (0-11, como en Date)
 * @param diaInicioRango - Día de inicio del rango (default: 25)
 * @param diaFinRango - Día de fin del rango (default: 30)
 * @param config - Configuración de días laborales de la empresa
 * @returns Fecha de pago ajustada a día hábil dentro del rango
 */
export function calcularFechaPagoRango(
  año: number,
  mes: number,
  diaInicioRango: number = 25,
  diaFinRango: number = 30,
  config: ConfigDiasLaborales
): Date {
  // Obtener el último día real del mes
  const ultimoDiaMes = obtenerUltimoDiaMes(año, mes)
  
  // Ajustar el rango al último día del mes si es necesario
  const diaFinReal = Math.min(diaFinRango, ultimoDiaMes)
  const diaInicioReal = Math.min(diaInicioRango, diaFinReal)
  
  // Buscar primer día hábil en el rango
  for (let dia = diaInicioReal; dia <= diaFinReal; dia++) {
    const fechaCandidata = new Date(año, mes, dia)
    if (esDiaLaboral(fechaCandidata, config)) {
      return fechaCandidata
    }
  }
  
  // Si no hay día hábil en el rango, buscar el último día hábil anterior
  // Empezar desde diaInicioRango - 1 y retroceder
  for (let dia = diaInicioReal - 1; dia >= 1; dia--) {
    const fechaCandidata = new Date(año, mes, dia)
    if (esDiaLaboral(fechaCandidata, config)) {
      return fechaCandidata
    }
  }
  
  // Caso extremo: no hay días hábiles en todo el mes (no debería pasar)
  // Retornar el día inicio del rango como fallback
  return new Date(año, mes, diaInicioReal)
}

/**
 * Genera fechas de cronograma de pagos dentro del rango especificado (ej: 25-30 del mes).
 * Cada pago se programa en el primer día hábil dentro del rango del mes correspondiente.
 * 
 * @param fechaInicio - Fecha de inicio del contrato
 * @param numeroCuotas - Número de cuotas a generar
 * @param modalidadPago - 'MENSUAL', 'BIMESTRAL', 'TRIMESTRAL', 'SEMESTRAL', 'ANUAL', 'UNICO_PAGO'
 * @param config - Configuración completa de ajuste de fechas
 * @returns Array de fechas de pago
 */
export function generarFechasCronogramaRango(
  fechaInicio: Date | string,
  numeroCuotas: number,
  modalidadPago: string,
  config: ConfigAjusteFechas
): Date[] {
  const fechaInicioDate = typeof fechaInicio === 'string' ? new Date(fechaInicio + 'T00:00:00') : fechaInicio
  const diaInicioRango = config.diaInicioRangoPago ?? 25
  const diaFinRango = config.diaFinRangoPago ?? 30
  
  // Mapeo de modalidad a meses de incremento
  const incrementosMeses: Record<string, number> = {
    'MENSUAL': 1,
    'BIMESTRAL': 2,
    'TRIMESTRAL': 3,
    'SEMESTRAL': 6,
    'ANUAL': 12,
    'UNICO_PAGO': 0
  }
  
  const incremento = incrementosMeses[modalidadPago] ?? 1
  const fechas: Date[] = []
  
  for (let i = 0; i < numeroCuotas; i++) {
    let mesPago: number
    let añoPago: number
    
    if (modalidadPago === 'UNICO_PAGO') {
      mesPago = fechaInicioDate.getMonth()
      añoPago = fechaInicioDate.getFullYear()
    } else {
      // El primer pago es en el mes siguiente al inicio
      const mesesAdicionales = (i + 1) * incremento
      const mesTotal = fechaInicioDate.getMonth() + mesesAdicionales
      añoPago = fechaInicioDate.getFullYear() + Math.floor(mesTotal / 12)
      mesPago = mesTotal % 12
    }
    
    // Calcular fecha de pago dentro del rango
    const fechaPago = calcularFechaPagoRango(
      añoPago,
      mesPago,
      diaInicioRango,
      diaFinRango,
      config.diasLaborales
    )
    
    fechas.push(fechaPago)
  }
  
  return fechas
}

/**
 * Información de una cuota del cronograma
 */
export interface CuotaCronograma {
  numero_cuota: number
  fecha_pago: string // YYYY-MM-DD
  valor_cuota: number
  porcentaje: number
  concepto: string
  descripcion: string
  es_proporcional: boolean // true si es pago proporcional (primer mes incompleto)
  dias_trabajados?: number // Días trabajados en el periodo (solo para proporcional)
  dias_mes?: number // Días totales del mes (solo para proporcional)
}

/**
 * Configuración para generar cronograma inteligente
 */
export interface ConfigCronogramaInteligente {
  fechaContrato: Date | string
  duracionMeses: number
  valorTotal: number
  vigenciaFiscal: number
  modalidadPago: string
  tieneAnticipo: boolean
  valorAnticipo: number
  configDiasLaborales: ConfigAjusteFechas
}

/**
 * Calcula los días del mes que le corresponden trabajar según fecha de inicio
 * 
 * @param fechaInicio - Fecha de inicio del contrato en el mes
 * @param año - Año
 * @param mes - Mes (0-11)
 * @returns Objeto con días trabajados y días totales del mes
 */
export function calcularDiasTrabajadosMes(
  fechaInicio: Date | string,
  año: number,
  mes: number
): { diasTrabajados: number; diasMes: number; esMesCompleto: boolean } {
  const fechaInicioDate = typeof fechaInicio === 'string' ? new Date(fechaInicio + 'T00:00:00') : fechaInicio
  const diasMes = obtenerUltimoDiaMes(año, mes)
  const diaInicio = fechaInicioDate.getDate()
  
  // Si el contrato inicia del 1 al 5, se considera mes completo
  const esMesCompleto = diaInicio >= 1 && diaInicio <= 5
  
  if (esMesCompleto) {
    return { diasTrabajados: diasMes, diasMes, esMesCompleto: true }
  }
  
  // Calcular días desde el día de inicio hasta fin de mes
  const diasTrabajados = diasMes - diaInicio + 1
  
  return { diasTrabajados, diasMes, esMesCompleto: false }
}

/**
 * Genera un cronograma de pagos inteligente que:
 * 1. NO se sale de la vigencia fiscal actual
 * 2. Aplica regla de primeros 5 días (mes completo si contrato del 1-5)
 * 3. Calcula pago proporcional si contrato después del día 5
 * 4. Programa pagos entre el 25-30 de cada mes
 * 5. Respeta días laborales y festivos colombianos
 * 
 * REGLAS PRINCIPALES:
 * - Contrato firmado días 1-5: Primer mes se paga completo
 * - Contrato firmado después del día 5: Primer mes proporcional
 * - El primer pago siempre es entre el 25-30 del MES DEL CONTRATO
 * - Último pago debe quedar dentro de la vigencia fiscal
 * 
 * @param config - Configuración del cronograma
 * @returns Array de cuotas del cronograma
 */
export function generarCronogramaInteligente(config: ConfigCronogramaInteligente): CuotaCronograma[] {
  const {
    fechaContrato,
    duracionMeses,
    valorTotal,
    vigenciaFiscal,
    modalidadPago,
    tieneAnticipo,
    valorAnticipo,
    configDiasLaborales
  } = config
  
  const fechaContratoDate = typeof fechaContrato === 'string' ? new Date(fechaContrato + 'T00:00:00') : new Date(fechaContrato)
  const diaContrato = fechaContratoDate.getDate()
  const mesContrato = fechaContratoDate.getMonth()
  const añoContrato = fechaContratoDate.getFullYear()
  
  const diaInicioRango = configDiasLaborales.diaInicioRangoPago ?? 25
  const diaFinRango = configDiasLaborales.diaFinRangoPago ?? 30
  
  // Calcular el valor restante después del anticipo
  const valorRestante = valorTotal - valorAnticipo
  
  // Calcular información del primer mes
  const { diasTrabajados, diasMes, esMesCompleto } = calcularDiasTrabajadosMes(
    fechaContratoDate,
    mesContrato >= 0 ? añoContrato : añoContrato - 1,
    mesContrato >= 0 ? mesContrato : 11
  )
  
  const cuotas: CuotaCronograma[] = []
  let numeroCuotaActual = 1
  let totalDistribuido = 0
  
  // Mapeo de modalidad a meses de incremento
  const incrementosMeses: Record<string, number> = {
    'MENSUAL': 1,
    'BIMESTRAL': 2,
    'TRIMESTRAL': 3,
    'SEMESTRAL': 6,
    'ANUAL': 12,
    'UNICO_PAGO': 0
  }
  const incremento = incrementosMeses[modalidadPago] ?? 1
  
  // Calcular número de pagos según modalidad
  let numeroPagos = duracionMeses
  if (modalidadPago !== 'MENSUAL' && modalidadPago !== 'UNICO_PAGO') {
    numeroPagos = Math.ceil(duracionMeses / incremento)
  }
  if (modalidadPago === 'UNICO_PAGO') {
    numeroPagos = 1
  }
  
  // Si hay anticipo, agregarlo primero
  if (tieneAnticipo && valorAnticipo > 0) {
    const valorAnticipoRedondeado = Math.round(valorAnticipo)
    const porcentajeAnticipo = (valorAnticipoRedondeado / valorTotal) * 100
    totalDistribuido += valorAnticipoRedondeado
    
    // Fecha del anticipo: entre 25-30 del mes del contrato
    const fechaAnticipo = calcularFechaPagoRango(
      añoContrato,
      mesContrato,
      diaInicioRango,
      diaFinRango,
      configDiasLaborales.diasLaborales
    )
    
    cuotas.push({
      numero_cuota: 0,
      fecha_pago: toISODateString(fechaAnticipo) || '',
      valor_cuota: valorAnticipoRedondeado,
      porcentaje: Math.round(porcentajeAnticipo * 100) / 100,
      concepto: 'Anticipo',
      descripcion: 'Anticipo',
      es_proporcional: false
    })
  }
  
  // Calcular valor base por cuota (sin el primer mes si es proporcional)
  let valorPrimerMes = 0
  let numeroCuotasCompletas = numeroPagos
  
  if (!esMesCompleto && numeroPagos > 1 && modalidadPago === 'MENSUAL') {
    // Primer mes proporcional
    const proporcion = diasTrabajados / diasMes
    valorPrimerMes = Math.round((valorRestante / numeroPagos) * proporcion)
    numeroCuotasCompletas = numeroPagos - 1
  }
  
  // Valor por cuota completa
  const valorCuotaCompleta = numeroCuotasCompletas > 0 
    ? (valorRestante - valorPrimerMes) / numeroCuotasCompletas 
    : valorRestante
  
  // Calcular mes máximo permitido (diciembre de la vigencia)
  const mesMaximoPermitido = 11 // Diciembre
  const añoMaximoPermitido = vigenciaFiscal
  
  // Generar las cuotas
  for (let i = 0; i < numeroPagos; i++) {
    const esPrimeraCuota = i === 0
    const esUltimaCuota = i === numeroPagos - 1
    
    // Calcular mes y año del pago
    let mesPago: number
    let añoPago: number
    
    if (modalidadPago === 'UNICO_PAGO') {
      // Pago único: en el mes del contrato o el mes siguiente
      mesPago = mesContrato
      añoPago = añoContrato
    } else {
      // Primer pago en el mes del contrato, los siguientes incrementan
      const mesesAdicionales = i * incremento
      const mesTotal = mesContrato + mesesAdicionales
      añoPago = añoContrato + Math.floor(mesTotal / 12)
      mesPago = mesTotal % 12
    }
    
    // VALIDACIÓN: No permitir pagos fuera de la vigencia fiscal
    if (añoPago > añoMaximoPermitido || (añoPago === añoMaximoPermitido && mesPago > mesMaximoPermitido)) {
      logger.warn(`⚠️ Cronograma: Cuota ${numeroCuotaActual} se saldría de la vigencia ${vigenciaFiscal}. Ajustando...`)
      
      // Ajustar al último mes de la vigencia
      añoPago = añoMaximoPermitido
      mesPago = mesMaximoPermitido
    }
    
    // Calcular fecha de pago dentro del rango 25-30
    const fechaPago = calcularFechaPagoRango(
      añoPago,
      mesPago,
      diaInicioRango,
      diaFinRango,
      configDiasLaborales.diasLaborales
    )
    
    // Calcular valor de la cuota
    let valorCuota: number
    let esProporcional = false
    let diasTrabajadosCuota: number | undefined
    let diasMesCuota: number | undefined
    
    if (esPrimeraCuota && !esMesCompleto && modalidadPago === 'MENSUAL') {
      // Primera cuota proporcional
      valorCuota = valorPrimerMes
      esProporcional = true
      diasTrabajadosCuota = diasTrabajados
      diasMesCuota = diasMes
    } else if (esUltimaCuota) {
      // Última cuota: ajustar para que sume exactamente el valor total
      valorCuota = valorRestante - totalDistribuido + (tieneAnticipo ? 0 : 0)
      // Recalcular considerando lo ya distribuido
      valorCuota = Math.round(valorRestante) - totalDistribuido
    } else {
      // Cuotas normales
      valorCuota = Math.round(valorCuotaCompleta)
    }
    
    totalDistribuido += valorCuota
    
    const porcentajeCuota = (valorCuota / valorTotal) * 100
    
    let concepto = `Cuota ${numeroCuotaActual} de ${numeroPagos}`
    if (esProporcional) {
      concepto = `Cuota ${numeroCuotaActual} de ${numeroPagos} (proporcional: ${diasTrabajados}/${diasMes} días)`
    }
    
    cuotas.push({
      numero_cuota: numeroCuotaActual,
      fecha_pago: toISODateString(fechaPago) || '',
      valor_cuota: valorCuota,
      porcentaje: Math.round(porcentajeCuota * 100) / 100,
      concepto,
      descripcion: concepto,
      es_proporcional: esProporcional,
      dias_trabajados: diasTrabajadosCuota,
      dias_mes: diasMesCuota
    })
    
    numeroCuotaActual++
  }
  
  // Verificar que la suma sea correcta y ajustar última cuota si es necesario
  const sumaTotal = cuotas.reduce((sum, c) => sum + c.valor_cuota, 0)
  const diferencia = valorTotal - sumaTotal
  
  if (diferencia !== 0 && cuotas.length > 0) {
    // Ajustar la última cuota (no anticipo)
    const ultimaCuota = cuotas.find(c => c.numero_cuota === numeroPagos)
    if (ultimaCuota) {
      ultimaCuota.valor_cuota += diferencia
      ultimaCuota.porcentaje = Math.round((ultimaCuota.valor_cuota / valorTotal) * 10000) / 100
    }
  }
  
  return cuotas
}

export default {
  esDiaLaboral,
  ajustarADiaLaboral,
  esPrimerosDiasMes,
  ajustarFechaPagoPrimerosDias,
  ajustarCronogramaADiasLaborales,
  ultimoDiaHabilMes,
  obtenerUltimosDiasHabilesMes,
  obtenerResumenDiasLaborales,
  obtenerUltimoDiaMes,
  calcularFechaPagoRango,
  generarFechasCronogramaRango,
  calcularDiasTrabajadosMes,
  generarCronogramaInteligente
}
