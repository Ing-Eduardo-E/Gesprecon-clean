/**
 * Utilidades para validación de compatibilidad entre tipos de modificaciones presupuestales
 * 
 * Basado en:
 * - Decreto 111/1996 (Estatuto Orgánico del Presupuesto Colombia)
 * - Art. 79-81: Modificaciones al Presupuesto
 * - Art. 80: Permite combinar créditos adicionales con traslados presupuestales
 */

import type {
  TipoModificacion,
  ValidacionCompatibilidad,
  ResultadoValidacionTipo
} from '../types/modificaciones.types'

import {
  MODIFICACIONES_INCOMPATIBLES
} from '../types/modificaciones.types'

/**
 * Valida si un conjunto de tipos de modificaciones son compatibles entre sí
 * 
 * @param tipos - Array de tipos de modificaciones a validar
 * @returns ValidacionCompatibilidad con el resultado de la validación
 * 
 * @example
 * validarCompatibilidad(['ADICION', 'CREDITO']) // Compatible
 * validarCompatibilidad(['ADICION', 'REDUCCION']) // Incompatible (contradictorias)
 */
export function validarCompatibilidad(tipos: TipoModificacion[]): ValidacionCompatibilidad {
  const incompatibilidades: ValidacionCompatibilidad['incompatibilidades'] = []
  const advertencias: string[] = []
  const sugerencias: string[] = []

  // Si solo hay un tipo, siempre es compatible
  if (tipos.length <= 1) {
    return {
      es_compatible: true,
      tipos_validados: tipos,
      incompatibilidades: [],
      advertencias: [],
      sugerencias: tipos.length === 0 
        ? ['Debe seleccionar al menos un tipo de modificación']
        : []
    }
  }

  // Validar cada par de tipos
  for (let i = 0; i < tipos.length; i++) {
    for (let j = i + 1; j < tipos.length; j++) {
      const tipo1 = tipos[i]
      const tipo2 = tipos[j]

      // Verificar si tipo2 está en la lista de incompatibles de tipo1
      const incompatiblesDeTipo1 = MODIFICACIONES_INCOMPATIBLES[tipo1] || []
      const incompatiblesDeTipo2 = MODIFICACIONES_INCOMPATIBLES[tipo2] || []

      if (incompatiblesDeTipo1.includes(tipo2) || incompatiblesDeTipo2.includes(tipo1)) {
        incompatibilidades.push({
          tipo1,
          tipo2,
          razon: obtenerRazonIncompatibilidad(tipo1, tipo2)
        })
      }
    }
  }

  // Generar advertencias contextuales
  if (tipos.includes('ADICION') && tipos.includes('CREDITO')) {
    advertencias.push(
      'Combinación ADICION+CREDITO: Verifique que la adición genera recursos para el crédito'
    )
  }

  if (tipos.includes('REDUCCION') && tipos.includes('CREDITO')) {
    advertencias.push(
      'Combinación REDUCCION+CREDITO: Asegúrese de justificar la necesidad de reducir y redistribuir'
    )
  }

  if (tipos.includes('CREDITO') && tipos.includes('CONTRACREDITO')) {
    advertencias.push(
      'Combinación CREDITO+CONTRACREDITO: Debe mantener equilibrio presupuestal entre ambos movimientos'
    )
  }

  // Sugerencias de optimización
  if (tipos.length > 3) {
    sugerencias.push(
      'Considere dividir esta modificación en actos administrativos separados para mayor claridad'
    )
  }

  if (incompatibilidades.length > 0) {
    sugerencias.push(
      'Elimine los tipos incompatibles o genere solicitudes separadas para cada tipo'
    )
  }

  return {
    es_compatible: incompatibilidades.length === 0,
    tipos_validados: tipos,
    incompatibilidades,
    advertencias,
    sugerencias
  }
}

/**
 * Obtiene la razón de incompatibilidad entre dos tipos de modificaciones
 */
function obtenerRazonIncompatibilidad(tipo1: TipoModificacion, tipo2: TipoModificacion): string {
  const pair = [tipo1, tipo2].sort().join('-')

  const razones: Record<string, string> = {
    'ADICION-REDUCCION': 'Son operaciones contradictorias: no se puede aumentar y disminuir el presupuesto simultáneamente',
    'APLAZAMIENTO-DESAPLAZAMIENTO': 'Son operaciones contradictorias: no se puede aplazar y desaplazar en el mismo acto',
  }

  return razones[pair] || 'Incompatibilidad detectada según normativa presupuestal'
}

/**
 * Verifica si dos tipos específicos son compatibles entre sí
 * 
 * @param tipo1 - Primer tipo de modificación
 * @param tipo2 - Segundo tipo de modificación
 * @returns true si son compatibles, false en caso contrario
 */
export function sonTiposCompatibles(tipo1: TipoModificacion, tipo2: TipoModificacion): boolean {
  // Verificar incompatibilidades explícitas
  const incompatiblesDeTipo1 = MODIFICACIONES_INCOMPATIBLES[tipo1] || []
  const incompatiblesDeTipo2 = MODIFICACIONES_INCOMPATIBLES[tipo2] || []

  return !incompatiblesDeTipo1.includes(tipo2) && !incompatiblesDeTipo2.includes(tipo1)
}

/**
 * Obtiene los tipos compatibles con un conjunto de tipos ya seleccionados
 * 
 * @param tiposActuales - Tipos de modificación ya seleccionados
 * @returns Array de tipos que pueden ser agregados sin generar incompatibilidades
 * 
 * @example
 * obtenerTiposCompatiblesConSeleccion(['ADICION']) // ['CREDITO', 'CONTRACREDITO', 'APLAZAMIENTO']
 * obtenerTiposCompatiblesConSeleccion(['ADICION', 'REDUCCION']) // [] (ya hay incompatibilidad)
 */
