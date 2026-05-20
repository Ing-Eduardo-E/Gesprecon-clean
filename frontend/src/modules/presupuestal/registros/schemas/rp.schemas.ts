import { z } from 'zod'
import { EstadoRP, TipoContrato } from '../types/rp.types'

// Esquema para cronograma de pagos
const CronogramaPagoSchema = z.object({
  numero_pago: z.number()
    .int('El número de pago debe ser un entero')
    .min(1, 'El número de pago debe ser mayor a cero'),
  fecha_programada: z.string()
    .regex(/^\d{4}-\d{2}-\d{2}$/, 'La fecha debe tener formato YYYY-MM-DD')
    .refine(
      (val) => new Date(val) > new Date(),
      'La fecha programada debe ser futura'
    ),
  valor_pago: z.number()
    .min(0.01, 'El valor debe ser mayor a cero')
    .max(999999999999.99, 'El valor excede el límite permitido')
    .multipleOf(0.01, 'El valor debe tener máximo 2 decimales'),
  concepto: z.string()
    .min(1, 'El concepto es requerido')
    .max(300, 'El concepto no puede exceder 300 caracteres')
})

// Esquema principal para crear RP
export const FormularioRPSchema = z.object({
  // Relación obligatoria con CDP
  cdp_id: z.string()
    .min(1, 'El Certificado de Disponibilidad Presupuestal es requerido')
    .uuid('Debe seleccionar un CDP válido'),

  // Beneficiario del registro
  beneficiario_id: z.string()
    .min(1, 'El beneficiario es requerido')
    .uuid('Debe seleccionar un beneficiario válido'),

  // Objeto del contrato/compromiso
  objeto_compromiso: z.string()
    .min(1, 'El objeto del compromiso es requerido')
    .max(1000, 'El objeto no puede exceder 1000 caracteres')
    .refine(
      (val) => val.trim().length > 0,
      'El objeto no puede estar vacío'
    ),

  // Valor del registro presupuestal
  valor_registro: z.number({
    message: 'El valor del registro es requerido'
  })
    .min(0.01, 'El valor debe ser mayor a cero')
    .max(999999999999.99, 'El valor excede el límite permitido')
    .multipleOf(0.01, 'El valor debe tener máximo 2 decimales'),

  // Tipo de contrato/operación (opcional para TP1-TP5, requerido para C1-C12)
  tipo_contrato: z.nativeEnum(TipoContrato, {
    message: 'Debe seleccionar un tipo de contrato válido'
  }).optional(),
  
  // Modalidad de selección (opcional para TP1-TP5, requerida para C1-C12)
  modalidad_seleccion: z.string().optional(),
  
  // Tipo de pago Contraloría (para determinar si es contractual)
  tipo_pago_contraloria: z.string().optional(),

  // Fechas del compromiso
  fecha_inicio_vigencia: z.string()
    .regex(/^\d{4}-\d{2}-\d{2}$/, 'La fecha debe tener formato YYYY-MM-DD'),
  
  fecha_fin_vigencia: z.string()
    .regex(/^\d{4}-\d{2}-\d{2}$/, 'La fecha debe tener formato YYYY-MM-DD'),

  // Cronograma de pagos (opcional para algunos tipos)
  cronograma_pagos: z.array(CronogramaPagoSchema)
    .max(24, 'No puede exceder 24 pagos programados')
    .optional(),

  // Información adicional
  numero_contrato: z.string()
    .max(50, 'El número de contrato no puede exceder 50 caracteres')
    .optional(),
    
  observaciones: z.string()
    .max(1000, 'Las observaciones no pueden exceder 1000 caracteres')
    .optional()
})

