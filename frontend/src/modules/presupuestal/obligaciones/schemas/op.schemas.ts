import { z } from 'zod'
import { EstadoOP } from '../types/op.types'

// Enum para tipos de documento soporte (definido localmente para esquemas)
const TipoDocumentoSoporte = z.enum([
  'ACTA_RECIBO',
  'FACTURA', 
  'CUENTA_COBRO',
  'INFORME',
  'OTRO'
])

// Esquema para documento soporte
const DocumentoSoporteSchema = z.object({
  tipo_documento: TipoDocumentoSoporte,
  numero_documento: z.string()
    .min(1, 'El número de documento es requerido')
    .max(50, 'El número no puede exceder 50 caracteres'),
  fecha_documento: z.string()
    .regex(/^\d{4}-\d{2}-\d{2}$/, 'La fecha debe tener formato YYYY-MM-DD')
    .refine(
      (val) => new Date(val) <= new Date(),
      'La fecha del documento no puede ser futura'
    ),
  descripcion: z.string()
    .min(1, 'La descripción es requerida')
    .max(300, 'La descripción no puede exceder 300 caracteres'),
  valor_documento: z.number()
    .min(0.01, 'El valor debe ser mayor a cero')
    .max(999999999999.99, 'El valor excede el límite permitido')
    .multipleOf(0.01, 'El valor debe tener máximo 2 decimales')
})

// Esquema para cálculo de retenciones
const CalculoRetencionesSchema = z.object({
  base_retencion: z.number()
    .min(0, 'La base de retención no puede ser negativa')
    .max(999999999999.99, 'El valor excede el límite permitido'),
  porcentaje_retencion: z.number()
    .min(0, 'El porcentaje no puede ser negativo')
    .max(100, 'El porcentaje no puede ser mayor al 100%')
    .multipleOf(0.01, 'El porcentaje debe tener máximo 2 decimales'),
  valor_retencion: z.number()
    .min(0, 'El valor de retención no puede ser negativo')
    .max(999999999999.99, 'El valor excede el límite permitido'),
  concepto_retencion: z.string()
    .min(1, 'El concepto de retención es requerido')
    .max(200, 'El concepto no puede exceder 200 caracteres')
})

// Esquema principal para crear OP
export const FormularioOPSchema = z.object({
  // Relación obligatoria con RP
  rp_id: z.string()
    .min(1, 'El Registro Presupuestal es requerido')
    .uuid('Debe seleccionar un RP válido'),

  // Concepto de la obligación
  concepto_obligacion: z.string()
    .min(1, 'El concepto de obligación es requerido')
    .max(500, 'El concepto no puede exceder 500 caracteres')
    .refine(
      (val) => val.trim().length > 0,
      'El concepto no puede estar vacío'
    ),

  // Valor de la obligación
  valor_obligacion: z.number({
    message: 'El valor de obligación es requerido y debe ser un número válido'
  })
    .min(0.01, 'El valor debe ser mayor a cero')
    .max(999999999999.99, 'El valor excede el límite permitido')
    .multipleOf(0.01, 'El valor debe tener máximo 2 decimales'),

  // Fecha de cumplimiento
  fecha_cumplimiento: z.string()
    .regex(/^\d{4}-\d{2}-\d{2}$/, 'La fecha debe tener formato YYYY-MM-DD')
    .refine(
      (val) => new Date(val) <= new Date(),
      'La fecha de cumplimiento no puede ser futura'
    ),

  // Documentos soporte (al menos uno)
  documentos_soporte: z.array(DocumentoSoporteSchema)
    .min(1, 'Debe adjuntar al menos un documento soporte')
    .max(20, 'No puede exceder 20 documentos soporte'),

  // Cálculo de retenciones (opcional pero si existe debe ser válido)
  retenciones: z.array(CalculoRetencionesSchema)
    .max(10, 'No puede exceder 10 tipos de retenciones')
    .optional(),

  // Observaciones opcionales
  observaciones: z.string()
    .max(1000, 'Las observaciones no pueden exceder 1000 caracteres')
    .optional()
})

// Refinamiento para validaciones adicionales
export const FormularioOPConValidacionesSchema = FormularioOPSchema.refine(
  (data) => {
    // Validar que el valor total de documentos soporte coincida con valor obligación
    const totalDocumentos = data.documentos_soporte
      .reduce((sum, doc) => sum + doc.valor_documento, 0)
    
    return Math.abs(totalDocumentos - data.valor_obligacion) < 0.01 // Tolerancia centavos
  },
  {
    message: 'El valor total de documentos soporte debe coincidir con el valor de obligación',
    path: ['valor_obligacion']
  }
).refine(
  (data) => {
    // Si hay retenciones, validar que sean coherentes
    if (data.retenciones && data.retenciones.length > 0) {
      const totalRetenciones = data.retenciones
        .reduce((sum, ret) => sum + ret.valor_retencion, 0)
      
      return totalRetenciones <= data.valor_obligacion
    }
    return true
  },
  {
    message: 'El total de retenciones no puede exceder el valor de la obligación',
    path: ['retenciones']
  }
).refine(
  (data) => {
    // Validar que las fechas de documentos soporte sean coherentes con fecha cumplimiento
    const fechaCumplimiento = new Date(data.fecha_cumplimiento)
    
    const fechasIncoherentes = data.documentos_soporte.some(doc => {
      const fechaDoc = new Date(doc.fecha_documento)
      return fechaDoc > fechaCumplimiento
    })
    
    return !fechasIncoherentes
  },
  {
    message: 'Las fechas de documentos soporte no pueden ser posteriores a la fecha de cumplimiento',
    path: ['documentos_soporte']
  }
)

// Tipo inferido del esquema
export type FormularioOPType = z.infer<typeof FormularioOPConValidacionesSchema>

// Esquema para búsqueda/filtros de OP
export const BusquedaOPSchema = z.object({
  numero_op: z.string().optional(),
  beneficiario_nombre: z.string().optional(),
  estado: z.nativeEnum(EstadoOP).optional(),
  fecha_desde: z.string().optional(),
  fecha_hasta: z.string().optional(),
  valor_minimo: z.number().min(0).optional(),
  valor_maximo: z.number().min(0).optional(),
  rp_numero: z.string().optional(),
  tipo_documento: TipoDocumentoSoporte.optional()
})

export type BusquedaOPType = z.infer<typeof BusquedaOPSchema>
