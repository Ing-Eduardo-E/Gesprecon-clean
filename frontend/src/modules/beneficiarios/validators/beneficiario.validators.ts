/**
 * Validadores Zod para el módulo de Beneficiarios
 * Sistema GESPRECON - Clean Architecture
 *
 * Validaciones type-safe para formularios de beneficiarios
 * Incluye validaciones cruzadas entre Persona Natural y Jurídica
 *
 * Cumple reglas del proyecto:
 * - Dirección OBLIGATORIA (mínimo 10 caracteres)
 * - Validación condicional según tipo_persona
 * - Mensajes de error descriptivos en español
 */

import { z } from 'zod'
import {
  TipoBeneficiario,
  TipoPersona,
  TipoIdentificacion,
  EstadoBeneficiario,
  ClaseEmpleado
} from '../types/beneficiarios.types'

// ============================================================================
// VALIDADORES BASE - Reglas reutilizables
// ============================================================================

/**
 * Validador para Cédula de Ciudadanía (CC) colombiana
 * Formato: 6-10 dígitos
 */
const cedulaValidator = z
  .string()
  .min(6, 'Cédula debe tener mínimo 6 dígitos')
  .max(10, 'Cédula debe tener máximo 10 dígitos')
  .regex(/^[0-9]+$/, 'Cédula solo puede contener números')

/**
 * Validador para NIT colombiano
 * Formato: 9-15 caracteres, opcionalmente con guión y dígito de verificación
 * Ejemplos: 900123456-1, 900123456
 */
const nitValidator = z
  .string()
  .min(9, 'NIT debe tener mínimo 9 caracteres')
  .max(15, 'NIT debe tener máximo 15 caracteres')
  .regex(
    /^[0-9]{9,14}(-[0-9])?$/,
    'NIT debe tener formato válido (ej: 900123456-1)'
  )

/**
 * Validador genérico para número de identificación
 */
const numeroIdentificacionValidator = z
  .string()
  .min(5, 'Número de identificación debe tener mínimo 5 caracteres')
  .max(50, 'Número de identificación debe tener máximo 50 caracteres')
  .trim()

/**
 * Validador para nombres (primer/segundo nombre)
 */
const nombreValidator = z
  .string()
  .min(2, 'Nombre debe tener mínimo 2 caracteres')
  .max(50, 'Nombre debe tener máximo 50 caracteres')
  .regex(/^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$/, 'Nombre solo puede contener letras')
  .trim()

/**
 * Validador para apellidos (primer/segundo apellido)
 */
const apellidoValidator = z
  .string()
  .min(2, 'Apellido debe tener mínimo 2 caracteres')
  .max(50, 'Apellido debe tener máximo 50 caracteres')
  .regex(/^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$/, 'Apellido solo puede contener letras')
  .trim()

/**
 * Validador para razón social (Persona Jurídica)
 */
const razonSocialValidator = z
  .string()
  .min(3, 'Razón social debe tener mínimo 3 caracteres')
  .max(200, 'Razón social debe tener máximo 200 caracteres')
  .trim()

/**
 * ⚠️ VALIDADOR DE DIRECCIÓN - OBLIGATORIO
 * La dirección es el único campo obligatorio además de identificación
 */
const direccionValidator = z
  .string()
  .min(10, 'La dirección debe tener mínimo 10 caracteres')
  .max(200, 'La dirección debe tener máximo 200 caracteres')
  .trim()
  .refine(val => val.length >= 10, {
    message: 'La dirección debe tener mínimo 10 caracteres'
  })

/**
 * Validador para ciudad
 */
const ciudadValidator = z
  .string()
  .min(3, 'Ciudad debe tener mínimo 3 caracteres')
  .max(100, 'Ciudad debe tener máximo 100 caracteres')
  .regex(/^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$/, 'Ciudad solo puede contener letras')
  .trim()
  .optional()
  .or(z.literal(''))

/**
 * Validador para departamento
 */
const departamentoValidator = z
  .string()
  .min(3, 'Departamento debe tener mínimo 3 caracteres')
  .max(100, 'Departamento debe tener máximo 100 caracteres')
  .regex(/^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$/, 'Departamento solo puede contener letras')
  .trim()
  .optional()
  .or(z.literal(''))

/**
 * Validador para email
 */
const emailValidator = z
  .string()
  .email('Email debe tener formato válido')
  .max(100, 'Email debe tener máximo 100 caracteres')
  .toLowerCase()
  .optional()
  .or(z.literal(''))

/**
 * Validador para teléfono colombiano
 * Formatos: 3001234567, (601)1234567, 601-1234567
 */
const telefonoValidator = z
  .string()
  .min(7, 'Teléfono debe tener mínimo 7 dígitos')
  .max(20, 'Teléfono debe tener máximo 20 caracteres')
  .regex(
    /^[\d\s\-()]+$/,
    'Teléfono solo puede contener números, espacios, guiones y paréntesis'
  )
  .optional()
  .or(z.literal(''))

