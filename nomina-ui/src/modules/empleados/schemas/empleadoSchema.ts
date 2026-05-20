import { z } from 'zod/v4'

export const empleadoSchema = z.object({
  primer_nombre: z.string().min(1, 'Requerido').max(100),
  segundo_nombre: z.string().max(100).optional().nullable(),
  primer_apellido: z.string().min(1, 'Requerido').max(100),
  segundo_apellido: z.string().max(100).optional().nullable(),
  tipo_identificacion: z.string().min(1, 'Requerido'),
  numero_identificacion: z.string().min(5, 'Mínimo 5 caracteres').max(20),
  fecha_nacimiento: z.string().min(1, 'Requerido'),
  fecha_ingreso: z.string().min(1, 'Requerido'),
  estado: z.enum(['ACTIVO', 'INACTIVO']),
  tipo_contrato: z.enum(['PLANTA', 'CONTRATISTA', 'PROVISIONAL', 'LIBRE_NOMBRAMIENTO', 'SUPERNUMERARIO']),
  cargo: z.coerce.number().nullable().optional(),
  centro_costos: z.coerce.number().nullable().optional(),
  salario_basico: z.string().min(1, 'Requerido'),
  correo: z.email('Email inválido').optional().nullable(),
  celular: z.string().max(15).optional().nullable(),
})

export type EmpleadoFormValues = z.infer<typeof empleadoSchema>
