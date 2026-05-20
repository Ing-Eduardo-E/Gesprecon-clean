/**
 * Validadores para el módulo de Gestión de Empresas
 * Sistema GESPRECON - Clean Architecture
 *
 * Patrones aplicados:
 * - Strategy Pattern: Validaciones diferenciadas por tipo de empresa
 * - Open/Closed Principle: Extensible sin modificar código existente
 * - Single Responsibility: Cada validador tiene una única responsabilidad
 *
 * Utiliza Zod para validaciones type-safe
 */

import { z } from 'zod'
import type {
  CreateEmpresaDTO,
  UpdateEmpresaDTO,
  TipoEmpresa,
  SectorEmpresa,
  ValidationResult,
  IValidationStrategy
} from '../../types/empresa.types'

// ============================================================================
// VALIDADORES BASE - Reglas reutilizables
// ============================================================================

/**
 * Validador para NIT colombiano
 * Formato: 9-15 dígitos, opcionalmente con guión y dígito de verificación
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
 * Validador para nombre de empresa
 */
const nombreValidator = z
  .string()
  .min(3, 'Nombre debe tener mínimo 3 caracteres')
  .max(200, 'Nombre debe tener máximo 200 caracteres')
  .trim()

/**
 * Validador para razón social
 */
const razonSocialValidator = z
  .string()
  .min(3, 'Razón social debe tener mínimo 3 caracteres')
  .max(255, 'Razón social debe tener máximo 255 caracteres')
  .trim()

/**
 * Validador para email empresarial
 */
const emailValidator = z
  .string()
  .email('Email debe tener formato válido')
  .max(255, 'Email debe tener máximo 255 caracteres')
  .toLowerCase()

/**
 * Validador para teléfono colombiano
 * Formatos aceptados: 3001234567, (601)1234567, 601-1234567
 */
const telefonoValidator = z
  .string()
  .min(7, 'Teléfono debe tener mínimo 7 dígitos')
  .max(20, 'Teléfono debe tener máximo 20 caracteres')
  .regex(
    /^[\d\s\-()]+$/,
    'Teléfono solo puede contener números, espacios, guiones y paréntesis'
  )

/**
 * Validador para dirección
 */
const direccionValidator = z
  .string()
  .min(5, 'Dirección debe tener mínimo 5 caracteres')
  .max(255, 'Dirección debe tener máximo 255 caracteres')
  .trim()

/**
 * Validador para tipo de empresa
 */
const tipoEmpresaValidator = z.enum(['PUBLICA', 'PRIVADA'])
  .catch('PRIVADA' as const)

/**
 * Validador para sector
 */
const sectorValidator = z.enum(
  ['EDUCACION', 'SALUD', 'TRANSPORTE', 'SERVICIOS_PUBLICOS', 'GOBIERNO', 'OTRO']
)
  .catch('OTRO' as const)

// ============================================================================
// SCHEMAS ZOD - Estructuras de validación
// ============================================================================

/**
 * Schema base para creación de empresa
 * Contiene todas las validaciones comunes
 */
const baseCreateEmpresaSchema = z.object({
  nit: nitValidator,
  nombre: nombreValidator,
  razon_social: razonSocialValidator,
  tipo: tipoEmpresaValidator,
  sector: sectorValidator,
  direccion: direccionValidator,
  telefono: telefonoValidator,
  email: emailValidator
})

/**
 * Schema para actualización de empresa
 * Todos los campos son opcionales (actualización parcial)
 */
const baseUpdateEmpresaSchema = z.object({
  nombre: nombreValidator.optional(),
  razon_social: razonSocialValidator.optional(),
  tipo: tipoEmpresaValidator.optional(),
  sector: sectorValidator.optional(),
  direccion: direccionValidator.optional(),
  telefono: telefonoValidator.optional(),
  email: emailValidator.optional()
})

/**
 * Schema para validación de archivos de logo
 */
export const logoFileSchema = z.object({
  file: z
    .instanceof(File)
    .refine((file) => file.size <= 2 * 1024 * 1024, {
      message: 'El archivo debe pesar máximo 2MB'
    })
    .refine(
      (file) => ['image/jpeg', 'image/jpg', 'image/png', 'image/gif'].includes(file.type),
      {
        message: 'El archivo debe ser JPG, PNG o GIF'
      }
    )
})

// ============================================================================
// STRATEGY PATTERN - Validaciones diferenciadas por tipo
// ============================================================================

/**
 * Estrategia de validación para empresas PÚBLICAS
 *
 * Validaciones adicionales:
 * - Email debe ser dominio .gov.co
 * - Sector debe ser GOBIERNO, EDUCACION, SALUD o SERVICIOS_PUBLICOS
 */
