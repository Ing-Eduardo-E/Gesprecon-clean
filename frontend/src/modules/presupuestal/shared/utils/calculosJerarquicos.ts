/**
 * Utilidades para cálculos jerárquicos de rubros presupuestales
 * Sistema de cálculos presupuestales para entidades públicas colombianas
 * 
 * CARACTERÍSTICAS:
 * - Soporte para niveles 1-10 (máximo CCPET/EICE)
 * - Cálculo automático tipo A (auxiliares) = suma de hijos
 * - Valores directos tipo C (cuentas) = ingreso manual
 * - Compatible con cualquier estructura jerárquica
 * - Procesamiento de abajo hacia arriba (algoritmo correcto)
 * 
 * CORRECCIÓN CRÍTICA APLICADA:
 * - Conversión automática a números (evita concatenación de strings)
 * - Suma matemática correcta en todos los niveles
 * 
 * @author Sistema GESPRECON
 * @version 2.0 - Algoritmo corregido
 * @date 2025-07-25
 */

export interface RubroCalculable {
  id: string | number
  codigo: string
  codigo_completo?: string
  tipo: 'A' | 'C'
  presupuesto_inicial?: number
  nombre_cuenta?: string
  descripcion?: string
  [key: string]: string | number | boolean | undefined // Permite propiedades adicionales
}

export interface RubroConTotales extends RubroCalculable {
  total_calculado: number
  total_hijos: number
  tiene_valor_propio: boolean
  es_calculado: boolean // True si el valor es calculado automáticamente
}

/**
 * Función principal para calcular totales jerárquicos
 * Algoritmo mejorado: Procesar nivel por nivel desde el más profundo hacia arriba
 * Cada cuenta auxiliar suma todas las cuentas del nivel inmediatamente inferior de su familia
 * VERSIÓN MEJORADA: Maneja correctamente cuentas auxiliares con mezcla de tipos C y A
 */
export function calcularTotalesJerarquicos(rubros: RubroCalculable[]): RubroConTotales[] {
  // Crear copia con totales inicializados
  const rubrosConTotales: RubroConTotales[] = rubros.map(rubro => ({
    ...rubro,
    // CORRECCIÓN CRÍTICA: Asegurar que siempre sean números
    total_calculado: rubro.tipo === 'C' ? Number(rubro.presupuesto_inicial) || 0 : 0,
    total_hijos: 0,
    tiene_valor_propio: rubro.tipo === 'C' && Number(rubro.presupuesto_inicial || 0) > 0,
    es_calculado: rubro.tipo === 'A' // Los auxiliares siempre son calculados
  }))

  // Obtener todos los niveles únicos y ordenarlos de mayor a menor (procesar desde lo más profundo)
  const niveles = Array.from(new Set(
    rubrosConTotales.map(rubro => (rubro.codigo_completo || rubro.codigo).split('.').length)
  )).sort((a, b) => b - a) // Orden descendente: nivel más alto primero

  // Procesar cada nivel desde el más profundo hacia arriba
  for (const nivelActual of niveles) {
    // Obtener solo las cuentas AUXILIARES de este nivel
    const auxiliaresDelNivel = rubrosConTotales.filter(rubro => 
      (rubro.codigo_completo || rubro.codigo).split('.').length === nivelActual && 
      rubro.tipo === 'A'
    )

    if (auxiliaresDelNivel.length === 0) {
      continue
    }

    for (const auxiliar of auxiliaresDelNivel) {
      const codigoAuxiliar = auxiliar.codigo_completo || auxiliar.codigo
      
      // Buscar todas las cuentas del nivel inmediatamente inferior que pertenezcan a esta familia
      const nivelInferior = nivelActual + 1
      const cuentasHijas = rubrosConTotales.filter(rubro => {
        const codigoHijo = rubro.codigo_completo || rubro.codigo
        const nivelHijo = codigoHijo.split('.').length
        
        // Debe ser del nivel inmediatamente inferior Y empezar con el código del auxiliar
        return nivelHijo === nivelInferior && codigoHijo.startsWith(codigoAuxiliar + '.')
      })

      let totalCalculado = 0
      
      for (const hijo of cuentasHijas) {
        // CORRECCIÓN CRÍTICA: Convertir a número antes de sumar
        const valorHijo = Number(hijo.total_calculado) || 0
        totalCalculado += valorHijo
      }

      // Actualizar el auxiliar con la suma
      auxiliar.total_calculado = totalCalculado
      auxiliar.total_hijos = totalCalculado
      auxiliar.es_calculado = true
    }
  }
  
  return rubrosConTotales
}

