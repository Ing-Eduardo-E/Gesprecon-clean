/**
 * Utilidades para manejo de festivos colombianos
 * Sistema GESPRECON - Ley Emiliani
 * 
 * Implementa el cálculo de festivos según legislación colombiana:
 * - Festivos de fecha fija
 * - Festivos que se trasladan al siguiente lunes (Ley Emiliani)
 */

/**
 * Festivos de fecha fija en Colombia (no se mueven)
 */
const FESTIVOS_FIJOS = [
  { mes: 0, dia: 1, nombre: 'Año Nuevo' },
  { mes: 4, dia: 1, nombre: 'Día del Trabajo' },
  { mes: 6, dia: 20, nombre: 'Día de la Independencia' },
  { mes: 7, dia: 7, nombre: 'Batalla de Boyacá' },
  { mes: 11, dia: 8, nombre: 'Día de la Inmaculada Concepción' },
  { mes: 11, dia: 25, nombre: 'Navidad' }
]

/**
 * Festivos que se trasladan al siguiente lunes (Ley Emiliani)
 */
const FESTIVOS_TRASLADABLES = [
  { mes: 0, dia: 6, nombre: 'Día de los Reyes Magos' },
  { mes: 2, dia: 19, nombre: 'Día de San José' },
  { mes: 5, dia: 29, nombre: 'San Pedro y San Pablo' },
  { mes: 7, dia: 15, nombre: 'Asunción de la Virgen' },
  { mes: 9, dia: 12, nombre: 'Día de la Raza' },
  { mes: 10, dia: 1, nombre: 'Día de Todos los Santos' },
  { mes: 10, dia: 11, nombre: 'Independencia de Cartagena' }
]

/**
 * Calcula la fecha del Domingo de Pascua usando el algoritmo de Computus
 * @param año - Año para calcular la Pascua
 * @returns Fecha del Domingo de Pascua
 */
function calcularDomingoPascua(año: number): Date {
  const a = año % 19
  const b = Math.floor(año / 100)
  const c = año % 100
  const d = Math.floor(b / 4)
  const e = b % 4
  const f = Math.floor((b + 8) / 25)
  const g = Math.floor((b - f + 1) / 3)
  const h = (19 * a + b - d - g + 15) % 30
  const i = Math.floor(c / 4)
  const k = c % 4
  const l = (32 + 2 * e + 2 * i - h - k) % 7
  const m = Math.floor((a + 11 * h + 22 * l) / 451)
  const mes = Math.floor((h + l - 7 * m + 114) / 31) - 1
  const dia = ((h + l - 7 * m + 114) % 31) + 1
  
  return new Date(año, mes, dia)
}

/**
 * Mueve una fecha al siguiente lunes si no cae en lunes
 * @param fecha - Fecha a ajustar
 * @returns Fecha ajustada al siguiente lunes
 */
function moverASiguienteLunes(fecha: Date): Date {
  const diaSemana = fecha.getDay()
  
  // Si ya es lunes (1), retornar la misma fecha
  if (diaSemana === 1) {
    return fecha
  }
  
  // Calcular días hasta el siguiente lunes
  const diasHastaLunes = diaSemana === 0 ? 1 : 8 - diaSemana
  
  const fechaAjustada = new Date(fecha)
  fechaAjustada.setDate(fecha.getDate() + diasHastaLunes)
  
  return fechaAjustada
}

/**
 * Obtiene todos los festivos colombianos de un año específico
 * @param año - Año para obtener festivos
 * @returns Array de fechas de festivos
 */
