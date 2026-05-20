/**
 * Tests unitarios: Modulo Beneficiarios
 * Cubre: validadores Zod, validadores individuales
 */

import { describe, test, expect } from 'vitest'

import {
  beneficiarioSchema,
  validators,
} from '../validators/beneficiario.validators'

import {
  TipoBeneficiario,
  TipoPersona,
  TipoIdentificacion,
  EstadoBeneficiario,
} from '../types/beneficiarios.types'

// ============================================================================
// HELPERS: datos de prueba base
// ============================================================================

/** Beneficiario persona natural valido */
const personaNaturalValida = {
  tipo_beneficiario: TipoBeneficiario.EMPLEADO,
  tipo_persona: TipoPersona.NATURAL,
  tipo_identificacion: TipoIdentificacion.CC,
  numero_identificacion: '1234567890',
  primer_nombre: 'Carlos',
  segundo_nombre: 'Andres',
  primer_apellido: 'Garcia',
  segundo_apellido: 'Lopez',
  razon_social: '',
  direccion: 'Calle 100 No 20-30 Bogota',
  ciudad: '',
  departamento: '',
  telefono: '',
  email: '',
  cargo: '',
  fecha_nacimiento: '',
}

/** Beneficiario persona juridica valido */
const personaJuridicaValida = {
  tipo_beneficiario: TipoBeneficiario.PROVEEDOR,
  tipo_persona: TipoPersona.JURIDICA,
  tipo_identificacion: TipoIdentificacion.NIT,
  numero_identificacion: '900123456-1',
  primer_nombre: '',
  segundo_nombre: '',
  primer_apellido: '',
  segundo_apellido: '',
  razon_social: 'Empresa de Prueba S.A.S.',
  direccion: 'Carrera 50 No 10-15 Medellin',
  ciudad: '',
  departamento: '',
  telefono: '',
  email: '',
  cargo: '',
  fecha_nacimiento: '',
}

// ============================================================================
// SCHEMA BENEFICIARIO - PERSONA NATURAL
// ============================================================================

describe('beneficiarioSchema - Persona Natural', () => {
  test('persona natural valida pasa la validacion', () => {
    const resultado = beneficiarioSchema.safeParse(personaNaturalValida)
    expect(resultado.success).toBe(true)
  })

  test('persona natural sin primer_nombre falla', () => {
    const datos = { ...personaNaturalValida, primer_nombre: '' }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(false)
  })

  test('persona natural sin primer_apellido falla', () => {
    const datos = { ...personaNaturalValida, primer_apellido: '' }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(false)
  })

  test('persona natural sin direccion falla', () => {
    const datos = { ...personaNaturalValida, direccion: 'Calle 1' }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(false)
  })
})

// ============================================================================
// SCHEMA BENEFICIARIO - PERSONA JURIDICA
// ============================================================================

describe('beneficiarioSchema - Persona Juridica', () => {
  test('persona juridica valida pasa la validacion', () => {
    const resultado = beneficiarioSchema.safeParse(personaJuridicaValida)
    expect(resultado.success).toBe(true)
  })

  test('persona juridica sin razon_social falla', () => {
    const datos = { ...personaJuridicaValida, razon_social: '' }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(false)
  })

  test('NIT con persona natural falla (validacion cruzada)', () => {
    const datos = {
      ...personaNaturalValida,
      tipo_identificacion: TipoIdentificacion.NIT,
    }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(false)
  })
})

// ============================================================================
// VALIDADORES INDIVIDUALES
// ============================================================================

describe('validators.cedula', () => {
  test('cedula valida de 10 digitos', () => {
    const resultado = validators.cedula.safeParse('1234567890')
    expect(resultado.success).toBe(true)
  })

  test('cedula con menos de 6 digitos falla', () => {
    const resultado = validators.cedula.safeParse('12345')
    expect(resultado.success).toBe(false)
  })

  test('cedula con letras falla', () => {
    const resultado = validators.cedula.safeParse('123ABC7890')
    expect(resultado.success).toBe(false)
  })
})

describe('validators.nit', () => {
  test('NIT con digito verificacion es valido', () => {
    const resultado = validators.nit.safeParse('900123456-1')
    expect(resultado.success).toBe(true)
  })

  test('NIT sin digito verificacion es valido', () => {
    const resultado = validators.nit.safeParse('900123456')
    expect(resultado.success).toBe(true)
  })

  test('NIT muy corto falla', () => {
    const resultado = validators.nit.safeParse('12345')
    expect(resultado.success).toBe(false)
  })
})

describe('validators.email', () => {
  test('email valido pasa', () => {
    const resultado = validators.email.safeParse('test@example.com')
    expect(resultado.success).toBe(true)
  })

  test('email invalido falla', () => {
    const resultado = validators.email.safeParse('no-es-email')
    expect(resultado.success).toBe(false)
  })

  test('string vacio es aceptado (campo opcional)', () => {
    const resultado = validators.email.safeParse('')
    expect(resultado.success).toBe(true)
  })
})

describe('validators.telefono', () => {
  test('telefono celular colombiano valido', () => {
    const resultado = validators.telefono.safeParse('3001234567')
    expect(resultado.success).toBe(true)
  })

  test('telefono con formato parentesis valido', () => {
    const resultado = validators.telefono.safeParse('(601)1234567')
    expect(resultado.success).toBe(true)
  })

  test('telefono con letras falla', () => {
    const resultado = validators.telefono.safeParse('300ABC4567')
    expect(resultado.success).toBe(false)
  })
})

describe('validators.direccion', () => {
  test('direccion con 10+ caracteres es valida', () => {
    const resultado = validators.direccion.safeParse('Calle 100 No 20-30')
    expect(resultado.success).toBe(true)
  })

  test('direccion con menos de 10 caracteres falla', () => {
    const resultado = validators.direccion.safeParse('Calle 1')
    expect(resultado.success).toBe(false)
  })
})
