import { z } from 'zod'
import type { TipoIdentificacion } from '../types'

const TIPOS_ID: [TipoIdentificacion, ...TipoIdentificacion[]] = [
  'CC', 'TI', 'PAS', 'CE', 'DNI', 'RUT', 'NIT', 'OTRO',
]

export const clienteSchema = z.object({
  tipo_identificacion: z.enum(TIPOS_ID, {
    error: 'Seleccione un tipo de identificación válido',
  }),
  numero_identificacion: z
    .string({ error: 'El número de identificación es obligatorio' })
    .min(4, 'Mínimo 4 caracteres')
    .max(20, 'Máximo 20 caracteres'),
  nombre: z
    .string({ error: 'El nombre es obligatorio' })
    .min(2, 'Mínimo 2 caracteres')
    .max(100, 'Máximo 100 caracteres'),
  apellido: z.string().max(100, 'Máximo 100 caracteres').optional(),
  email: z
    .string()
    .email('Ingrese un correo electrónico válido')
    .optional()
    .or(z.literal('')),
  telefono: z
    .string()
    .regex(/^[0-9+\-\s()]{7,20}$/, 'Ingrese un número de teléfono válido')
    .optional()
    .or(z.literal('')),
  direccion: z.string().max(200, 'Máximo 200 caracteres').optional(),
  municipio_codigo: z.string().length(5, 'El código DANE tiene 5 dígitos').optional().or(z.literal('')),
})

export type ClienteFormValues = z.infer<typeof clienteSchema>