export function obtenerFestivosColombianos(año: number): Date[] {
  const festivos: Date[] = []
  
  // 1. Festivos de fecha fija
  FESTIVOS_FIJOS.forEach(festivo => {
    festivos.push(new Date(año, festivo.mes, festivo.dia))
  })
  
  // 2. Festivos trasladables (Ley Emiliani)
  FESTIVOS_TRASLADABLES.forEach(festivo => {
    const fecha = new Date(año, festivo.mes, festivo.dia)
    const fechaAjustada = moverASiguienteLunes(fecha)
    festivos.push(fechaAjustada)
  })
  
  // 3. Festivos relacionados con la Pascua
  const pascua = calcularDomingoPascua(año)
  
  // Jueves Santo (3 días antes de Pascua)
  const juevesSanto = new Date(pascua)
  juevesSanto.setDate(pascua.getDate() - 3)
  festivos.push(juevesSanto)
  
  // Viernes Santo (2 días antes de Pascua)
  const viernesSanto = new Date(pascua)
  viernesSanto.setDate(pascua.getDate() - 2)
  festivos.push(viernesSanto)
  
  // Ascensión del Señor (43 días después de Pascua, trasladado al siguiente lunes)
  const ascension = new Date(pascua)
  ascension.setDate(pascua.getDate() + 43)
  festivos.push(moverASiguienteLunes(ascension))
  
  // Corpus Christi (64 días después de Pascua, trasladado al siguiente lunes)
  const corpusChristi = new Date(pascua)
  corpusChristi.setDate(pascua.getDate() + 64)
  festivos.push(moverASiguienteLunes(corpusChristi))
  
  // Sagrado Corazón (71 días después de Pascua, trasladado al siguiente lunes)
  const sagradoCorazon = new Date(pascua)
  sagradoCorazon.setDate(pascua.getDate() + 71)
  festivos.push(moverASiguienteLunes(sagradoCorazon))
  
  return festivos
}

/**
 * Verifica si una fecha es festivo colombiano
 * @param fecha - Fecha a verificar
 * @returns true si es festivo, false si no
 */
export function esFestivoColombiano(fecha: Date | string): boolean {
  const fechaDate = typeof fecha === 'string' ? new Date(fecha) : fecha
  const año = fechaDate.getFullYear()
  const festivos = obtenerFestivosColombianos(año)
  
  // Comparar solo año, mes y día (ignorar hora)
  const fechaSinHora = new Date(fechaDate.getFullYear(), fechaDate.getMonth(), fechaDate.getDate())
  
  return festivos.some(festivo => {
    const festivoSinHora = new Date(festivo.getFullYear(), festivo.getMonth(), festivo.getDate())
    return fechaSinHora.getTime() === festivoSinHora.getTime()
  })
}

/**
 * Obtiene el nombre del festivo si la fecha es festivo
 * @param fecha - Fecha a verificar
 * @returns Nombre del festivo o null si no es festivo
 */
export function obtenerNombreFestivo(fecha: Date | string): string | null {
  const fechaDate = typeof fecha === 'string' ? new Date(fecha) : fecha
  const año = fechaDate.getFullYear()
  
  // Verificar festivos fijos
  const festivoFijo = FESTIVOS_FIJOS.find(f => 
    f.mes === fechaDate.getMonth() && f.dia === fechaDate.getDate()
  )
  if (festivoFijo) return festivoFijo.nombre
  
  // Verificar festivos trasladables
  const festivoTrasladable = FESTIVOS_TRASLADABLES.find(f => {
    const fecha = new Date(año, f.mes, f.dia)
    const fechaAjustada = moverASiguienteLunes(fecha)
    return fechaAjustada.getMonth() === fechaDate.getMonth() && 
           fechaAjustada.getDate() === fechaDate.getDate()
  })
  if (festivoTrasladable) return festivoTrasladable.nombre
  
  // Verificar festivos de Pascua
  const pascua = calcularDomingoPascua(año)
  
  const juevesSanto = new Date(pascua)
  juevesSanto.setDate(pascua.getDate() - 3)
  if (juevesSanto.getMonth() === fechaDate.getMonth() && juevesSanto.getDate() === fechaDate.getDate()) {
    return 'Jueves Santo'
  }
  
  const viernesSanto = new Date(pascua)
  viernesSanto.setDate(pascua.getDate() - 2)
  if (viernesSanto.getMonth() === fechaDate.getMonth() && viernesSanto.getDate() === fechaDate.getDate()) {
    return 'Viernes Santo'
  }
  
  return null
}

export default {
  obtenerFestivosColombianos,
  esFestivoColombiano,
  obtenerNombreFestivo
}
