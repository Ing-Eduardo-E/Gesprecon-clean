import { z } from 'zod'
import { 
  VigenciasFuturasSchema,
  DistribucionCentrosCostosSchema,
  validarTextoRequerido,
  validarTextoOpcional,
  validarValorMonetario
} from './cdp.base.schemas'

// Objeto constante para motivos de modificación
export const MotivoModificacionCDP = {
  ADICION_PRESUPUESTAL: 'ADICION_PRESUPUESTAL',
  REDUCCION_PRESUPUESTAL: 'REDUCCION_PRESUPUESTAL', 
  TRASLADO_PRESUPUESTAL: 'TRASLADO_PRESUPUESTAL',
  CORRECCION_DATOS: 'CORRECCION_DATOS',
  CAMBIO_BENEFICIARIO: 'CAMBIO_BENEFICIARIO',
  AMPLIACION_VIGENCIA: 'AMPLIACION_VIGENCIA',
  OTROS: 'OTROS'
} as const

export type MotivoModificacionCDP = typeof MotivoModificacionCDP[keyof typeof MotivoModificacionCDP]

/**
 * Esquemas de validación para formularios CDP
 */

// Validación para distribución de centros de costos (100%)
export const validarDistribucionCentrosCostos = (distribuciones: Array<{ porcentaje?: number }>) => {
  const totalPorcentaje = distribuciones.reduce((sum, dist) => sum + (dist.porcentaje || 0), 0)
  
  return Math.abs(totalPorcentaje - 100) < 0.01 // Tolerancia para decimales
}

// Esquema para validación de vigencias futuras
export const ValidacionVigenciasFuturasSchema = z.object({
  vigencias_futuras: z.array(VigenciasFuturasSchema).optional(),
  tiene_vigencias_futuras: z.boolean().optional()
}).superRefine((data, ctx) => {
  if (data.tiene_vigencias_futuras && (!data.vigencias_futuras || data.vigencias_futuras.length === 0)) {
    ctx.addIssue({
      code: z.ZodIssueCode.custom,
      message: 'Debe agregar al menos una vigencia futura',
      path: ['vigencias_futuras']
    })
  }
})

// Esquema para validación de distribución EICE
export const ValidacionDistribucionEICESchema = z.object({
  distribuciones_centros_costos: z.array(DistribucionCentrosCostosSchema).min(1, 'Debe definir al menos una distribución'),
  requiere_distribucion_eice: z.boolean()
}).superRefine((data, ctx) => {
  if (data.requiere_distribucion_eice) {
    if (!validarDistribucionCentrosCostos(data.distribuciones_centros_costos)) {
      const totalPorcentaje = data.distribuciones_centros_costos.reduce(
        (sum, dist) => sum + (dist.porcentaje || 0), 0
      )
      
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: `La distribución debe sumar 100%. Actual: ${totalPorcentaje.toFixed(2)}%`,
        path: ['distribuciones_centros_costos']
      })
    }
  }
})

// Esquema para validación de responsable
export const ValidacionResponsableSchema = z.object({
  responsable_id: z.number()
    .min(1, 'Debe seleccionar un responsable válido'),
  responsable_nombre: z.string().optional(),
  responsable_identificacion: z.string().optional()
}).superRefine((data, ctx) => {
  // Validación adicional si se requiere información específica del responsable
  if (data.responsable_id && !data.responsable_nombre) {
    ctx.addIssue({
      code: z.ZodIssueCode.custom,
      message: 'Información del responsable incompleta',
      path: ['responsable_id']
    })
  }
})

// Esquema para validación de beneficiario
export const ValidacionBeneficiarioSchema = z.object({
  beneficiario_tipo_identificacion: z.string()
    .min(1, 'Tipo de identificación requerido'),
  
  beneficiario_numero_identificacion: z.string()
    .min(3, 'Número de identificación muy corto'),
  
  beneficiario_nombre_razon_social: validarTextoRequerido('Nombre/Razón social', 3),
  beneficiario_direccion: validarTextoOpcional(200),
  beneficiario_telefono: validarTextoOpcional(50),
  beneficiario_email: z.string()
    .email('Email inválido')
    .optional()
    .or(z.literal(''))
}).superRefine((data, ctx) => {
  // Validación específica para tipo CC
  if (data.beneficiario_tipo_identificacion === 'CC') {
    const numero = data.beneficiario_numero_identificacion
    if (!/^\d{7,10}$/.test(numero)) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: 'Cédula debe tener entre 7 y 10 dígitos',
        path: ['beneficiario_numero_identificacion']
      })
    }
  }
  
  // Validación específica para tipo NIT
  if (data.beneficiario_tipo_identificacion === 'NIT') {
    const numero = data.beneficiario_numero_identificacion
    if (!/^\d{9,10}$/.test(numero.replace(/-/g, ''))) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: 'NIT debe tener 9 o 10 dígitos',
        path: ['beneficiario_numero_identificacion']
      })
    }
  }
})

// Esquema para modificaciones
export const ValidacionModificacionSchema = z.object({
  motivo_modificacion: z.enum([
    MotivoModificacionCDP.ADICION_PRESUPUESTAL,
    MotivoModificacionCDP.REDUCCION_PRESUPUESTAL,
    MotivoModificacionCDP.TRASLADO_PRESUPUESTAL,
    MotivoModificacionCDP.CORRECCION_DATOS,
    MotivoModificacionCDP.CAMBIO_BENEFICIARIO,
    MotivoModificacionCDP.AMPLIACION_VIGENCIA,
    MotivoModificacionCDP.OTROS
  ], {
    message: 'Debe seleccionar un motivo de modificación válido'
  }),
  
  observaciones_modificacion: z.string()
    .min(10, 'Las observaciones deben tener al menos 10 caracteres')
    .max(500, 'Las observaciones no pueden exceder 500 caracteres'),
    
  valor_anterior: validarValorMonetario('Valor anterior'),
  valor_nuevo: validarValorMonetario('Valor nuevo'),
  
  requiere_aprobacion_adicional: z.boolean().optional()
}).superRefine((data, ctx) => {
  // Validación de diferencia significativa
  const valorAnterior = Number(data.valor_anterior)
  const valorNuevo = Number(data.valor_nuevo)
  const diferencia = Math.abs(valorNuevo - valorAnterior)
  const porcentajeCambio = (diferencia / valorAnterior) * 100
  
  if (porcentajeCambio > 50) {
    ctx.addIssue({
      code: z.ZodIssueCode.custom,
      message: `Cambio superior al 50% (${porcentajeCambio.toFixed(1)}%) requiere justificación adicional`,
      path: ['observaciones_modificacion']
    })
  }
})