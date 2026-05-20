/**
 * Tests unitarios: Utilidades de validacion y calculo del modulo presupuestal
 * Cubre: calculos CDP, validaciones CDP, formato moneda, equilibrio presupuestal
 */

import { describe, test, expect } from 'vitest'

// --- Calculos CDP ---
import {
  sumarValores,
  calcularDisponibilidad,
  calcularPorcentajeEjecucion,
  calcularDiferenciaPorcentual,
  distribuirValorProporcional,
  aplicarPorcentaje,
  calcularDiasTranscurridos,
} from '../../disponibilidades/utils/calculos'

// --- Validaciones CDP ---
import {
  validarVigenciaFiscal,
  validarTextoMinimo,
  validarDiasVigencia,
  validarFecha,
  calcularFechaVencimiento,
  puedeEditarseCDP,
  puedeAnularseCDP,
} from '../../disponibilidades/utils/validacionesCDP'

// --- Formato moneda ---
import {
  formatearValor,
  formatearNumero,
  parsearValorFormateado,
  esValorValidoCDP,
  redondearValor,
  calcularDiferencia,
} from '../../disponibilidades/utils/formatoCurrency'

// --- Equilibrio presupuestal ---
import {
  validarEquilibrioAdicionReduccion,
  validarEquilibrioTraslados,
  validarEquilibrio,
} from '../../modificaciones/utils/equilibrioValidation'

import { TipoModificacion } from '../../modificaciones/types/modificaciones.types'
import { EstadoCDP } from '../../disponibilidades/types/cdp.types'

// ============================================================================
// CALCULOS CDP
// ============================================================================

describe('sumarValores', () => {
  test('suma array de numeros correctamente', () => {
    expect(sumarValores([100, 200, 300])).toBe(600)
  })

  test('retorna 0 para array vacio', () => {
    expect(sumarValores([])).toBe(0)
  })

  test('maneja valores con decimales y redondea a 2 decimales', () => {
    expect(sumarValores([0.1, 0.2])).toBe(0.3)
  })

  test('trata valores falsy como 0', () => {
    expect(sumarValores([100, 0, 200])).toBe(300)
  })
})

describe('calcularDisponibilidad', () => {
  test('disponibilidad suficiente', () => {
    const resultado = calcularDisponibilidad(1000000, 300000, 200000)
    expect(resultado.esDisponible).toBe(true)
    expect(resultado.valorDisponible).toBe(700000)
    expect(resultado.diferencia).toBe(500000)
  })

  test('disponibilidad exacta', () => {
    const resultado = calcularDisponibilidad(1000000, 500000, 500000)
    expect(resultado.esDisponible).toBe(true)
    expect(resultado.diferencia).toBe(0)
    expect(resultado.mensaje).toContain('100%')
  })

  test('disponibilidad insuficiente', () => {
    const resultado = calcularDisponibilidad(1000000, 800000, 300000)
    expect(resultado.esDisponible).toBe(false)
    expect(resultado.diferencia).toBe(-100000)
  })

  test('porcentaje de uso se calcula correctamente', () => {
    const resultado = calcularDisponibilidad(1000000, 0, 500000)
    expect(resultado.porcentajeUso).toBe(50)
  })
})

describe('calcularPorcentajeEjecucion', () => {
  test('calcula porcentaje correctamente', () => {
    expect(calcularPorcentajeEjecucion(500000, 1000000)).toBe(50)
  })

  test('retorna 0 cuando aprobado es 0', () => {
    expect(calcularPorcentajeEjecucion(500000, 0)).toBe(0)
  })

  test('100% de ejecucion', () => {
    expect(calcularPorcentajeEjecucion(1000000, 1000000)).toBe(100)
  })
})

describe('calcularDiferenciaPorcentual', () => {
  test('incremento del 50%', () => {
    expect(calcularDiferenciaPorcentual(150, 100)).toBe(50)
  })

  test('decremento del 25%', () => {
    expect(calcularDiferenciaPorcentual(75, 100)).toBe(-25)
  })

  test('valor anterior 0 con actual positivo retorna 100', () => {
    expect(calcularDiferenciaPorcentual(500, 0)).toBe(100)
  })

  test('ambos valores 0 retorna 0', () => {
    expect(calcularDiferenciaPorcentual(0, 0)).toBe(0)
  })
})

describe('distribuirValorProporcional', () => {
  test('distribuye equitativamente', () => {
    const resultado = distribuirValorProporcional(1000, [50, 50])
    expect(resultado).toEqual([500, 500])
  })

  test('distribuye con proporciones 70/30', () => {
    const resultado = distribuirValorProporcional(1000, [70, 30])
    expect(resultado[0]).toBe(700)
    expect(resultado[1]).toBe(300)
  })

  test('proporciones todas 0 retorna array de ceros', () => {
    const resultado = distribuirValorProporcional(1000, [0, 0, 0])
    expect(resultado).toEqual([0, 0, 0])
  })
})

