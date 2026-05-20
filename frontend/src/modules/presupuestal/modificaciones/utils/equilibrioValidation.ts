/**
 * Utilidades para validación de equilibrio presupuestal
 * Valida que las modificaciones cumplan con las reglas de equilibrio según el tipo
 */

import { TipoModificacion } from '../types/modificaciones.types'

export interface DetalleRubro {
    valor: number
    tipo_movimiento?: 'AUMENTO' | 'DISMINUCION'
}

export interface ResultadoEquilibrio {
    equilibrado: boolean
    diferencia: number
    mensaje: string
    tipo: 'success' | 'warning' | 'error'
}

/**
 * Valida el equilibrio para modificaciones de ADICIÓN o REDUCCIÓN
 * Regla: Total Ingresos debe ser igual a Total Gastos
 */
export function validarEquilibrioAdicionReduccion(
    rubrosIngresos: DetalleRubro[],
    rubrosGastos: DetalleRubro[]
): ResultadoEquilibrio {
    const totalIngresos = rubrosIngresos.reduce((sum, r) => sum + (r.valor || 0), 0)
    const totalGastos = rubrosGastos.reduce((sum, r) => sum + (r.valor || 0), 0)
    const diferencia = totalIngresos - totalGastos

    if (Math.abs(diferencia) < 0.01) {
        return {
            equilibrado: true,
            diferencia: 0,
            mensaje: '✅ El presupuesto está equilibrado',
            tipo: 'success'
        }
    }

    if (diferencia > 0) {
        return {
            equilibrado: false,
            diferencia,
            mensaje: `⚠️ Ingresos exceden gastos por $${diferencia.toLocaleString('es-CO')}`,
            tipo: 'warning'
        }
    }

    return {
        equilibrado: false,
        diferencia,
        mensaje: `⚠️ Gastos exceden ingresos por $${Math.abs(diferencia).toLocaleString('es-CO')}`,
        tipo: 'warning'
    }
}

/**
 * Valida el equilibrio para TRASLADOS (Créditos/Contracréditos)
 * Regla: La suma de todos los movimientos debe ser cero
 */
export function validarEquilibrioTraslados(
    rubrosGastos: DetalleRubro[]
): ResultadoEquilibrio {
    const total = rubrosGastos.reduce((sum, r) => {
        const valor = r.valor || 0
        // Si tiene tipo_movimiento, usarlo; si no, inferir del signo
        if (r.tipo_movimiento) {
            return sum + (r.tipo_movimiento === 'AUMENTO' ? valor : -valor)
        }
        return sum + valor
    }, 0)

    if (Math.abs(total) < 0.01) {
        return {
            equilibrado: true,
            diferencia: 0,
            mensaje: '✅ Los traslados están equilibrados (suma = 0)',
            tipo: 'success'
        }
    }

    return {
        equilibrado: false,
        diferencia: total,
        mensaje: `⚠️ Los traslados no suman cero. Diferencia: $${Math.abs(total).toLocaleString('es-CO')}`,
        tipo: 'warning'
    }
}

/**
 * Valida el equilibrio según el tipo de modificación
 */
export function validarEquilibrio(
    tiposModificacion: TipoModificacion[],
    rubrosIngresos: DetalleRubro[],
    rubrosGastos: DetalleRubro[]
): ResultadoEquilibrio {
    // Si no hay tipos seleccionados, no validar
    if (!tiposModificacion || tiposModificacion.length === 0) {
        return {
            equilibrado: true,
            diferencia: 0,
            mensaje: 'Seleccione un tipo de modificación',
            tipo: 'warning'
        }
    }

    // Si no hay rubros, no hay nada que validar
    if (rubrosIngresos.length === 0 && rubrosGastos.length === 0) {
        return {
            equilibrado: true,
            diferencia: 0,
            mensaje: 'Agregue rubros para validar equilibrio',
            tipo: 'warning'
        }
    }

    // Determinar qué tipo de validación aplicar
    const tiposQueRequierenEquilibrioIngresoGasto = [
        TipoModificacion.ADICION,
        TipoModificacion.REDUCCION
    ]

    const requiereEquilibrioIngresoGasto = tiposModificacion.some(tipo =>
        tiposQueRequierenEquilibrioIngresoGasto.includes(tipo)
    )

    if (requiereEquilibrioIngresoGasto) {
        return validarEquilibrioAdicionReduccion(rubrosIngresos, rubrosGastos)
    }

    // Para traslados (CREDITO, CONTRACREDITO)
    const esTraslado = tiposModificacion.some(tipo =>
        [TipoModificacion.CREDITO, TipoModificacion.CONTRACREDITO].includes(tipo)
    )

    if (esTraslado) {
        return validarEquilibrioTraslados(rubrosGastos)
    }

    // Para otros tipos (APLAZAMIENTO, DESAPLAZAMIENTO), no requieren equilibrio estricto
    return {
        equilibrado: true,
        diferencia: 0,
        mensaje: '✓ Este tipo de modificación no requiere equilibrio',
        tipo: 'success'
    }
}
