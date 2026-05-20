import { z } from 'zod/v4'

export const configuracionNominaSchema = z.object({
  salario_minimo: z.string().min(1, 'Requerido'),
  auxilio_transporte: z.string().min(1, 'Requerido'),
  uvt: z.string().min(1, 'Requerido'),
  porcentaje_salud_empleado: z.string().min(1, 'Requerido'),
  porcentaje_salud_empresa: z.string().min(1, 'Requerido'),
  porcentaje_pension_empleado: z.string().min(1, 'Requerido'),
  porcentaje_pension_empresa: z.string().min(1, 'Requerido'),
  porcentaje_fsp_solidaridad: z.string().optional().nullable(),
  porcentaje_arl: z.string().min(1, 'Requerido'),
  porcentaje_caja: z.string().min(1, 'Requerido'),
  porcentaje_sena: z.string().min(1, 'Requerido'),
  porcentaje_icbf: z.string().min(1, 'Requerido'),
  vigencia_fiscal: z.coerce.number().positive('Requerido'),
})

export type ConfiguracionNominaFormValues = z.infer<typeof configuracionNominaSchema>
