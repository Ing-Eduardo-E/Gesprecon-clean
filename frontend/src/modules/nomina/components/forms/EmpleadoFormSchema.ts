import { z } from 'zod'

export const empleadoSchema = z.object({
  // Información Personal
  tipo_documento: z.enum(['CC', 'CE', 'PA', 'TI'] as const),
  numero_documento: z.string()
    .min(5, 'Documento debe tener al menos 5 caracteres')
    .max(20, 'Documento no puede exceder 20 caracteres'),
  primer_nombre: z.string().min(2, 'Primer nombre requerido'),
  segundo_nombre: z.string().optional(),
  primer_apellido: z.string().min(2, 'Primer apellido requerido'),
  segundo_apellido: z.string().optional(),
  fecha_nacimiento: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'Fecha inválida'),
  genero: z.enum(['M', 'F', 'O'] as const),
  estado_civil: z.enum(['S', 'C', 'U', 'V', 'D'] as const),

  // Contacto
  email: z.string().email('Email inválido').optional().or(z.literal('')),
  telefono: z.string().optional(),
  direccion: z.string().optional(),
  ciudad: z.string().optional(),

  // Información Laboral
  codigo: z.string().min(1, 'Código requerido'),
  fecha_ingreso: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'Fecha inválida'),
  cargo: z.string().min(3, 'Cargo requerido'),
  area: z.string().min(2, 'Área requerida'),
  salario_basico: z.number()
    .min(1750900, 'Salario debe ser mayor o igual al SMLMV 2026 ($1,750,900)')
    .or(z.string().transform(val => parseFloat(val.replace(/,/g, ''))).pipe(
      z.number().min(1750900, 'Salario debe ser mayor o igual al SMLMV 2026')
    )),
  tipo_salario: z.enum(['ORDINARIO', 'INTEGRAL'] as const),
  tipo_contrato: z.enum(['INDEFINIDO', 'FIJO', 'OBRA_LABOR', 'PRESTACION_SERVICIOS', 'PASANTE'] as const),

  // Centro de costos
  centro_costo: z.string().optional().nullable(),
  tipo_asignacion_cc: z.enum(['DIRECTA', 'PRORRATEADA']).optional().nullable(),

  // Beneficios laborales
  subsidio_transporte: z.boolean().default(false),
  subsidio_alimentacion: z.boolean().default(false),
  auxilio_conectividad: z.boolean().default(false),

  // Información Bancaria
  banco: z.preprocess((v) => (v === '' || v == null ? undefined : Number(v)), z.number().optional()),
  tipo_cuenta: z.enum(['AHORROS', 'CORRIENTE'] as const).optional(),
  numero_cuenta: z.string().optional(),

  // Seguridad Social
  eps: z.preprocess((v) => (v === '' || v == null ? undefined : Number(v)), z.number().optional()),
  fondo_pension: z.preprocess((v) => (v === '' || v == null ? undefined : Number(v)), z.number().optional()),
  fondo_cesantias: z.preprocess((v) => (v === '' || v == null ? undefined : Number(v)), z.number().optional()),
  caja_compensacion: z.preprocess((v) => (v === '' || v == null ? undefined : Number(v)), z.number().optional()),
  arl: z.preprocess((v) => (v === '' || v == null ? undefined : Number(v)), z.number().optional()),
  clase_riesgo: z.enum(['I', 'II', 'III', 'IV', 'V'] as const, {
    message: 'Clase de riesgo requerida',
  }),
})

export type FormData = z.infer<typeof empleadoSchema>

export const TIPO_CONTRATO_MAP: Record<string, string> = {
  INDEFINIDO: 'termino_indefinido',
  FIJO: 'termino_fijo',
  OBRA_LABOR: 'obra_labor',
  PRESTACION_SERVICIOS: 'prestacion_servicios',
  PASANTE: 'pasante',
}

type TipoContratoFront = 'INDEFINIDO' | 'FIJO' | 'OBRA_LABOR' | 'PRESTACION_SERVICIOS' | 'PASANTE'
export const TIPO_CONTRATO_FRONT: Record<string, TipoContratoFront> = {
  termino_indefinido: 'INDEFINIDO',
  termino_fijo: 'FIJO',
  obra_labor: 'OBRA_LABOR',
  prestacion_servicios: 'PRESTACION_SERVICIOS',
  pasante: 'PASANTE',
  INDEFINIDO: 'INDEFINIDO',
  FIJO: 'FIJO',
  OBRA_LABOR: 'OBRA_LABOR',
  PRESTACION_SERVICIOS: 'PRESTACION_SERVICIOS',
  PASANTE: 'PASANTE',
}

export const EMPLEADO_FORM_DEFAULTS = {
  tipo_documento: 'CC' as const,
  genero: 'M' as const,
  estado_civil: 'S' as const,
  tipo_salario: 'ORDINARIO' as const,
  tipo_contrato: 'INDEFINIDO' as const,
  subsidio_transporte: false,
  subsidio_alimentacion: false,
  auxilio_conectividad: false,
  clase_riesgo: 'I' as const,
}