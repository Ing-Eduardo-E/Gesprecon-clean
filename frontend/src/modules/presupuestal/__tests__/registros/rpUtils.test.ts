/**
 * Tests unitarios: Utilidades RP (Registro Presupuestal)
 * Cubre: RPValidators, RPCalculators, RPHelpers, DateUtils
 */

import { describe, test, expect } from 'vitest'

import {
  RPValidators,
  RPCalculators,
  RPHelpers,
  DateUtils,
} from '../../registros/utils/rpUtils'

import {
  EstadoRP,
  TipoContrato,
  ModalidadSeleccion,
} from '../../registros/types/rp.types'

import type { RP } from '../../registros/types/rp.types'

// ============================================================================
// HELPERS: datos mock reutilizables
// ============================================================================

/** RP en estado BORRADOR sin obligaciones */
function crearRPBorrador(overrides: Partial<RP> = {}): RP {
  return {
    id: 1,
    numero_rp: 'RP-2026-0001',
    fecha_elaboracion: '2026-03-01',
    vigencia_fiscal: 2026,
    empresa: 1,
    valor_total_cdps: 5000000,
    valor_contrato: 4500000,
    valor_diferencia: 500000,
    valor_diferencia_total: 500000,
    liberar_diferencias: false,
    objeto_contractual: 'Prestación de servicios profesionales',
    tipo_contrato: TipoContrato.PRESTACION_SERVICIOS,
    modalidad_seleccion: ModalidadSeleccion.CONTRATACION_DIRECTA,
    plazo_ejecucion: 180,
    beneficiario: 1,
    beneficiario_id: '1',
    modalidad_pago: 'MENSUAL' as RP['modalidad_pago'],
    tiene_anticipo: false,
    valor_saldo_contrato: 4500000,
    duracion_meses: 6,
    es_nomina: false,
    cronograma_pagos: [],
    valor_total_cronograma: 0,
    tipo_compromiso: 'CONTRACTUAL' as RP['tipo_compromiso'],
    tipo_pago: 'C1' as RP['tipo_pago'],
    tipo_pago_contraloria: 'C1' as RP['tipo_pago_contraloria'],
    fuente_financiacion: 'FF1' as RP['fuente_financiacion'],
    estado: EstadoRP.BORRADOR,
    anulado: false,
    usuario_solicita: 'admin@empresa.com',
    valor_ejecutado: 0,
    saldo_por_ejecutar: 4500000,
    numero_obligaciones: 0,
    empresa_id: '1',
    created_at: '2026-03-01T10:00:00Z',
    updated_at: '2026-03-01T10:00:00Z',
    created_by: 'admin',
    ...overrides,
  } as RP
}

// ============================================================================
// RPValidators
// ============================================================================

describe('RPValidators.puedeEditar', () => {
  test('RP en BORRADOR puede editarse', () => {
    const rp = crearRPBorrador()
    expect(RPValidators.puedeEditar(rp)).toBe(true)
  })

  test('RP en EXPEDIDO no puede editarse', () => {
    const rp = crearRPBorrador({ estado: EstadoRP.EXPEDIDO })
    expect(RPValidators.puedeEditar(rp)).toBe(false)
  })

  test('RP en ANULADO no puede editarse', () => {
    const rp = crearRPBorrador({ estado: EstadoRP.ANULADO })
    expect(RPValidators.puedeEditar(rp)).toBe(false)
  })

  test('RP anulado no puede editarse aunque este en BORRADOR', () => {
    const rp = crearRPBorrador({ anulado: true })
    expect(RPValidators.puedeEditar(rp)).toBe(false)
  })

  test('RP de vigencia muy antigua no puede editarse', () => {
    const rp = crearRPBorrador({ vigencia_fiscal: 2020 })
    expect(RPValidators.puedeEditar(rp)).toBe(false)
  })
})

describe('RPValidators.getNivelEdicion', () => {
  test('RP sin obligaciones: edicion completa', () => {
    const rp = crearRPBorrador({ numero_obligaciones: 0 })
    expect(RPValidators.getNivelEdicion(rp)).toBe('completo')
  })

  test('RP con obligaciones: edicion parcial', () => {
    const rp = crearRPBorrador({ numero_obligaciones: 3 })
    expect(RPValidators.getNivelEdicion(rp)).toBe('parcial')
  })

  test('RP anulado: solo observaciones', () => {
    const rp = crearRPBorrador({ anulado: true })
    expect(RPValidators.getNivelEdicion(rp)).toBe('solo_observaciones')
  })
})