/**
 * Función para obtener el valor a mostrar de un rubro
 * Usar esta función para mostrar valores consistentes en toda la aplicación
 * CORRECCIÓN: Siempre retorna números, nunca strings
 */
export function obtenerValorMostrar(rubro: RubroConTotales | RubroCalculable): number {
  // Si tiene total_calculado (ya procesado), usarlo
  if ('total_calculado' in rubro && rubro.total_calculado !== undefined) {
    return Number(rubro.total_calculado) || 0
  }
  
  // Si no, usar el valor original
  return Number(rubro.presupuesto_inicial) || 0
}

/**
 * Función para determinar si un valor es editable
 * Solo las cuentas tipo 'C' son editables
 */
export function esValorEditable(rubro: RubroCalculable): boolean {
  return rubro.tipo === 'C'
}

/**
 * Función para verificar si un rubro tiene hijos
 * Útil para validaciones de eliminación y restructuración
 */
export function tieneHijos(codigoPadre: string, rubros: RubroCalculable[]): boolean {
  return rubros.some(rubro => {
    const codigo = rubro.codigo_completo || rubro.codigo
    return codigo.startsWith(codigoPadre + '.') && codigo !== codigoPadre
  })
}

/**
 * Función para obtener todos los hijos directos de un rubro
 */
export function obtenerHijosDirectos(codigoPadre: string, rubros: RubroCalculable[]): RubroCalculable[] {
  return rubros.filter(rubro => {
    const codigo = rubro.codigo_completo || rubro.codigo
    if (!codigo.startsWith(codigoPadre + '.')) return false
    
    // Verificar que es hijo directo (no nieto)
    const partesDespuesPadre = codigo.substring(codigoPadre.length + 1)
    return !partesDespuesPadre.includes('.')
  })
}

/**
 * Función para obtener toda la descendencia de un rubro (hijos, nietos, etc.)
 */
export function obtenerDescendencia(codigoPadre: string, rubros: RubroCalculable[]): RubroCalculable[] {
  return rubros.filter(rubro => {
    const codigo = rubro.codigo_completo || rubro.codigo
    return codigo.startsWith(codigoPadre + '.') && codigo !== codigoPadre
  })
}

/**
 * Función para aplicar cambios a un rubro y recalcular totales automáticamente
 * Útil para operaciones de adición, reducción, etc.
 */
export function aplicarCambioYRecalcular(
  rubros: RubroCalculable[],
  codigoRubro: string,
  nuevoValor: number,
  nuevoTipo?: 'A' | 'C'
): RubroConTotales[] {
  // Aplicar el cambio al rubro específico
  const rubrosActualizados = rubros.map(rubro => {
    const codigo = rubro.codigo_completo || rubro.codigo
    if (codigo === codigoRubro) {
      return {
        ...rubro,
        presupuesto_inicial: nuevoValor,
        tipo: nuevoTipo || rubro.tipo
      }
    }
    return rubro
  })
  
  // Recalcular totales jerárquicos
  return calcularTotalesJerarquicos(rubrosActualizados)
}

/**
 * Función para formatear valores según el estándar colombiano
 * Reutilizable en toda la aplicación
 */
export function formatearValorColombiano(value: number | string | null | undefined): string {
  const numValue = typeof value === 'string' ? parseFloat(value) : value
  
  if (!numValue || isNaN(numValue) || numValue === 0) return '$0,00'
  
  // Formatear con 2 decimales siempre
  const formatted = numValue.toFixed(2)
  
  // Separar la parte entera de los decimales
  const [integerPart, decimalPart] = formatted.split('.')
  
  // Agregar comillas simples como separadores de miles
  const formattedInteger = integerPart.replace(/\B(?=(\d{3})+(?!\d))/g, "'")
  
  return `$${formattedInteger},${decimalPart}`
}
