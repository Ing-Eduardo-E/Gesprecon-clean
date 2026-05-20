import { z } from 'zod'
import { FuenteFinanciacionCDP } from '../types/cdp.types'

/**
 * Esquemas base para validaciones CDP
 */

// Esquema para vigencias futuras
export const VigenciasFuturasSchema = z.object({
  vigencia: z.number()
    .int('La vigencia debe ser un número entero')
    .min(new Date().getFullYear(), 'La vigencia no puede ser menor al año actual')
    .max(new Date().getFullYear() + 10, 'La vigencia no puede exceder 10 años'),
  valor: z.number()
    .min(0.01, 'El valor debe ser mayor a cero')
    .max(999999999999.99, 'El valor excede el límite permitido'),
  descripcion: z.string()
    .max(200, 'La descripción no puede exceder 200 caracteres')
    .optional()
})

// Esquema para detalles multirrubro
export const DetalleMultirrubroSchema = z.object({
  rubro_id: z.number()
    .min(1, 'Debe seleccionar un rubro o el rubro es inválido'),
  valor: z.number()
    .min(0.01, 'El valor debe ser mayor a cero')
    .max(999999999999.99, 'El valor excede el límite permitido')
    .multipleOf(0.01, 'El valor debe tener máximo 2 decimales'),
  fuente_financiacion: z.nativeEnum(FuenteFinanciacionCDP).optional(),
  centro_costos: z.string().max(100).optional()
})

// Esquema para distribución de centros de costos (EICE)
export const DistribucionCentrosCostosSchema = z.object({
  centro: z.string().min(2, 'Centro inválido'),
  porcentaje: z.number()
    .min(0, 'Porcentaje >= 0')
    .max(100, 'Porcentaje <= 100')
})

// Validaciones comunes para textos
export const validarTextoRequerido = (campo: string, minLength: number = 3) => 
  z.string()
    .min(minLength, `${campo} es requerido y debe tener al menos ${minLength} caracteres`)
    .refine(
      (val) => val.trim().length >= minLength,
      `${campo} debe tener al menos ${minLength} caracteres válidos`
    )

// Validaciones para textos opcionales
export const validarTextoOpcional = (maxLength: number = 200) =>
  z.string()
    .max(maxLength, `No puede exceder ${maxLength} caracteres`)
    .optional()
    .or(z.literal(''))

// Validación para valores monetarios
export const validarValorMonetario = (campo: string) =>
  z.number()
    .min(0.01, `${campo} es requerido y debe ser mayor a cero`)
    .max(999999999999.99, `${campo} excede el límite permitido`)
    .multipleOf(0.01, `${campo} debe tener máximo 2 decimales`)

// Validación para vigencia fiscal
export const validarVigenciaFiscal = () =>
  z.coerce.number()
    .int('La vigencia debe ser un número entero')
    .min(2020, 'La vigencia fiscal es requerida y no puede ser anterior a 2020')
    .max(2035, 'La vigencia no puede exceder el año 2035')
    .catch(() => new Date().getFullYear())

// Validación para días de vigencia
export const validarDiasVigencia = () =>
  z.coerce.number()
    .int('Los días deben ser un número entero')
    .min(1, 'Debe especificar los días de vigencia del CDP (mínimo 1 día)')
    .max(365, 'La vigencia máxima es 365 días')
    .catch(() => 1)

// Validación para plazo estimado
export const validarPlazoEstimado = () =>
  z.number()
    .int('El plazo debe ser un número entero')
    .min(1, 'El plazo mínimo es 1 día')
    .max(3650, 'El plazo máximo es 10 años (3650 días)')
    .optional()

// Validación para fecha de vencimiento
export const validarFechaVencimiento = () =>
  z.string()
    .optional()
    .refine(
      (val) => {
        if (!val) return true // Opcional
        const fecha = new Date(val)
        const hoy = new Date()
        hoy.setHours(0, 0, 0, 0) // Solo comparar fechas, no horas
        return fecha >= hoy
      },
      'La fecha de vencimiento no puede ser anterior a hoy'
    )