/**
 * Validador para cargo
 */
const cargoValidator = z
  .string()
  .min(3, 'Cargo debe tener mínimo 3 caracteres')
  .max(100, 'Cargo debe tener máximo 100 caracteres')
  .trim()
  .optional()
  .or(z.literal(''))

// ============================================================================
// SCHEMA PRINCIPAL DE BENEFICIARIO
// ============================================================================

/**
 * Schema base para beneficiario (sin validaciones cruzadas)
 */
const beneficiarioBaseSchema = z.object({
  // Clasificación
  tipo_beneficiario: z.nativeEnum(TipoBeneficiario).describe('Tipo de beneficiario'),

  tipo_persona: z.nativeEnum(TipoPersona).describe('Tipo de persona'),

  // Identificación
  tipo_identificacion: z.nativeEnum(TipoIdentificacion).describe('Tipo de identificación'),

  numero_identificacion: numeroIdentificacionValidator,

  // Persona Natural (opcionales, se validan después)
  primer_nombre: nombreValidator.optional().or(z.literal('')),
  segundo_nombre: nombreValidator.optional().or(z.literal('')),
  primer_apellido: apellidoValidator.optional().or(z.literal('')),
  segundo_apellido: apellidoValidator.optional().or(z.literal('')),

  // Persona Jurídica (opcional, se valida después)
  razon_social: razonSocialValidator.optional().or(z.literal('')),

  // ⚠️ DIRECCIÓN - OBLIGATORIO
  direccion: direccionValidator,

  // Ubicación (opcionales)
  ciudad: ciudadValidator,
  departamento: departamentoValidator,

  // Contacto (opcionales)
  telefono: telefonoValidator,
  email: emailValidator,

  // Información adicional
  cargo: cargoValidator,
  clase_empleado: z.nativeEnum(ClaseEmpleado).optional().nullable(),

  // Fecha de nacimiento (opcional, solo persona natural)
  fecha_nacimiento: z
    .string()
    .regex(/^\d{4}-\d{2}-\d{2}$/, 'Fecha debe tener formato YYYY-MM-DD')
    .optional()
    .or(z.literal('')),

  // Estado (por defecto ACTIVO)
  estado: z.nativeEnum(EstadoBeneficiario).optional().default(EstadoBeneficiario.ACTIVO)
})

/**
 * Schema completo con validaciones cruzadas
 *
 * Reglas:
 * - Persona Natural: requiere primer_nombre y primer_apellido
 * - Persona Jurídica: requiere razon_social
 * - NIT solo válido para Persona Jurídica
 * - Dirección siempre obligatoria (ya validada en base)
 */
export const beneficiarioSchema = beneficiarioBaseSchema
  .refine(
    data => {
      // Si es persona NATURAL, debe tener primer nombre
      if (data.tipo_persona === TipoPersona.NATURAL) {
        return !!data.primer_nombre && data.primer_nombre.trim().length > 0
      }
      return true
    },
    {
      message: 'Persona natural requiere primer nombre',
      path: ['primer_nombre']
    }
  )
  .refine(
    data => {
      // Si es persona NATURAL, debe tener primer apellido
      if (data.tipo_persona === TipoPersona.NATURAL) {
        return !!data.primer_apellido && data.primer_apellido.trim().length > 0
      }
      return true
    },
    {
      message: 'Persona natural requiere primer apellido',
      path: ['primer_apellido']
    }
  )
  .refine(
    data => {
      // Si es persona JURÍDICA, debe tener razón social
      if (data.tipo_persona === TipoPersona.JURIDICA) {
        return !!data.razon_social && data.razon_social.trim().length > 0
      }
      return true
    },
    {
      message: 'Persona jurídica requiere razón social',
      path: ['razon_social']
    }
  )
  .refine(
    data => {
      // Si el tipo de identificación es NIT, debe ser persona jurídica
      if (data.tipo_identificacion === TipoIdentificacion.NIT) {
        return data.tipo_persona === TipoPersona.JURIDICA
      }
      return true
    },
    {
      message: 'NIT solo es válido para persona jurídica',
      path: ['tipo_identificacion']
    }
  )

// ============================================================================
// TYPES DERIVADOS
// ============================================================================

/**
 * Type inferido del schema Zod
 */
export type BeneficiarioFormData = z.infer<typeof beneficiarioSchema>

/**
 * Type para actualización parcial
 */
export type BeneficiarioUpdateData = Partial<BeneficiarioFormData>

// ============================================================================
// VALIDADORES INDIVIDUALES EXPORTADOS
// ============================================================================

export const validators = {
  cedula: cedulaValidator,
  nit: nitValidator,
  numeroIdentificacion: numeroIdentificacionValidator,
  nombre: nombreValidator,
  apellido: apellidoValidator,
  razonSocial: razonSocialValidator,
  direccion: direccionValidator,
  ciudad: ciudadValidator,
  departamento: departamentoValidator,
  email: emailValidator,
  telefono: telefonoValidator,
  cargo: cargoValidator
}
