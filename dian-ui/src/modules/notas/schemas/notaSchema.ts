import { z } from 'zod'

export const notaSchema = z.object({
  tipo: z.enum(['CREDITO', 'DEBITO'], {
    error: 'Selecciona un tipo de nota válido',
  }),
  documento_origen_id: z
    .string()
    .min(1, 'El documento origen es obligatorio')
    .uuid('Debe ser un UUID válido'),
  valor: z
    .string()
    .min(1, 'El valor es obligatorio')
    .regex(/^\d+(\.\d{1,2})?$/, 'Debe ser un número con máximo 2 decimales')
    .refine((v) => Number(v) > 0, { message: 'El valor debe ser mayor a 0' }),
  motivo: z
    .string()
    .min(10, 'El motivo debe tener al menos 10 caracteres')
    .max(500, 'El motivo no puede superar 500 caracteres'),
})

export type NotaFormValues = z.infer<typeof notaSchema>