// Refinamiento para validaciones adicionales
export const FormularioRPConValidacionesSchema = FormularioRPSchema
  // Validar campos contractuales solo para C1-C12
  .refine(
    (data) => {
      // Si es proceso contractual (C1-C12), tipo_contrato es requerido
      const tipoPago = data.tipo_pago_contraloria
      const esContractual = tipoPago && tipoPago.startsWith('C')
      
      if (esContractual && !data.tipo_contrato) {
        return false
      }
      return true
    },
    {
      message: 'El tipo de contrato es requerido para procesos contractuales (C1-C12)',
      path: ['tipo_contrato']
    }
  )
  .refine(
    (data) => {
      // Si es proceso contractual (C1-C12), modalidad_seleccion es requerida
      const tipoPago = data.tipo_pago_contraloria
      const esContractual = tipoPago && tipoPago.startsWith('C')
      
      if (esContractual && !data.modalidad_seleccion) {
        return false
      }
      return true
    },
    {
      message: 'La modalidad de selección es requerida para procesos contractuales (C1-C12)',
      path: ['modalidad_seleccion']
    }
  )
  .refine(
    (data) => {
      // Validar que fecha_fin >= fecha_inicio
      const fechaInicio = new Date(data.fecha_inicio_vigencia)
      const fechaFin = new Date(data.fecha_fin_vigencia)
      return fechaFin >= fechaInicio
    },
    {
      message: 'La fecha de fin debe ser igual o posterior a la fecha de inicio',
      path: ['fecha_fin_vigencia']
  }
).refine(
  (data) => {
    // Validar cronograma de pagos si existe
    if (data.cronograma_pagos && data.cronograma_pagos.length > 0) {
      const totalCronograma = data.cronograma_pagos
        .reduce((sum, pago) => sum + pago.valor_pago, 0)
      
      return Math.abs(totalCronograma - data.valor_registro) < 0.01 // Tolerancia centavos
    }
    return true
  },
  {
    message: 'El total del cronograma de pagos debe coincidir con el valor del registro',
    path: ['cronograma_pagos']
  }
).refine(
  (data) => {
    // Validar fechas del cronograma estén dentro de la vigencia
    if (data.cronograma_pagos && data.cronograma_pagos.length > 0) {
      const fechaInicio = new Date(data.fecha_inicio_vigencia)
      const fechaFin = new Date(data.fecha_fin_vigencia)
      
      const fechasFueraVigencia = data.cronograma_pagos.some(pago => {
        const fechaPago = new Date(pago.fecha_programada)
        return fechaPago < fechaInicio || fechaPago > fechaFin
      })
      
      return !fechasFueraVigencia
    }
    return true
  },
  {
    message: 'Las fechas del cronograma deben estar dentro del período de vigencia',
    path: ['cronograma_pagos']
  }
).refine(
  (data) => {
    // Validar números de pago únicos y secuenciales
    if (data.cronograma_pagos && data.cronograma_pagos.length > 0) {
      const numerosPago = data.cronograma_pagos.map(p => p.numero_pago)
      const numerosUnicos = new Set(numerosPago)
      
      if (numerosPago.length !== numerosUnicos.size) return false
      
      // Verificar que sea secuencial desde 1
      const numerosOrdenados = [...numerosPago].sort((a, b) => a - b)
      return numerosOrdenados.every((num, index) => num === index + 1)
    }
    return true
  },
  {
    message: 'Los números de pago deben ser únicos y secuenciales (1, 2, 3...)',
    path: ['cronograma_pagos']
  }
)

// Tipo inferido del esquema
export type FormularioRPType = z.infer<typeof FormularioRPConValidacionesSchema>

// Esquema para búsqueda/filtros de RP
export const BusquedaRPSchema = z.object({
  numero_rp: z.string().optional(),
  beneficiario_nombre: z.string().optional(),
  tipo_contrato: z.nativeEnum(TipoContrato).optional(),
  estado: z.nativeEnum(EstadoRP).optional(),
  fecha_desde: z.string().optional(),
  fecha_hasta: z.string().optional(),
  valor_minimo: z.number().min(0).optional(),
  valor_maximo: z.number().min(0).optional(),
  cdp_numero: z.string().optional(),
  numero_contrato: z.string().optional()
})

export type BusquedaRPType = z.infer<typeof BusquedaRPSchema>