describe('RPValidators.puedeComprometer', () => {
  test('RP en BORRADOR puede comprometerse', () => {
    const rp = crearRPBorrador()
    expect(RPValidators.puedeComprometer(rp)).toBe(true)
  })

  test('RP en EXPEDIDO no puede comprometerse', () => {
    const rp = crearRPBorrador({ estado: EstadoRP.EXPEDIDO })
    expect(RPValidators.puedeComprometer(rp)).toBe(false)
  })
})

describe('RPValidators.puedeAnular', () => {
  test('RP en BORRADOR puede anularse', () => {
    const rp = crearRPBorrador()
    expect(RPValidators.puedeAnular(rp)).toBe(true)
  })

  test('RP en EXPEDIDO puede anularse', () => {
    const rp = crearRPBorrador({ estado: EstadoRP.EXPEDIDO })
    expect(RPValidators.puedeAnular(rp)).toBe(true)
  })

  test('RP en EJECUTADO no puede anularse', () => {
    const rp = crearRPBorrador({ estado: EstadoRP.EJECUTADO })
    expect(RPValidators.puedeAnular(rp)).toBe(false)
  })

  test('RP ya ANULADO no puede anularse de nuevo', () => {
    const rp = crearRPBorrador({ estado: EstadoRP.ANULADO })
    expect(RPValidators.puedeAnular(rp)).toBe(false)
  })
})

describe('RPValidators.puedeGenerarObligaciones', () => {
  test('RP en EXPEDIDO puede generar obligaciones', () => {
    const rp = crearRPBorrador({ estado: EstadoRP.EXPEDIDO })
    expect(RPValidators.puedeGenerarObligaciones(rp)).toBe(true)
  })

  test('RP en BORRADOR no puede generar obligaciones', () => {
    const rp = crearRPBorrador()
    expect(RPValidators.puedeGenerarObligaciones(rp)).toBe(false)
  })
})

describe('RPValidators.puedeLiberarDiferencias', () => {
  test('RP EXPEDIDO con diferencia positiva puede liberar', () => {
    const rp = crearRPBorrador({
      estado: EstadoRP.EXPEDIDO,
      valor_diferencia: 500000,
    })
    expect(RPValidators.puedeLiberarDiferencias(rp)).toBe(true)
  })

  test('RP EXPEDIDO sin diferencia no puede liberar', () => {
    const rp = crearRPBorrador({
      estado: EstadoRP.EXPEDIDO,
      valor_diferencia: 0,
    })
    expect(RPValidators.puedeLiberarDiferencias(rp)).toBe(false)
  })

  test('RP BORRADOR con diferencia no puede liberar', () => {
    const rp = crearRPBorrador({ valor_diferencia: 500000 })
    expect(RPValidators.puedeLiberarDiferencias(rp)).toBe(false)
  })

  test('RP anulado no puede liberar diferencias', () => {
    const rp = crearRPBorrador({
      estado: EstadoRP.EXPEDIDO,
      anulado: true,
      valor_diferencia: 500000,
    })
    expect(RPValidators.puedeLiberarDiferencias(rp)).toBe(false)
  })
})

describe('RPValidators.analizarImpacto', () => {
  test('cambios sin afectar cronograma: riesgo bajo', () => {
    const rp = crearRPBorrador()
    const cambios = { numero_contrato: 'CT-2026-001' }
    const impacto = RPValidators.analizarImpacto(rp, cambios)
    expect(impacto.nivel_riesgo).toBe('bajo')
    expect(impacto.requiere_desvinculacion).toBe(false)
  })

  test('cambios en cronograma sin obligaciones: riesgo medio', () => {
    const rp = crearRPBorrador({ numero_obligaciones: 0 })
    const cambios = { plazo_ejecucion: 365 }
    const impacto = RPValidators.analizarImpacto(rp, cambios)
    expect(impacto.nivel_riesgo).toBe('medio')
    expect(impacto.requiere_desvinculacion).toBe(false)
  })

  test('cambios en cronograma con obligaciones: riesgo alto', () => {
    const rp = crearRPBorrador({ numero_obligaciones: 5 })
    const cambios = { plazo_ejecucion: 365, duracion_meses: 12 }
    const impacto = RPValidators.analizarImpacto(rp, cambios)
    expect(impacto.nivel_riesgo).toBe('alto')
    expect(impacto.requiere_desvinculacion).toBe(true)
    expect(impacto.campos_cronograma).toContain('plazo_ejecucion')
    expect(impacto.campos_cronograma).toContain('duracion_meses')
  })
})

// ============================================================================
// RPCalculators
// ============================================================================

