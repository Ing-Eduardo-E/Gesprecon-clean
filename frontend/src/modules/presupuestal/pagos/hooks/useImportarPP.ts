/**
 * Hooks para importación de PPs desde Excel
 * Sigue el patrón de useImportarRP.ts
 */
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import api from '@/services/api'
import { ppQueryKeys } from './usePagos'

interface ResultadosImportacionPP {
  importados: number
  errores: { fila: number; error: string }[]
  advertencias: { fila: number; advertencia?: string; mensaje?: string }[]
  total_procesados: number
  pagos_creados: {
    fila: number
    numero_pp: string
    op: string
    valor: number
    estado: string
  }[]
  modo_historico: boolean
}

/**
 * Hook para importar PPs desde Excel
 */
export const useImportarPPExcel = () => {
  const queryClient = useQueryClient()

  return useMutation<ResultadosImportacionPP, Error, { formData: FormData }>({
    mutationFn: async ({ formData }) => {
      const response = await api.post<ResultadosImportacionPP>(
        '/presupuestal/pagos-presupuestales/importar_excel/',
        formData,
        {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        }
      )
      return response.data
    },
    onSuccess: (data) => {
      // Invalidar cache de React Query para actualizar la lista de PPs
      if (data.importados > 0) {
        queryClient.invalidateQueries({ queryKey: ppQueryKeys.lists() })
        queryClient.invalidateQueries({ queryKey: ppQueryKeys.estadisticas() })
        queryClient.invalidateQueries({ queryKey: ['ops-causadas-para-pago'] })

        toast.success(
          `Importación completada: ${data.importados} PP(s) importados exitosamente`
        )
      }
      if (data.errores && data.errores.length > 0) {
        toast.warning(
          `Se encontraron ${data.errores.length} error(es) durante la importación`
        )
      }
    },
    onError: (error: Error) => {
      // Extraer mensaje detallado del backend si está disponible
      let errorMessage = 'Ocurrió un error al importar el archivo'

      if (error.response?.data?.mensaje) {
        errorMessage = error.response.data.mensaje
      } else if (error.response?.data?.error) {
        errorMessage = error.response.data.error
      } else if (error.response?.data?.detail) {
        errorMessage = error.response.data.detail
      } else if (error.message) {
        errorMessage = error.message
      }

      toast.error(`Error al importar: ${errorMessage}`)
    },
  })
}

/**
 * Hook para descargar plantilla Excel para importación de PPs
 */
export const useDescargarPlantillaPP = () => {
  return useMutation<Blob, Error, { vigenciaFiscal?: number }>({
    mutationFn: async ({ vigenciaFiscal }) => {
      const url = vigenciaFiscal
        ? `/presupuestal/pagos-presupuestales/descargar_plantilla/?vigencia_fiscal=${vigenciaFiscal}`
        : '/presupuestal/pagos-presupuestales/descargar_plantilla/'

      const response = await api.get(url, {
        responseType: 'blob',
      })
      return response.data
    },
    onSuccess: (blob, variables) => {
      // Crear URL temporal para el blob
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      const filename = variables.vigenciaFiscal
        ? `Plantilla_Importacion_PP_${variables.vigenciaFiscal}.xlsx`
        : 'Plantilla_Importacion_PP.xlsx'
      link.download = filename
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)

      toast.success('Plantilla descargada exitosamente')
    },
    onError: (error) => {
      toast.error(`Error al descargar plantilla: ${error.message}`)
    },
  })
}