describe('aplicarPorcentaje', () => {
  test('incremento del 10%', () => {
    expect(aplicarPorcentaje(1000, 10)).toBe(1100)
  })

  test('descuento del 20%', () => {
    expect(aplicarPorcentaje(1000, -20)).toBe(800)
  })

  test('0% no cambia el valor', () => {
    expect(aplicarPorcentaje(1000, 0)).toBe(1000)
  })
})

describe('calcularDiasTranscurridos', () => {
  test('calcula dias entre dos fechas', () => {
    expect(calcularDiasTranscurridos('2026-01-01', '2026-01-31')).toBe(30)
  })

  test('mismo dia retorna 0', () => {
    expect(calcularDiasTranscurridos('2026-03-15', '2026-03-15')).toBe(0)
  })
})

// ============================================================================
// VALIDACIONES CDP
// ============================================================================

describe('validarVigenciaFiscal', () => {
  test('vigencia 2026 es valida', () => {
    expect(validarVigenciaFiscal(2026)).toBe(true)
  })

  test('vigencia 2019 es invalida (fuera de rango)', () => {
    expect(validarVigenciaFiscal(2019)).toBe(false)
  })

  test('vigencia 2036 es invalida (fuera de rango)', () => {
    expect(validarVigenciaFiscal(2036)).toBe(false)
  })

  test('undefined es invalido', () => {
    expect(validarVigenciaFiscal(undefined)).toBe(false)
  })
})

describe('validarTextoMinimo', () => {
  test('texto con longitud suficiente es valido', () => {
    expect(validarTextoMinimo('Objeto del gasto', 10)).toBe(true)
  })

  test('texto corto es invalido', () => {
    expect(validarTextoMinimo('Hola', 10)).toBe(false)
  })

  test('undefined es invalido', () => {
    expect(validarTextoMinimo(undefined, 3)).toBe(false)
  })

  test('texto con solo espacios es invalido', () => {
    expect(validarTextoMinimo('   ', 3)).toBe(false)
  })
})

describe('validarDiasVigencia', () => {
  test('30 dias es valido', () => {
    expect(validarDiasVigencia(30)).toBe(true)
  })

  test('0 dias es invalido', () => {
    expect(validarDiasVigencia(0)).toBe(false)
  })

  test('366 dias es invalido', () => {
    expect(validarDiasVigencia(366)).toBe(false)
  })

  test('undefined es invalido', () => {
    expect(validarDiasVigencia(undefined)).toBe(false)
  })
})

describe('validarFecha', () => {
  test('fecha valida ISO', () => {
    expect(validarFecha('2026-03-15')).toBe(true)
  })

  test('undefined es invalida', () => {
    expect(validarFecha(undefined)).toBe(false)
  })

  test('string vacio es invalido', () => {
    expect(validarFecha('')).toBe(false)
  })
})

describe('calcularFechaVencimiento', () => {
  test('30 dias desde 2026-01-01', () => {
    expect(calcularFechaVencimiento('2026-01-01', 30)).toBe('2026-01-31')
  })

  test('365 dias desde 2026-01-01', () => {
    expect(calcularFechaVencimiento('2026-01-01', 365)).toBe('2027-01-01')
  })
})

describe('puedeEditarseCDP', () => {
  test('estado ELABORADO permite edicion', () => {
    expect(puedeEditarseCDP(EstadoCDP.ELABORADO)).toBe(true)
  })

  test('estado CERTIFICADO no permite edicion', () => {
    expect(puedeEditarseCDP(EstadoCDP.CERTIFICADO)).toBe(false)
  })

  test('estado ANULADO no permite edicion', () => {
    expect(puedeEditarseCDP(EstadoCDP.ANULADO)).toBe(false)
  })
})

describe('puedeAnularseCDP', () => {
  test('estado ELABORADO permite anulacion', () => {
    expect(puedeAnularseCDP(EstadoCDP.ELABORADO)).toBe(true)
  })

  test('estado ANULADO no permite anulacion', () => {
    expect(puedeAnularseCDP(EstadoCDP.ANULADO)).toBe(false)
  })

  test('estado EXPIRADO no permite anulacion', () => {
    expect(puedeAnularseCDP(EstadoCDP.EXPIRADO)).toBe(false)
  })
})

// ============================================================================
// FORMATO MONEDA
// ============================================================================

describe('formatearValor', () => {
  test('formatea valor como COP sin decimales por defecto', () => {
    const resultado = formatearValor(1234567)
    expect(resultado).toContain('1.234.567')
  })

  test('NaN retorna $0', () => {
    expect(formatearValor(NaN)).toBe('$0')
  })
})

describe('formatearNumero', () => {
  test('formatea numero sin simbolo de moneda', () => {
    const resultado = formatearNumero(1234567)
    expect(resultado).toContain('1.234.567')
    expect(resultado).not.toContain('$')
  })

  test('NaN retorna 0', () => {
    expect(formatearNumero(NaN)).toBe('0')
  })
})

