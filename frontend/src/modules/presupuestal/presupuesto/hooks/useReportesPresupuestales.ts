/**
 * Hook para manejo de reportes presupuestales
 * Extraído para cumplir reglas CLAUDE.md (<400 líneas por archivo)
 */

import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { toast } from 'sonner'
import {
  TipoReporte,
  FormatoExportacion
} from '../types/reportes.types'
import type { FormularioGenerarReporte } from '../types/reportes.types'
import { reporteSchema } from '../utils/reportesValidation'
import ReportesPresupuestalesService from '../services/reportesService'
import { logger } from '@/utils/logger'

// Interfaz para datos de previsualización
interface DatosPreviewReporte {
  codigo?: string
  descripcion?: string
  detalle?: string
  presupuesto_inicial?: number
  presupuesto_modificado?: number
  apropiacion_inicial?: number
  apropiacion_final?: number
  modificaciones_adiciones_ma?: number
  modificaciones_adiciones_em?: number
  modificaciones_adiciones_total?: number
  modificaciones_reducciones_ma?: number
  modificaciones_reducciones_em?: number
  modificaciones_reducciones_total?: number
  modificaciones_ma?: number
  modificaciones_em?: number
  modificaciones_total?: number
  adiciones_ma?: number
  adiciones_em?: number
  adiciones_total?: number
  reducciones_ma?: number
  reducciones_em?: number
  reducciones_total?: number
  creditos_ma?: number
  creditos_em?: number
  creditos_total?: number
  contracredito_ma?: number
  contracredito_em?: number
  contracredito_total?: number
}

