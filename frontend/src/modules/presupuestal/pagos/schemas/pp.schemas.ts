import { z } from 'zod'
import { EstadoPP, MedioPago } from '../types/pp.types'

// Esquema para información bancaria
const InformacionBancariaSchema = z.object({
  banco: z.string()
    .min(1, 'El banco es requerido')
    .max(100, 'El nombre del banco no puede exceder 100 caracteres'),
  tipo_cuenta: z.enum(['AHORROS', 'CORRIENTE'], {
    message: 'Debe seleccionar un tipo de cuenta válido'
  }),
  numero_cuenta: z.string()
    .min(1, 'El número de cuenta es requerido')
    .max(50, 'El número de cuenta no puede exceder 50 caracteres')
    .regex(/^\d+$/, 'El número de cuenta debe contener solo números'),
  titular_cuenta: z.string()
    .min(1, 'El titular de la cuenta es requerido')
    .max(200, 'El nombre del titular no puede exceder 200 caracteres'),
  identificacion_titular: z.string()
    .min(1, 'La identificación del titular es requerida')
    .max(20, 'La identificación no puede exceder 20 caracteres')
    .regex(/^\d+$/, 'La identificación debe contener solo números')
})

// Esquema para verificación PAC
const VerificacionPACSchema = z.object({
  tiene_disponibilidad: z.boolean({
    message: 'La verificación de disponibilidad es requerida'
  }),
  valor_disponible: z.number()
    .min(0, 'El valor disponible no puede ser negativo'),
  periodo: z.string()
    .min(1, 'El período es requerido')
    .regex(/^\d{4}$/, 'El período debe ser un año válido (YYYY)'),
  observaciones: z.string()
    .max(500, 'Las observaciones no pueden exceder 500 caracteres')
    .optional()
})

// Esquema principal para crear PP
export const FormularioPPSchema = z.object({
  // Relación obligatoria con OP
  op_id: z.string()
    .min(1, 'La Obligación Presupuestal es requerida')
    .uuid('Debe seleccionar una OP válida'),

  // Concepto del pago
  concepto_pago: z.string()
    .min(1, 'El concepto de pago es requerido')
    .max(500, 'El concepto no puede exceder 500 caracteres')
    .refine(
      (val) => val.trim().length > 0, 
      'El concepto no puede estar vacío'
    ),

  // Valor autorizado - debe ser positivo
  valor_autorizado: z.number({
    message: 'El valor autorizado debe ser un número válido'
  })
    .min(0.01, 'El valor autorizado debe ser mayor a cero')
    .max(999999999999.99, 'El valor autorizado excede el límite permitido')
    .multipleOf(0.01, 'El valor debe tener máximo 2 decimales'),

  // Fecha programada de pago (opcional)
  fecha_programada_pago: z.string()
    .optional()
    .refine(
      (val) => !val || /^\d{4}-\d{2}-\d{2}$/.test(val),
      'La fecha debe tener formato YYYY-MM-DD'
    )
    .refine(
      (val) => !val || new Date(val) >= new Date(),
      'La fecha programada no puede ser anterior a hoy'
    ),

  // Información bancaria validada
  informacion_bancaria: InformacionBancariaSchema,

  // Medio de pago
  medio_pago: z.nativeEnum(MedioPago, {
    message: 'Debe seleccionar un medio de pago válido'
  }),

  // Verificación PAC
  verificacion_pac: VerificacionPACSchema,

  // Observaciones opcionales
  observaciones: z.string()
    .max(1000, 'Las observaciones no pueden exceder 1000 caracteres')
    .optional()
})

// Refinamiento personalizado para validar disponibilidad PAC
export const FormularioPPConValidacionesSchema = FormularioPPSchema.refine(
  (data) => {
    if (!data.verificacion_pac.tiene_disponibilidad) {
      return data.verificacion_pac.observaciones && 
             data.verificacion_pac.observaciones.trim().length > 0
    }
    return true
  },
  {
    message: 'Debe justificar por qué no hay disponibilidad PAC',
    path: ['verificacion_pac', 'observaciones']
  }
).refine(
  (data) => {
    if (data.verificacion_pac.tiene_disponibilidad) {
      return data.valor_autorizado <= data.verificacion_pac.valor_disponible
    }
    return true
  },
  {
    message: 'El valor autorizado excede la disponibilidad PAC',
    path: ['valor_autorizado']
  }
)

// Tipo inferido del esquema
export type FormularioPPType = z.infer<typeof FormularioPPConValidacionesSchema>

// Esquema para búsqueda/filtros de PP
export const BusquedaPPSchema = z.object({
  numero_pp: z.string().optional(),
  beneficiario_nombre: z.string().optional(),
  estado: z.nativeEnum(EstadoPP).optional(),
  fecha_desde: z.string().optional(),
  fecha_hasta: z.string().optional(),
  valor_minimo: z.number().min(0).optional(),
  valor_maximo: z.number().min(0).optional(),
  op_numero: z.string().optional()
})

export type BusquedaPPType = z.infer<typeof BusquedaPPSchema>