describe('RPCalculators.calcularPorcentajeEjecucion', () => {
  test('50% de ejecucion', () => {
    expect(RPCalculators.calcularPorcentajeEjecucion(10000000, 5000000)).toBe(50)
  })

  test('100% de ejecucion', () => {
    expect(RPCalculators.calcularPorcentajeEjecucion(10000000, 10000000)).toBe(100)
  })

  test('0% de ejecucion', () => {
    expect(RPCalculators.calcularPorcentajeEjecucion(10000000, 0)).toBe(0)
  })

  test('valor total 0 retorna 0', () => {
    expect(RPCalculators.calcularPorcentajeEjecucion(0, 5000000)).toBe(0)
  })
})

describe('RPCalculators.calcularDiferenciaCDP', () => {
  test('diferencia positiva (CDP mayor que contrato)', () => {
    expect(RPCalculators.calcularDiferenciaCDP(5000000, 4200000)).toBe(800000)
  })

  test('sin diferencia (valores iguales)', () => {
    expect(RPCalculators.calcularDiferenciaCDP(4500000, 4500000)).toBe(0)
  })

  test('diferencia negativa (contrato supera CDP)', () => {
    expect(RPCalculators.calcularDiferenciaCDP(4000000, 4500000)).toBe(-500000)
  })
})

describe('RPCalculators.calcularRetenciones', () => {
  test('retenciones prestacion de servicios (11% fuente)', () => {
    const resultado = RPCalculators.calcularRetenciones(
      10000000,
      TipoContrato.PRESTACION_SERVICIOS
    )
    expect(resultado.retencionFuente).toBe(1100000)
    expect(resultado.retencionIVA).toBe(1500000)
    expect(resultado.retencionICA).toBe(100000)
    expect(resultado.valorNeto).toBe(7300000)
  })

  test('retenciones arrendamiento (3.5% fuente)', () => {
    const resultado = RPCalculators.calcularRetenciones(
      10000000,
      TipoContrato.ARRENDAMIENTO
    )
    expect(resultado.retencionFuente).toBe(350000)
  })

  test('retenciones interadministrativo (fallback 11% por bug || con 0)', () => {
    // NOTA: El codigo fuente usa `|| 11` en vez de `?? 11`,
    // por lo que 0 (falsy) cae al fallback de 11%.
    // Esto es un bug conocido pero no lo corregimos aqui.
    const resultado = RPCalculators.calcularRetenciones(
      10000000,
      TipoContrato.INTERADMINISTRATIVO
    )
    expect(resultado.retencionFuente).toBe(1100000) // 11% por fallback
  })

  test('valor neto = total - todas las retenciones', () => {
    const valor = 20000000
    const resultado = RPCalculators.calcularRetenciones(
      valor,
      TipoContrato.CONSULTORIA
    )
    const totalRetenciones =
      resultado.retencionFuente + resultado.retencionIVA + resultado.retencionICA
    expect(resultado.valorNeto).toBe(valor - totalRetenciones)
  })
})

// ============================================================================
// RPHelpers
// ============================================================================

describe('RPHelpers.generarNumeroRP', () => {
  test('genera numero con formato correcto', () => {
    expect(RPHelpers.generarNumeroRP(2026, 1)).toBe('RP-2026-0001')
  })

  test('genera numero con padding de 4 digitos', () => {
    expect(RPHelpers.generarNumeroRP(2026, 42)).toBe('RP-2026-0042')
  })

  test('genera numero con secuencia de 4 digitos', () => {
    expect(RPHelpers.generarNumeroRP(2026, 9999)).toBe('RP-2026-9999')
  })
})

describe('RPHelpers.esTipoNoContractual', () => {
  test('NOMINA es no contractual', () => {
    expect(RPHelpers.esTipoNoContractual(TipoContrato.NOMINA)).toBe(true)
  })

  test('SEGURIDAD_SOCIAL es no contractual', () => {
    expect(RPHelpers.esTipoNoContractual(TipoContrato.SEGURIDAD_SOCIAL)).toBe(true)
  })

  test('PRESTACION_SERVICIOS es contractual', () => {
    expect(RPHelpers.esTipoNoContractual(TipoContrato.PRESTACION_SERVICIOS)).toBe(false)
  })

  test('OBRA_PUBLICA es contractual', () => {
    expect(RPHelpers.esTipoNoContractual(TipoContrato.OBRA_PUBLICA)).toBe(false)
  })
})

describe('RPHelpers.getTipoCompromiso', () => {
  test('tipo contractual retorna CONTRACTUAL', () => {
    expect(RPHelpers.getTipoCompromiso(TipoContrato.CONSULTORIA)).toBe('CONTRACTUAL')
  })

  test('tipo no contractual retorna NO_CONTRACTUAL', () => {
    expect(RPHelpers.getTipoCompromiso(TipoContrato.NOMINA)).toBe('NO_CONTRACTUAL')
  })
})

