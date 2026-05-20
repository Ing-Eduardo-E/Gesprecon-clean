import { z } from 'zod'
import { 
  validarTextoRequerido,
  validarTextoOpcional, 
  validarValorMonetario,
  validarVigenciaFiscal,
  validarDiasVigencia,
  validarPlazoEstimado,
  validarFechaVencimiento,
  VigenciasFuturasSchema,
  DistribucionCentrosCostosSchema
} from './cdp.base.schemas'
import { EstadoCDP, TipoOperacionCDP, FuenteFinanciacionCDP } from '../types/cdp.types'

/**
 * Esquemas principales para formularios CDP
 */

// Esquema completo para creación de CDP
export const CDPCreateSchema = z.object({
  // Campos base
  id: z.number().optional(),
  numero_cdp: z.string().optional(),
  vigencia_fiscal: validarVigenciaFiscal(),
  fecha_expedicion: z.string().optional(),
  
  // Información básica
  concepto: validarTextoRequerido('Concepto', 5),
  objeto_gasto: validarTextoRequerido('Objeto del gasto', 10),
  justificacion: validarTextoRequerido('Justificación', 20),
  
  // Valores y configuración
  valor_total: validarValorMonetario('Valor total'),
  fuente_financiacion: z.nativeEnum(FuenteFinanciacionCDP, {
    message: 'Debe seleccionar una fuente de financiación válida'
  }),
  
  // Tipo de operación
  tipo_operacion: z.nativeEnum(TipoOperacionCDP, {
    message: 'Debe seleccionar un tipo de operación válido'
  }),
  
  // Vigencias
  dias_vigencia_cdp: validarDiasVigencia(),
  fecha_vencimiento: validarFechaVencimiento(),
  plazo_estimado_contrato: validarPlazoEstimado(),
  
  // Estado y metadatos  
  estado: z.nativeEnum(EstadoCDP).default(EstadoCDP.ELABORADO),
  observaciones: validarTextoOpcional(1000),
  
  // Campos opcionales para el formulario
  requiere_disponibilidad_vigencias_futuras: z.boolean().default(false),
  requiere_distribucion_eice: z.boolean().default(false),
  
  // Timestamps
  created_at: z.string().optional(),
  updated_at: z.string().optional(),
  
  // Responsable
  responsable_id: z
    .number({ message: 'Debe seleccionar un responsable' })
    .min(1, 'Debe seleccionar un responsable válido'),
  responsable_nombre: z.string().optional(),
  responsable_identificacion: z.string().optional(),
  
  // Beneficiario
  beneficiario_tipo_identificacion: z
    .string({ message: 'Debe indicar el tipo de identificación' })
    .min(1, 'Tipo de identificación requerido'),
  
  beneficiario_numero_identificacion: z
    .string({ message: 'Debe indicar el número de identificación' })
    .min(3, 'Número de identificación muy corto'),
  
  beneficiario_nombre_razon_social: validarTextoRequerido('Nombre/Razón social', 3),
  beneficiario_direccion: validarTextoOpcional(200),
  beneficiario_telefono: validarTextoOpcional(50),
  beneficiario_email: z.string()
    .email('Email inválido')
    .optional()
    .or(z.literal('')),
  
  // Arreglos opcionales
  vigencias_futuras: z.array(VigenciasFuturasSchema).optional(),
  distribuciones_centros_costos: z.array(DistribucionCentrosCostosSchema).optional()
})

// Tipo inferido para el formulario principal
export type CDPFormData = z.infer<typeof CDPCreateSchema>
