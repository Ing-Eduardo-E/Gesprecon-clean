import { z } from 'zod/v4'

export const periodoSchema = z.object({
  nombre: z.string().min(1, 'Requerido').max(200),
  tipo_periodo: z.enum(['MENSUAL', 'QUINCENAL', 'PRIMA', 'CESANTIAS', 'LIQUIDACION', 'VACACIONES']),
  fecha_inicio: z.string().min(1, 'Requerido'),
  fecha_fin: z.string().min(1, 'Requerido'),
  fecha_pago: z.string().optional().nullable(),
  vigencia_fiscal: z.coerce.number().positive('Requerido'),
})

export type PeriodoFormValues = z.infer<typeof periodoSchema>