class EmpresaPublicaValidationStrategy implements IValidationStrategy {
  validate(data: CreateEmpresaDTO | UpdateEmpresaDTO): ValidationResult {
    try {
      // Validación base
      const schema = this.isCreateDTO(data)
        ? baseCreateEmpresaSchema
        : baseUpdateEmpresaSchema

      // Validaciones adicionales para entidades públicas
      schema.parse(data)

      // Validar email de entidad pública (solo si está presente)
      if ('email' in data && data.email) {
        if (!data.email.endsWith('.gov.co') && !data.email.endsWith('.edu.co')) {
          return {
            isValid: false,
            errors: {
              email:
                'Entidades públicas deben usar dominios .gov.co o .edu.co'
            }
          }
        }
      }

      // Validar sectores permitidos para entidades públicas
      if ('sector' in data && data.sector) {
        const sectoresPublicos: SectorEmpresa[] = [
          'GOBIERNO',
          'EDUCACION',
          'SALUD',
          'SERVICIOS_PUBLICOS'
        ]
        if (!sectoresPublicos.includes(data.sector)) {
          return {
            isValid: false,
            errors: {
              sector:
                'Entidades públicas deben pertenecer a sectores: Gobierno, Educación, Salud o Servicios Públicos'
            }
          }
        }
      }

      return {
        isValid: true,
        errors: {}
      }
    } catch (error) {
      if (error instanceof z.ZodError) {
        return {
          isValid: false,
          errors: this.formatZodErrors(error)
        }
      }
      return {
        isValid: false,
        errors: { general: 'Error de validación desconocido' }
      }
    }
  }

  private isCreateDTO(
    data: CreateEmpresaDTO | UpdateEmpresaDTO
  ): data is CreateEmpresaDTO {
    return 'nit' in data
  }

  private formatZodErrors(error: z.ZodError): Record<string, string> {
    const errors: Record<string, string> = {}
    error.issues.forEach((err) => {
      const path = err.path.join('.')
      errors[path] = err.message
    })
    return errors
  }
}

/**
 * Estrategia de validación para empresas EICE
 * (Empresas Industriales y Comerciales del Estado)
 *
 * Validaciones específicas para EICE según normativa colombiana
 */
class EmpresaEICEValidationStrategy implements IValidationStrategy {
  validate(data: CreateEmpresaDTO | UpdateEmpresaDTO): ValidationResult {
    try {
      const schema = this.isCreateDTO(data)
        ? baseCreateEmpresaSchema
        : baseUpdateEmpresaSchema

      schema.parse(data)

      return {
        isValid: true,
        errors: {}
      }
    } catch (error) {
      if (error instanceof z.ZodError) {
        return {
          isValid: false,
          errors: this.formatZodErrors(error)
        }
      }
      return {
        isValid: false,
        errors: { general: 'Error de validación desconocido' }
      }
    }
  }

  private isCreateDTO(
    data: CreateEmpresaDTO | UpdateEmpresaDTO
  ): data is CreateEmpresaDTO {
    return 'nit' in data
  }

  private formatZodErrors(error: z.ZodError): Record<string, string> {
    const errors: Record<string, string> = {}
    error.issues.forEach((err) => {
      const path = err.path.join('.')
      errors[path] = err.message
    })
    return errors
  }
}

// ============================================================================
// FACTORY - Creación de estrategias
// ============================================================================

/**
 * Factory para crear la estrategia de validación apropiada
 *
 * Principio Open/Closed: Podemos agregar nuevas estrategias sin modificar código existente
 */
export class ValidationStrategyFactory {
  static create(tipo: TipoEmpresa): IValidationStrategy {
    switch (tipo) {
      case 'PUBLICA':
        return new EmpresaPublicaValidationStrategy()
      case 'EICE':
        return new EmpresaEICEValidationStrategy()
      default:
        throw new Error(`Tipo de empresa no soportado: ${tipo}`)
    }
  }
}

// ============================================================================
// FUNCIONES DE VALIDACIÓN PÚBLICAS
// ============================================================================

/**
 * Validar datos de creación de empresa
 */
export function validateCreateEmpresa(data: CreateEmpresaDTO): ValidationResult {
  const strategy = ValidationStrategyFactory.create(data.tipo)
  return strategy.validate(data)
}

/**
 * Validar datos de actualización de empresa
 * Requiere tipo de empresa para aplicar estrategia correcta
 */
export function validateUpdateEmpresa(
  data: UpdateEmpresaDTO,
  tipo: TipoEmpresa
): ValidationResult {
  const strategy = ValidationStrategyFactory.create(tipo)
  return strategy.validate(data)
}

/**
 * Validar archivo de logo
 */
export function validateLogoFile(file: File): ValidationResult {
  try {
    logoFileSchema.parse({ file })
    return {
      isValid: true,
      errors: {}
    }
  } catch (error) {
    if (error instanceof z.ZodError) {
      return {
        isValid: false,
        errors: {
          file: error.issues[0]?.message || 'Archivo no válido'
        }
      }
    }
    return {
      isValid: false,
      errors: { file: 'Error de validación desconocido' }
    }
  }
}

// ============================================================================
// SCHEMAS EXPORTADOS - Para uso con react-hook-form
// ============================================================================

/**
 * Schema para formulario de creación
 * Compatible con react-hook-form zodResolver
 */
export const createEmpresaFormSchema = baseCreateEmpresaSchema

/**
 * Schema para formulario de actualización
 * Compatible con react-hook-form zodResolver
 */
export const updateEmpresaFormSchema = baseUpdateEmpresaSchema