describe('parsearValorFormateado', () => {
  test('parsea formato COP a numero', () => {
    expect(parsearValorFormateado('$1.234.567')).toBe(1234567)
  })

  test('parsea formato con decimales', () => {
    expect(parsearValorFormateado('$1.234.567,89')).toBe(1234567.89)
  })

  test('string vacio retorna 0', () => {
    expect(parsearValorFormateado('')).toBe(0)
  })
})

describe('esValorValidoCDP', () => {
  test('valor positivo es valido', () => {
    expect(esValorValidoCDP(1000000)).toBe(true)
  })

  test('valor 0 es invalido', () => {
    expect(esValorValidoCDP(0)).toBe(false)
  })

  test('valor negativo es invalido', () => {
    expect(esValorValidoCDP(-100)).toBe(false)
  })

  test('NaN es invalido', () => {
    expect(esValorValidoCDP(NaN)).toBe(false)
  })
})

describe('redondearValor', () => {
  test('redondea a 2 decimales', () => {
    expect(redondearValor(1234.5678)).toBe(1234.57)
  })

  test('NaN retorna 0', () => {
    expect(redondearValor(NaN)).toBe(0)
  })
})

describe('calcularDiferencia', () => {
  test('diferencia positiva', () => {
    const resultado = calcularDiferencia(1000, 800)
    expect(resultado.valor).toBe(200)
    expect(resultado.esPositiva).toBe(true)
    expect(resultado.esNegativa).toBe(false)
  })

  test('diferencia negativa', () => {
    const resultado = calcularDiferencia(800, 1000)
    expect(resultado.valor).toBe(-200)
    expect(resultado.esNegativa).toBe(true)
  })

  test('diferencia cero', () => {
    const resultado = calcularDiferencia(500, 500)
    expect(resultado.valor).toBe(0)
    expect(resultado.esCero).toBe(true)
  })
})

// ============================================================================
// EQUILIBRIO PRESUPUESTAL
// ============================================================================

describe('validarEquilibrioAdicionReduccion', () => {
  test('equilibrio cuando ingresos iguales a gastos', () => {
    const ingresos = [{ valor: 1000000 }, { valor: 500000 }]
    const gastos = [{ valor: 1000000 }, { valor: 500000 }]
    const resultado = validarEquilibrioAdicionReduccion(ingresos, gastos)
    expect(resultado.equilibrado).toBe(true)
    expect(resultado.tipo).toBe('success')
  })

  test('desequilibrio: ingresos mayores que gastos', () => {
    const ingresos = [{ valor: 2000000 }]
    const gastos = [{ valor: 1000000 }]
    const resultado = validarEquilibrioAdicionReduccion(ingresos, gastos)
    expect(resultado.equilibrado).toBe(false)
    expect(resultado.diferencia).toBeGreaterThan(0)
  })

  test('desequilibrio: gastos mayores que ingresos', () => {
    const ingresos = [{ valor: 1000000 }]
    const gastos = [{ valor: 2000000 }]
    const resultado = validarEquilibrioAdicionReduccion(ingresos, gastos)
    expect(resultado.equilibrado).toBe(false)
    expect(resultado.diferencia).toBeLessThan(0)
  })
})

describe('validarEquilibrioTraslados', () => {
  test('traslados equilibrados (suma cero)', () => {
    const rubros = [
      { valor: 500000, tipo_movimiento: 'AUMENTO' as const },
      { valor: 500000, tipo_movimiento: 'DISMINUCION' as const },
    ]
    const resultado = validarEquilibrioTraslados(rubros)
    expect(resultado.equilibrado).toBe(true)
  })

  test('traslados desequilibrados', () => {
    const rubros = [
      { valor: 500000, tipo_movimiento: 'AUMENTO' as const },
      { valor: 300000, tipo_movimiento: 'DISMINUCION' as const },
    ]
    const resultado = validarEquilibrioTraslados(rubros)
    expect(resultado.equilibrado).toBe(false)
  })
})

describe('validarEquilibrio', () => {
  test('sin tipos de modificacion retorna equilibrado con aviso', () => {
    const resultado = validarEquilibrio([], [], [])
    expect(resultado.equilibrado).toBe(true)
    expect(resultado.tipo).toBe('warning')
  })

  test('ADICION usa validacion ingreso/gasto', () => {
    const resultado = validarEquilibrio(
      [TipoModificacion.ADICION],
      [{ valor: 1000000 }],
      [{ valor: 1000000 }]
    )
    expect(resultado.equilibrado).toBe(true)
  })

  test('CREDITO usa validacion de traslados', () => {
    const resultado = validarEquilibrio(
      [TipoModificacion.CREDITO],
      [],
      [
        { valor: 500000, tipo_movimiento: 'AUMENTO' as const },
        { valor: 500000, tipo_movimiento: 'DISMINUCION' as const },
      ]
    )
    expect(resultado.equilibrado).toBe(true)
  })

  test('APLAZAMIENTO no requiere equilibrio estricto', () => {
    const resultado = validarEquilibrio(
      [TipoModificacion.APLAZAMIENTO],
      [],
      [{ valor: 1000000 }]
    )
    expect(resultado.equilibrado).toBe(true)
  })
})