export function obtenerTiposCompatiblesConSeleccion(
  tiposActuales: TipoModificacion[]
): TipoModificacion[] {
  const todosTipos: TipoModificacion[] = ['ADICION', 'REDUCCION', 'CONTRACREDITO', 'APLAZAMIENTO', 'DESAPLAZAMIENTO']
  
  if (tiposActuales.length === 0) {
    // Todos los tipos están disponibles inicialmente
    return todosTipos
  }

  // Filtrar tipos que NO son incompatibles con ninguno de los actuales
  return todosTipos.filter(tipo => {
    // No incluir tipos ya seleccionados
    if (tiposActuales.includes(tipo)) return false
    
    // Verificar que sea compatible con TODOS los tipos actuales
    return tiposActuales.every(tipoActual => {
      const incompatibles = MODIFICACIONES_INCOMPATIBLES[tipoActual] || []
      return !incompatibles.includes(tipo)
    })
  })
}

/**
 * Genera sugerencias de optimización para un conjunto de tipos seleccionados
 * 
 * @param tipos - Tipos de modificación seleccionados
 * @returns Array de sugerencias textuales
 */
export function obtenerSugerenciasOptimizacion(tipos: TipoModificacion[]): string[] {
  const sugerencias: string[] = []

  // Sugerencias según combinaciones específicas
  if (tipos.includes('ADICION') && tipos.includes('REDUCCION')) {
    sugerencias.push('⚠️ ADICION y REDUCCION son incompatibles. Elimine uno de los dos tipos.')
  }

  if (tipos.includes('APLAZAMIENTO') && tipos.includes('DESAPLAZAMIENTO')) {
    sugerencias.push('⚠️ APLAZAMIENTO y DESAPLAZAMIENTO son contradictorios. Seleccione solo uno.')
  }

  if (tipos.includes('CREDITO') && !tipos.includes('CONTRACREDITO')) {
    sugerencias.push(
      '💡 Para traslados presupuestales equilibrados, considere agregar CONTRACREDITO'
    )
  }

  if (tipos.includes('CONTRACREDITO') && !tipos.includes('CREDITO')) {
    sugerencias.push(
      '💡 CONTRACREDITO generalmente se combina con CREDITO para mantener equilibrio'
    )
  }

  if (tipos.length === 0) {
    sugerencias.push('📋 Seleccione al menos un tipo de modificación presupuestal')
  }

  if (tipos.length > 3) {
    sugerencias.push(
      '⚡ Muchos tipos en un solo acto. Considere dividir en solicitudes separadas para mayor claridad administrativa'
    )
  }

  // Validar que no haya incompatibilidades generales
  const validacion = validarCompatibilidad(tipos)
  if (!validacion.es_compatible) {
    sugerencias.push(
      '🚫 Existen incompatibilidades. Revise los tipos seleccionados antes de continuar.'
    )
  }

  return sugerencias
}

/**
 * Valida un tipo específico dentro de una modificación compuesta
 * 
 * @param tipo - Tipo de modificación a validar
 * @param detalles - Detalles asociados a ese tipo (aumentos/disminuciones)
 * @returns ResultadoValidacionTipo con el análisis del tipo
 */
export function validarTipoIndividual(
  tipo: TipoModificacion,
  detalles: { tipo_movimiento: 'AUMENTO' | 'DISMINUCION'; monto: number }[]
): ResultadoValidacionTipo {
  const errores: string[] = []
  let equilibrio_cumplido = true
  const equilibrio_requerido = ['CREDITO', 'CONTRACREDITO'].includes(tipo)

  const detallesDelTipo = detalles.filter(d => {
    // Lógica de filtro según tipo
    if (tipo === 'ADICION') return d.tipo_movimiento === 'AUMENTO'
    if (tipo === 'REDUCCION') return d.tipo_movimiento === 'DISMINUCION'
    if (tipo === 'CREDITO') return d.tipo_movimiento === 'AUMENTO'
    if (tipo === 'CONTRACREDITO') return d.tipo_movimiento === 'DISMINUCION'
    return true
  })

  const total_operaciones = detallesDelTipo.reduce((sum, d) => sum + d.monto, 0)

  // Validaciones específicas por tipo
  if (tipo === 'ADICION' && total_operaciones === 0) {
    errores.push('ADICION requiere al menos un aumento de presupuesto')
  }

  if (tipo === 'REDUCCION' && total_operaciones === 0) {
    errores.push('REDUCCION requiere al menos una disminución de presupuesto')
  }

  if (equilibrio_requerido) {
    // CREDITO y CONTRACREDITO deben tener equilibrio con su contraparte
    // Esta validación completa se hará en el contexto general
    if (total_operaciones === 0) {
      errores.push(`${tipo} requiere operaciones con monto mayor a cero`)
      equilibrio_cumplido = false
    }
  }

  return {
    tipo,
    valido: errores.length === 0,
    errores,
    total_operaciones,
    equilibrio_requerido,
    equilibrio_cumplido
  }
}

/**
 * Valida equilibrio presupuestal para modificaciones con CREDITO+CONTRACREDITO
 * 
 * @param totalCreditos - Total de créditos (aumentos)
 * @param totalContracreditos - Total de contracréditos (disminuciones)
 * @returns true si están equilibrados, false en caso contrario
 */
export function validarEquilibrioPresupuestal(
  totalCreditos: number,
  totalContracreditos: number
): boolean {
  // Tolerancia de 0.01 para errores de redondeo
  const diferencia = Math.abs(totalCreditos - totalContracreditos)
  return diferencia < 0.01
}