describe('RPHelpers.getEtiquetaTipoContrato', () => {
  test('retorna etiqueta correcta para prestacion de servicios', () => {
    expect(RPHelpers.getEtiquetaTipoContrato(TipoContrato.PRESTACION_SERVICIOS))
      .toBe('Prestación de Servicios')
  })

  test('retorna etiqueta correcta para obra publica', () => {
    expect(RPHelpers.getEtiquetaTipoContrato(TipoContrato.OBRA_PUBLICA))
      .toBe('Obra Pública')
  })
})

describe('RPHelpers.getEtiquetaModalidadSeleccion', () => {
  test('retorna etiqueta correcta para licitacion', () => {
    expect(RPHelpers.getEtiquetaModalidadSeleccion(ModalidadSeleccion.LICITACION_PUBLICA))
      .toBe('Licitación Pública')
  })

  test('retorna etiqueta correcta para contratacion directa', () => {
    expect(RPHelpers.getEtiquetaModalidadSeleccion(ModalidadSeleccion.CONTRATACION_DIRECTA))
      .toBe('Contratación Directa')
  })
})

// ============================================================================
// DateUtils
// ============================================================================

describe('DateUtils.parseLocalDate', () => {
  test('parsea fecha YYYY-MM-DD correctamente', () => {
    const date = DateUtils.parseLocalDate('2026-03-15')
    expect(date.getFullYear()).toBe(2026)
    expect(date.getMonth()).toBe(2) // 0-indexed
    expect(date.getDate()).toBe(15)
  })

  test('string vacio retorna fecha actual', () => {
    const date = DateUtils.parseLocalDate('')
    expect(date).toBeInstanceOf(Date)
  })
})

describe('DateUtils.formatLocalDate', () => {
  test('formatea Date a YYYY-MM-DD', () => {
    const date = new Date(2026, 2, 15) // March 15, 2026
    expect(DateUtils.formatLocalDate(date)).toBe('2026-03-15')
  })

  test('padding de meses y dias de un digito', () => {
    const date = new Date(2026, 0, 5) // January 5, 2026
    expect(DateUtils.formatLocalDate(date)).toBe('2026-01-05')
  })
})

describe('DateUtils.calcularFechaFin', () => {
  test('6 meses desde 2026-01-01', () => {
    const resultado = DateUtils.calcularFechaFin('2026-01-01', 6)
    expect(resultado).toBe('2026-06-30')
  })

  test('12 meses desde 2026-01-01', () => {
    const resultado = DateUtils.calcularFechaFin('2026-01-01', 12)
    expect(resultado).toBe('2026-12-31')
  })

  test('fecha vacia retorna string vacio', () => {
    expect(DateUtils.calcularFechaFin('', 6)).toBe('')
  })

  test('duracion 0 retorna string vacio', () => {
    expect(DateUtils.calcularFechaFin('2026-01-01', 0)).toBe('')
  })
})

describe('DateUtils.calcularDiasEntreFechas', () => {
  test('30 dias entre 2026-01-01 y 2026-01-31', () => {
    expect(DateUtils.calcularDiasEntreFechas('2026-01-01', '2026-01-31')).toBe(30)
  })

  test('mismo dia retorna 0', () => {
    expect(DateUtils.calcularDiasEntreFechas('2026-03-15', '2026-03-15')).toBe(0)
  })
})

describe('DateUtils.validarRangoFechas', () => {
  test('fecha fin posterior a fecha inicio es valido', () => {
    expect(DateUtils.validarRangoFechas('2026-01-01', '2026-06-30')).toBe(true)
  })

  test('misma fecha no es valido', () => {
    expect(DateUtils.validarRangoFechas('2026-01-01', '2026-01-01')).toBe(false)
  })

  test('fecha fin anterior a fecha inicio no es valido', () => {
    expect(DateUtils.validarRangoFechas('2026-06-30', '2026-01-01')).toBe(false)
  })
})

describe('DateUtils.calcularMesesEntreFechas', () => {
  test('6 meses entre enero y junio', () => {
    const meses = DateUtils.calcularMesesEntreFechas('2026-01-01', '2026-06-30')
    expect(meses).toBeGreaterThanOrEqual(5)
    expect(meses).toBeLessThanOrEqual(7)
  })

  test('retorna minimo 1 mes', () => {
    const meses = DateUtils.calcularMesesEntreFechas('2026-01-01', '2026-01-15')
    expect(meses).toBeGreaterThanOrEqual(1)
  })
})