export const useReportesPresupuestales = (vigenciaActual: number | null) => {
  const [cargando, setCargando] = useState(false)
  const [previsualizando, setPrevisualizando] = useState(false)
  const [datosPreview, setDatosPreview] = useState<DatosPreviewReporte[]>([])

  const form = useForm<FormularioGenerarReporte>({
    resolver: zodResolver(reporteSchema),
    defaultValues: {
      tipo_reporte: TipoReporte.MODIFICACIONES_INGRESOS,
      vigencia_fiscal: vigenciaActual || 0, // Se actualizará cuando vigenciaActual esté disponible
      formato_exportacion: FormatoExportacion.EXCEL_CONTRALORIA,
      mes_hasta: new Date().getMonth() + 1,
      incluir_detalle: true,
      incluir_acumulado: true,
      filtrar_por_tipo: []
    }
  })

  const tipoReporte = form.watch('tipo_reporte')
  const vigenciaFiscal = form.watch('vigencia_fiscal')
  const mesHasta = form.watch('mes_hasta')

  /**
   * Generar y descargar reporte
   */
  const generarReporte = async (data: FormularioGenerarReporte, onSuccess?: () => void) => {
    try {
      setCargando(true)

      logger.debug('🚀 Iniciando generación de reporte...')
      logger.debug('📋 Datos del formulario:', data)

      // Preparar solicitud
      const solicitud = {
        tipo_reporte: data.tipo_reporte,
        vigencia_fiscal: data.vigencia_fiscal,
        formato_exportacion: data.formato_exportacion,
        parametros: {
          mes_hasta: data.mes_hasta,
          incluir_detalle: data.incluir_detalle,
          incluir_acumulado: data.incluir_acumulado,
          filtrar_por_tipo: data.filtrar_por_tipo
        }
      }

      logger.debug('📤 Solicitud a enviar:', solicitud)

      // Generar reporte
      const blob = await ReportesPresupuestalesService.generarReporte(solicitud)

      logger.debug('✅ Blob recibido:', { size: blob.size, type: blob.type })

      // Crear nombre de archivo
      const extension = data.formato_exportacion === FormatoExportacion.EXCEL_CONTRALORIA ? 'xlsx' : 'pdf'
      const nombreArchivo = ReportesPresupuestalesService.generarNombreArchivo(
        data.tipo_reporte,
        data.vigencia_fiscal,
        data.mes_hasta,
        extension
      )

      // Descargar archivo
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = nombreArchivo
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)

      toast.success('Reporte generado correctamente')
      onSuccess?.()
    } catch (error) {
      logger.error('❌ Error generando reporte:', error)

      // Si es error de Axios con responseType blob, intentar leer el mensaje
      if (error && typeof error === 'object' && 'response' in error) {
        const axiosError = error as { response?: { data?: Blob; status?: number } }
        if (axiosError.response?.data instanceof Blob) {
          try {
            const errorText = await axiosError.response.data.text()
            logger.error('📄 Error response text:', errorText)
            const errorJson = JSON.parse(errorText)
            toast.error(errorJson.error || 'Error al generar el reporte')
          } catch {
            toast.error('Error al generar el reporte')
          }
        } else {
          logger.error('📊 Error status:', axiosError.response?.status)
          toast.error('Error al generar el reporte')
        }
      } else {
        toast.error('Error al generar el reporte')
      }
      throw error
    } finally {
      setCargando(false)
    }
  }

  /**
   * Obtener previsualización del reporte
   */
  const obtenerPreview = async () => {
    try {
      setPrevisualizando(true)

      // Determinar tipo de presupuesto según el tipo de reporte
      let tipoPresupuesto = 'INGRESO'
      if (tipoReporte === TipoReporte.MODIFICACIONES_GASTOS || tipoReporte === TipoReporte.EJECUCION_GASTOS) {
        tipoPresupuesto = 'GASTO'
      }

      const datos = await ReportesPresupuestalesService.obtenerPreviewModificaciones(
        vigenciaFiscal,
        mesHasta,
        tipoPresupuesto
      )

      // Mapear campos del backend al formato esperado por el componente
      const datosMapeados = datos.map((item: DatosPreviewReporte) => ({
        ...item,
        descripcion: item.detalle, // Mapear 'detalle' a 'descripcion'
        adiciones_ma: item.modificaciones_adiciones_ma || 0,
        adiciones_em: item.modificaciones_adiciones_em || 0,
        adiciones_total: item.modificaciones_adiciones_total || 0,
        reducciones_ma: item.modificaciones_reducciones_ma || 0,
        reducciones_em: item.modificaciones_reducciones_em || 0,
        reducciones_total: item.modificaciones_reducciones_total || 0,
        modificaciones_ma: item.modificaciones_ma || 0,
        modificaciones_em: item.modificaciones_em || 0,
        modificaciones_total: item.modificaciones_total || 0,
        creditos_ma: item.creditos_ma || 0,
        creditos_em: item.creditos_em || 0,
        creditos_total: item.creditos_total || 0,
        contracredito_ma: item.contracredito_ma || 0,
        contracredito_em: item.contracredito_em || 0,
        contracredito_total: item.contracredito_total || 0,
        apropiacion_inicial: item.presupuesto_inicial || 0,
        apropiacion_final: item.presupuesto_modificado || 0
      }))

      setDatosPreview(datosMapeados)
      toast.success('Vista previa cargada')
    } catch (error) {
      logger.error('Error obteniendo preview:', error)
      toast.error('Error al cargar la vista previa')
      setDatosPreview([])
    } finally {
      setPrevisualizando(false)
    }
  }

  /**
   * Limpiar previsualización
   */
  const limpiarPreview = () => {
    setDatosPreview([])
  }

  /**
   * Validar si el formulario está completo
   */
  const esFormularioValido = () => {
    return form.formState.isValid
  }

  return {
    // Form methods
    form,
    cargando,
    previsualizando,
    datosPreview,

    // Estados derivados
    tipoReporte,
    vigenciaFiscal,
    mesHasta,

    // Acciones
    generarReporte,
    obtenerPreview,
    limpiarPreview,
    esFormularioValido,

    // Form handlers
    onSubmit: (data: FormularioGenerarReporte) => generarReporte(data)
  }
}