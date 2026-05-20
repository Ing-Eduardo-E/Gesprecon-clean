import { z } from 'zod/v4'

export const novedadSchema = z.object({
  tipo_novedad: z.enum([
    'INCAPACIDAD', 'LICENCIA', 'VACACIONES', 'HORA_EXTRA',
    'RECARGO', 'DESCUENTO', 'EMBARGO', 'BONIFICACION', 'AUXILIO', 'OTRO',
  ]),
  empleado: z.coerce.number().positive('Requerido'),
  periodo: z.coerce.number().positive().optional().nullable(),
  fecha_inicio: z.string().min(1, 'Requerido'),
  fecha_fin: z.string().optional().nullable(),
  valor: z.string().optional().nullable(),
  dias: z.coerce.number().int().nonnegative().optional().nullable(),
  descripcion: z.string().min(1, 'Requerido'),
  observaciones: z.string().optional().nullable(),
})

export type NovedadFormValues = z.infer<typeof novedadSchema>
