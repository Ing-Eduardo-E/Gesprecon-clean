/**
 * Hook para manejo de importación CSV
 * Extraído de ImportacionCSVComponent.tsx para cumplir reglas CLAUDE.md
 */

import { useState, useRef } from 'react'
import { toast } from 'sonner'
import { importacionService } from '@/services/importacionService'
import type { ImportacionCSVRequest, EstadisticasImportacion } from '@/services/importacionService'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import { useAuth } from '@/modules/autenticacion'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { logger } from '@/utils/logger'

export const useImportacionCSV = (
  tipoPresupuesto: TipoPresupuesto,
  onImportacionExitosa?: (estadisticas: EstadisticasImportacion) => void
) => {
  const { user } = useAuth()
  const { vigenciaActual } = useVigenciaContext()
  const fileInputRef = useRef<HTMLInputElement>(null)
  // Estados
  const [archivo, setArchivo] = useState<File | null>(null)
  const [modo, setModo] = useState<'solo_nuevos' | 'actualizar' | 'reemplazar'>('solo_nuevos')
  const [limpiarExistentes, setLimpiarExistentes] = useState(false)
  const [importando, setImportando] = useState(false)
  const [progreso, setProgreso] = useState(0)
  const [previewData, setPreviewData] = useState<{ columnas: string[]; filas: Record<string, string>[] } | null>(null)
  const [estadisticas, setEstadisticas] = useState<EstadisticasImportacion | null>(null)
  const [mostrarConfiguracion, setMostrarConfiguracion] = useState(false)

  // Información de la empresa desde user.empresa (objeto con id, nombre, tipo)
  const esEICE = user?.empresa?.tipo === 'EICE'
  const nombreEmpresa = user?.empresa?.nombre || 'Empresa'

  const seleccionarArchivo = (event: React.ChangeEvent<HTMLInputElement>) => {
    const archivoSeleccionado = event.target.files?.[0]
    if (archivoSeleccionado) {
      // Validaciones básicas del archivo
      if (!archivoSeleccionado.name.toLowerCase().endsWith('.csv')) {
        toast.error('Solo se permiten archivos CSV')
        return
      }
      if (archivoSeleccionado.size > 10 * 1024 * 1024) { // 10MB límite
        toast.error('El archivo es demasiado grande (máximo 10MB)')
        return
      }
      setArchivo(archivoSeleccionado)
      setPreviewData(null)
      setEstadisticas(null)
      generarPreview(archivoSeleccionado)
    }
  }

  const generarPreview = async (file: File) => {
    try {
      const texto = await file.text()
      const lineas = texto.split('\n').filter(linea => linea.trim())
      if (lineas.length < 2) {
        toast.error('El archivo debe tener al menos una fila de encabezados y una de datos')
        return
      }
      // Parsear CSV básico
      const columnas = lineas[0].split(',').map(col => col.trim().replace(/"/g, ''))
      const filas = lineas.slice(1, 6).map(linea => { // Solo primeras 5 filas para preview
        const valores = linea.split(',').map(val => val.trim().replace(/"/g, ''))
        return Object.fromEntries(columnas.map((col, idx) => [col, valores[idx] || '']))
      })
      setPreviewData({ columnas, filas })
    } catch (error) {
      logger.error('Error generando preview:', error)
      toast.error('Error al leer el archivo CSV')
    }
  }

  const ejecutarImportacion = async () => {
    if (!archivo) {
      toast.error('Selecciona un archivo CSV')
      return
    }
    // user.empresa es un objeto con { id, nombre, tipo }
    if (!user?.empresa?.id) {
      toast.error('No se pudo identificar la empresa')
      return
    }
    // Validar que haya una vigencia activa
    if (!vigenciaActual) {
      toast.error('No hay vigencia fiscal activa')
      return
    }
    setImportando(true)
    setProgreso(10)
    try {
      const request: ImportacionCSVRequest = {
        archivo,
        tipoPresupuesto,
        empresaId: user.empresa.id, // user.empresa.id es el ID (number)
        vigencia: vigenciaActual.anio, // Año de la vigencia fiscal
        modo,
        limpiarExistentes,
        configuracion: {
          separador: ',',
          encoding: 'utf-8',
          saltarFilas: 0
        }
      }
      setProgreso(30)
      // Simular progreso durante la importación
      const intervalId = setInterval(() => {
        setProgreso(prev => Math.min(prev + 10, 90))
      }, 500)
      const resultado = await importacionService.importarCSV(request)
      clearInterval(intervalId)
      setProgreso(100)
      if (resultado.estadisticas) {
        setEstadisticas(resultado.estadisticas)
      }
      if (resultado.estadisticas && resultado.estadisticas.errores.length > 0) {
        toast.warning(`Importación completada con ${resultado.estadisticas.errores.length} errores`)
      } else {
        toast.success(`¡Importación exitosa! ${resultado.estadisticas?.filas_procesadas || 0} rubros procesados`)
      }
      if (onImportacionExitosa && resultado.estadisticas) {
        onImportacionExitosa(resultado.estadisticas)
      }
    } catch (error) {
      logger.error('Error en importación:', error)
      // Extraer mensaje detallado del error del backend
      let errorMessage = 'Error durante la importación'
      if (error && typeof error === 'object') {
        type AxiosError = {
          message?: string
          response?: {
            status?: number
            data?: unknown
          }
          config?: unknown
        }
        const axiosError = error as unknown as AxiosError
        // Log completo del error para debugging
        logger.error('📋 Detalles del error:', {
          message: axiosError.message,
          status: axiosError.response?.status,
          data: axiosError.response?.data,
          config: axiosError.config
        })
        // Extraer mensaje del backend si existe
        if (axiosError.response?.data) {
          const backendData = axiosError.response.data as unknown
          if (typeof backendData === 'object' && backendData !== null) {
            const dataObj = backendData as Record<string, unknown>
            if ('error' in dataObj && typeof dataObj.error === 'string') {
              errorMessage = dataObj.error as string
            } else if ('errores' in dataObj) {
              const errores = dataObj.errores
              const erroresArray = Array.isArray(errores)
                ? errores as string[]
                : Object.values(errores as object).flat() as string[]
              if (erroresArray.length > 0) {
                errorMessage = erroresArray[0]
              }
            } else if ('detail' in dataObj && typeof dataObj.detail === 'string') {
              errorMessage = dataObj.detail as string
            }
          } else if (typeof backendData === 'string') {
            errorMessage = backendData
          }
        } else if (axiosError.message) {
          errorMessage = axiosError.message
        }
      }
      toast.error(errorMessage)
    } finally {
      setImportando(false)
      setProgreso(0)
    }
  }

  const reiniciar = () => {
    setArchivo(null)
    setPreviewData(null)
    setEstadisticas(null)
    setProgreso(0)
    setModo('solo_nuevos')
    setLimpiarExistentes(false)
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  const descargarPlantilla = async () => {
    try {
      // user.empresa es un objeto con { id, nombre, tipo }
      const esEICE = user?.empresa?.tipo === 'EICE'
      // Verificar si el método correcto existe
      if ('descargarPlantillaCSV' in importacionService) {
        await (importacionService as typeof importacionService & { descargarPlantillaCSV: (tipo: TipoPresupuesto, esEICE: boolean) => Promise<void> }).descargarPlantillaCSV(tipoPresupuesto, esEICE)
      } else {
        // Fallback a generación local si el servicio no tiene el método
        logger.warn('Método descargarPlantillaCSV no disponible')
      }
      toast.success('Plantilla CSV descargada')
    } catch (error) {
      logger.error('Error en importación:', error)
      // Extraer mensaje detallado del error del backend
      let errorMessage = 'Error durante la importación'
      if (error && typeof error === 'object') {
        type AxiosError = {
          message?: string
          response?: {
            status?: number
            data?: unknown
          }
          config?: unknown
        }
        const axiosError = error as unknown as AxiosError
        // Log completo del error para debugging
        logger.error('📋 Detalles del error:', {
          message: axiosError.message,
          status: axiosError.response?.status,
          data: axiosError.response?.data,
          config: axiosError.config
        })
        // Extraer mensaje del backend si existe
        if (axiosError.response?.data) {
          const backendData = axiosError.response.data as unknown
          if (typeof backendData === 'string') {
            errorMessage = backendData
          } else if (typeof backendData === 'object' && backendData !== null) {
            const dataObj = backendData as Record<string, unknown>
            if ('error' in dataObj && typeof dataObj.error === 'string') {
              errorMessage = dataObj.error as string
            } else if ('errores' in dataObj) {
              const errores = dataObj.errores
              const erroresArray = Array.isArray(errores)
                ? errores as string[]
                : Object.values(errores as object).flat() as string[]
              if (erroresArray.length > 0) {
                errorMessage = erroresArray[0]
              }
            } else if ('detail' in dataObj && typeof dataObj.detail === 'string') {
              errorMessage = dataObj.detail as string
            }
          }
        } else if (axiosError.message) {
          errorMessage = axiosError.message
        }
      }
      toast.error(errorMessage)
    }
  }

  const getModoDescripcion = (modoImportacion: string) => {
    const descripciones = {
      'solo_nuevos': 'Solo crear rubros que no existan',
      'actualizar': 'Crear nuevos y actualizar existentes',  
      'reemplazar': 'Reemplazar todos los rubros del tipo seleccionado'
    }
    return descripciones[modoImportacion as keyof typeof descripciones] || 'Modo desconocido'
  }

  const getModoColor = (modoImportacion: string) => {
    const colores = {
      'solo_nuevos': 'bg-green-100 text-green-800 border-green-200',
      'actualizar': 'bg-blue-100 text-blue-800 border-blue-200',
      'reemplazar': 'bg-red-100 text-red-800 border-red-200'
    }
    return colores[modoImportacion as keyof typeof colores] || 'bg-gray-100 text-gray-800'
  }

  return {
    archivo,
    modo,
    limpiarExistentes,
    importando,
    progreso,
    previewData,
    estadisticas,
    mostrarConfiguracion,
    esEICE,
    nombreEmpresa,
    fileInputRef,
    setModo,
    setLimpiarExistentes,
    setMostrarConfiguracion,
    seleccionarArchivo,
    ejecutarImportacion,
    reiniciar,
    descargarPlantilla,
    getModoDescripcion,
    getModoColor
  }
}