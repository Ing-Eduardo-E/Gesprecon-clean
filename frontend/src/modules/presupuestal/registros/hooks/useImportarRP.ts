/**
 * Hooks para importación de RPs desde Excel
 */
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import api from '@/services/api'

interface ResultadosImportacion {
  total: number
  exitosos: number
  errores: number
  omitidos: number
  detalles: Array<{
    fila: number
    estado: 'exitoso' | 'error' | 'omitido'
    mensaje: string
    numero_rp?: string
  }>
}

/**
 * Hook para importar RPs desde Excel
 */
export const useImportarRPExcel = () => {
  const queryClient = useQueryClient()
  
  return useMutation<ResultadosImportacion, Error, { formData: FormData }>({
    mutationFn: async ({ formData }) => {
      const response = await api.post<ResultadosImportacion>(
        '/presupuestal/registros-presupuestales/importar_excel/',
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
      // Invalidar cache de React Query para actualizar la lista de RPs
      if (data.exitosos > 0) {
        queryClient.invalidateQueries({ queryKey: ['registros-presupuestales'] })
        queryClient.invalidateQueries({ queryKey: ['estadisticas-rp'] })
        
        toast.success(
          `Importación completada: ${data.exitosos} RP(s) importados exitosamente`
        )
      }
      if (data.errores > 0) {
        toast.warning(
          `Se encontraron ${data.errores} error(es) durante la importación`
        )
      }
      if (data.omitidos > 0) {
        toast.info(
          `Se omitieron ${data.omitidos} RP(s) porque ya existían`
        )
      }
    },
    onError: (error: Error) => {
      // Extraer mensaje detallado del backend si está disponible
      let errorMessage = 'Ocurrió un error al importar el archivo'
      
      if (error.response?.data?.mensaje) {
        // El backend envía el mensaje detallado en el campo 'mensaje'
        errorMessage = error.response.data.mensaje
      } else if (error.response?.data?.error) {
        // Fallback al campo 'error' si no hay 'mensaje'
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
 * Hook para descargar plantilla Excel con CDPs disponibles
 */
export const useDescargarPlantillaRP = () => {
  return useMutation<Blob, Error, { vigenciaFiscal?: number }>({
    mutationFn: async ({ vigenciaFiscal }) => {
      const url = vigenciaFiscal
        ? `/presupuestal/registros-presupuestales/descargar_plantilla/?vigencia_fiscal=${vigenciaFiscal}`
        : '/presupuestal/registros-presupuestales/descargar_plantilla/'
      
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
        ? `Plantilla_Importacion_RP_${variables.vigenciaFiscal}.xlsx`
        : 'Plantilla_Importacion_RP.xlsx'
      link.download = filename
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      
      const mensaje = variables.vigenciaFiscal
        ? `Plantilla descargada con CDPs de vigencia ${variables.vigenciaFiscal}`
        : 'Plantilla descargada exitosamente'
      toast.success(mensaje)
    },
    onError: (error) => {
      toast.error(`Error al descargar plantilla: ${error.message}`)
    },
  })
}
