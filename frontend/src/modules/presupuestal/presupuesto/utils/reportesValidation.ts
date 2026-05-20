/**
 * Validaciones para generación de reportes de Contraloría
 * Esquemas Zod para formulario de reportes
 */

import * as z from 'zod'
import { TipoReporte, FormatoExportacion } from '../types/reportes.types'

export const reporteSchema = z.object({
  tipo_reporte: z.nativeEnum(TipoReporte),
  vigencia_fiscal: z.number()
    .min(2020, 'La vigencia fiscal debe ser mayor o igual a 2020')
    .max(new Date().getFullYear(), `La vigencia fiscal no puede ser mayor a ${new Date().getFullYear()}`),
  formato_exportacion: z.nativeEnum(FormatoExportacion),
  mes_hasta: z.number()
    .min(1, 'El mes debe estar entre 1 y 12')
    .max(12, 'El mes debe estar entre 1 y 12')
    .optional(),
  incluir_detalle: z.boolean().default(true),
  incluir_acumulado: z.boolean().default(true),
  filtrar_por_tipo: z.array(z.string()).default([])
}).refine((data) => {
  // Si se especifica mes_hasta, debe ser válido para la vigencia actual
  if (data.mes_hasta && data.vigencia_fiscal === new Date().getFullYear()) {
    const mesActual = new Date().getMonth() + 1
    return data.mes_hasta <= mesActual
  }
  return true
}, {
  message: "No puede seleccionar un mes futuro para la vigencia actual",
  path: ["mes_hasta"]
})

/**
 * Obtiene la descripción de un tipo de reporte
 */
export const obtenerDescripcionTipoReporte = (tipo: TipoReporte): string => {
  const descripciones = {
    [TipoReporte.MODIFICACIONES_INGRESOS]: 'Reporte mensual acumulativo de modificaciones presupuestales de ingresos con columnas M.A., E.M. y Total',
    [TipoReporte.MODIFICACIONES_GASTOS]: 'Reporte mensual acumulativo de modificaciones presupuestales de gastos con columnas M.A., E.M. y Total',
    [TipoReporte.EJECUCION_INGRESOS]: 'Reporte de ejecución presupuestal de ingresos con análisis mes a mes',
    [TipoReporte.EJECUCION_GASTOS]: 'Reporte de ejecución presupuestal de gastos con análisis mes a mes'
  }
  return descripciones[tipo] || 'Descripción no disponible'
}

/**
 * Obtiene la descripción de un formato de exportación
 */
export const obtenerDescripcionFormato = (formato: FormatoExportacion): string => {
  const descripciones = {
    [FormatoExportacion.EXCEL_CONTRALORIA]: 'Archivo Excel con formato oficial de Contraloría (.xlsx)',
    [FormatoExportacion.PDF_OFICIAL]: 'Documento PDF oficial para presentación (.pdf)'
  }
  return descripciones[formato] || 'Descripción no disponible'
}

/**
 * Obtiene las opciones de meses disponibles
 */
export const obtenerOpcionesMeses = () => [
  { value: 1, label: 'Enero' },
  { value: 2, label: 'Febrero' },
  { value: 3, label: 'Marzo' },
  { value: 4, label: 'Abril' },
  { value: 5, label: 'Mayo' },
  { value: 6, label: 'Junio' },
  { value: 7, label: 'Julio' },
  { value: 8, label: 'Agosto' },
  { value: 9, label: 'Septiembre' },
  { value: 10, label: 'Octubre' },
  { value: 11, label: 'Noviembre' },
  { value: 12, label: 'Diciembre' }
]