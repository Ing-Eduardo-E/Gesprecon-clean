/**
 * Validaciones para modificaciones presupuestales
 * Extraído de FormularioModificacionPresupuestal.tsx para cumplir reglas CLAUDE.md
 */

import * as z from 'zod'
import { TipoModificacion } from '../../modificaciones/types/modificaciones.types'

// Schema de validación para modificaciones presupuestales
export const modificacionSchema = z.object({
  tipo_modificacion: z.nativeEnum(TipoModificacion),
  vigencia_fiscal: z.number(),
  numero_acto_administrativo: z.string().optional(),
  fecha_expedicion: z.string().optional(),
  objeto: z.string().min(10, 'El objeto debe tener al menos 10 caracteres'),
  rubros_ingresos: z.array(z.object({
    rubro_id: z.number(),
    valor_modificacion: z.number(),
    justificacion: z.string().min(10, 'Justificación requerida')
  })),
  rubros_gastos: z.array(z.object({
    rubro_id: z.number(),
    valor_modificacion: z.number(), 
    justificacion: z.string().min(10, 'Justificación requerida')
  }))
}).refine((data) => {
  // Validar que al menos haya un rubro afectado
  const tieneRubros = data.rubros_ingresos.length > 0 || data.rubros_gastos.length > 0
  return tieneRubros
}, {
  message: "Debe seleccionar al menos un rubro para modificar",
  path: ["rubros_gastos"]
}).refine((data) => {
  // Validar equilibrio para créditos (redistribución sin cambiar total)
  if (data.tipo_modificacion === TipoModificacion.CREDITO) {
    const totalIngresos = data.rubros_ingresos.reduce((sum, rubro) => 
      sum + (rubro.valor_modificacion || 0), 0)
    const totalGastos = data.rubros_gastos.reduce((sum, rubro) => 
      sum + (rubro.valor_modificacion || 0), 0)
    
    return Math.abs(totalIngresos + totalGastos) < 0.01 // Debe estar equilibrado
  }
  return true
}, {
  message: "Para créditos, el total de modificaciones debe estar equilibrado (suma = 0)",
  path: ["equilibrio"]
})

/**
 * Obtiene la descripción de un tipo de modificación
 * @param tipo Tipo de modificación
 * @returns Descripción del tipo de modificación
 */
export const obtenerDescripcionTipo = (tipo: TipoModificacion): string => {
  const descripciones = {
    [TipoModificacion.ADICION]: 'Aumenta el presupuesto total incorporando nuevos recursos',
    [TipoModificacion.REDUCCION]: 'Disminuye el presupuesto total por menor disponibilidad',
    [TipoModificacion.CREDITO]: 'Redistribuye recursos sin cambiar el total presupuestal',
    [TipoModificacion.CONTRACREDITO]: 'Revierte una modificación de crédito anterior',
    [TipoModificacion.APLAZAMIENTO]: 'Suspende temporalmente la ejecución presupuestal',
    [TipoModificacion.DESAPLAZAMIENTO]: 'Reactiva rubros previamente aplazados'
  }
  return descripciones[tipo] || 'Tipo no definido'
}

/**
 * Obtiene el color de badge para un tipo de modificación
 * @param tipo Tipo de modificación
 * @returns Color del badge
 */
export const obtenerColorTipo = (tipo: TipoModificacion): string => {
  const colores = {
    [TipoModificacion.ADICION]: 'bg-green-100 text-green-700 border-green-200',
    [TipoModificacion.REDUCCION]: 'bg-red-100 text-red-700 border-red-200',
    [TipoModificacion.CREDITO]: 'bg-blue-100 text-blue-700 border-blue-200',
    [TipoModificacion.CONTRACREDITO]: 'bg-purple-100 text-purple-700 border-purple-200',
    [TipoModificacion.APLAZAMIENTO]: 'bg-orange-100 text-orange-700 border-orange-200',
    [TipoModificacion.DESAPLAZAMIENTO]: 'bg-cyan-100 text-cyan-700 border-cyan-200'
  }
  return colores[tipo] || 'bg-gray-100 text-gray-700 border-gray-200'
}