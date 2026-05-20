/**
 * Servicio para importación de archivos CSV y Excel
 * Incluye utilidades para parseo, validación y transformación de datos
 */

import * as XLSX from 'xlsx'
import api from './api'
import { logger } from '@/utils/logger'

export interface ImportacionConfig {
  tipoDocumento: 'cdp' | 'rp' | 'op' | 'beneficiarios' | 'rubros'
  delimitador?: string
  encoding?: string
  primeraFilaEsEncabezado?: boolean
}

export interface ResultadoImportacion<T = unknown> {
  exitosos: T[]
  errores: Array<{
    fila: number
    error: string
    datos?: Record<string, unknown>
  }>
  total: number
  procesados: number
}

/**
 * Procesa un archivo Excel/CSV y devuelve los datos como array de objetos
 */
export async function procesarArchivoExcel(
  archivo: File
): Promise<Array<Record<string, unknown>>> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()

    reader.onload = (e) => {
      try {
        const data = e.target?.result
        const workbook = XLSX.read(data, { type: 'binary' })
        const primerHoja = workbook.SheetNames[0]
        const worksheet = workbook.Sheets[primerHoja]
        const jsonData = XLSX.utils.sheet_to_json(worksheet) as Array<Record<string, unknown>>
        resolve(jsonData)
      } catch (error) {
        reject(new Error(`Error al procesar archivo: ${error}`))
      }
    }

    reader.onerror = () => {
      reject(new Error('Error al leer el archivo'))
    }

    reader.readAsBinaryString(archivo)
  })
}

/**
 * Valida y transforma datos importados según configuración
 */
export async function importarDatos<T>(
  archivo: File,
  _config: ImportacionConfig,
  validador: (fila: Record<string, unknown>, index: number) => { valido: boolean; error?: string; datos?: T }
): Promise<ResultadoImportacion<T>> {
  try {
    const datosRaw = await procesarArchivoExcel(archivo)
    
    const resultado: ResultadoImportacion<T> = {
      exitosos: [],
      errores: [],
      total: datosRaw.length,
      procesados: 0
    }

    datosRaw.forEach((fila, index) => {
      const validacion = validador(fila, index)
      resultado.procesados++

      if (validacion.valido && validacion.datos) {
        resultado.exitosos.push(validacion.datos)
      } else {
        resultado.errores.push({
          fila: index + 1,
          error: validacion.error || 'Error desconocido',
          datos: fila
        })
      }
    })

    return resultado
  } catch (error) {
    throw new Error(`Error en importación: ${error}`)
  }
}

/**
 * Exporta datos a archivo Excel
 */
export function exportarAExcel(
  datos: Array<Record<string, unknown>>,
  nombreArchivo: string
): void {
  const worksheet = XLSX.utils.json_to_sheet(datos)
  const workbook = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(workbook, worksheet, 'Datos')
  XLSX.writeFile(workbook, `${nombreArchivo}.xlsx`)
}

// ================================================================================
// SERVICIO ESPECÍFICO PARA IMPORTACIÓN DE RUBROS PRESUPUESTALES
// ================================================================================

export interface ImportacionCSVRequest {
  archivo: File
  tipoPresupuesto: 'INGRESO' | 'GASTO'
  empresaId: number
  vigencia: number  // Año de la vigencia fiscal
  modo?: 'solo_nuevos' | 'actualizar' | 'reemplazar'
  limpiarExistentes?: boolean
  configuracion?: {
    separador: string
    encoding: string
    saltarFilas: number
  }
}

export interface EstadisticasImportacion {
  filas_procesadas: number
  rubros_creados: number
  rubros_actualizados: number
  rubros_omitidos: number
  padres_creados: number
  errores: string[]
}

export interface ImportacionCSVResponse {
  success: boolean
  mensaje?: string
  estadisticas?: EstadisticasImportacion
  archivo_procesado?: string
  tipo_presupuesto?: string
  empresa_id?: string
  modo_importacion?: string
  rubros_importados?: number
  error?: string
}

class ImportacionService {
  private baseURL = '/presupuestal/rubros'

  /**
   * Importar rubros presupuestales desde archivo CSV
   */
  async importarCSV(datos: ImportacionCSVRequest): Promise<ImportacionCSVResponse> {
    if (import.meta.env.DEV) {
      // eslint-disable-next-line no-console
      logger.debug('📤 Preparando importación CSV:', {
        tipoPresupuesto: datos.tipoPresupuesto,
        empresaId: datos.empresaId,
        vigencia: datos.vigencia,
        modo: datos.modo,
        limpiarExistentes: datos.limpiarExistentes,
        archivoNombre: datos.archivo.name,
        archivoTamaño: datos.archivo.size
      })
    }

    const formData = new FormData()
    formData.append('archivo', datos.archivo)
    formData.append('tipo_presupuesto', datos.tipoPresupuesto)
    // NO enviar empresa_id - el backend lo obtiene de request.user.empresa.id
    formData.append('vigencia', datos.vigencia.toString())
    
    // Solo enviar modo si no es el default
    if (datos.modo && datos.modo !== 'solo_nuevos') {
      formData.append('modo', datos.modo)
    }
    
    // Solo enviar limpiar_existentes si es true
    if (datos.limpiarExistentes) {
      formData.append('limpiar_existentes', 'true')
    }

    const formDataEntries: Record<string, string | number> = {
      archivo: datos.archivo.name,
      tipo_presupuesto: datos.tipoPresupuesto,
      vigencia: datos.vigencia,
    }
    
    if (datos.modo && datos.modo !== 'solo_nuevos') {
      formDataEntries.modo = datos.modo
    }
    
    if (datos.limpiarExistentes) {
      formDataEntries.limpiar_existentes = 'true'
    }

    if (import.meta.env.DEV) {
      // eslint-disable-next-line no-console
      logger.debug('📤 FormData preparado:', formDataEntries)
    }

    const response = await api.post(`${this.baseURL}/importar-csv/`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })

    // El backend retorna { success, mensaje, data: { estadisticas } }
    // Pero el frontend espera { success, mensaje, estadisticas }
    // Normalizar la respuesta
    const backendResponse = response.data
    
    if (backendResponse.data && backendResponse.data.filas_procesadas !== undefined) {
      // Nueva estructura del backend
      return {
        success: backendResponse.success,
        mensaje: backendResponse.mensaje,
        estadisticas: {
          filas_procesadas: backendResponse.data.filas_procesadas,
          rubros_creados: backendResponse.data.rubros_creados,
          rubros_actualizados: backendResponse.data.rubros_actualizados || 0,
          rubros_omitidos: backendResponse.data.rubros_omitidos || 0,
          padres_creados: backendResponse.data.padres_creados || 0,
          errores: backendResponse.data.errores || []
        }
      }
    }
    
    // Compatibilidad con estructura antigua (si existe)
    return backendResponse
  }

  /**
   * Validar archivo CSV antes de importar
   */
  validarArchivoCSV(archivo: File): { esValido: boolean; error?: string } {
    // Validar extensión
    if (!archivo.name.toLowerCase().endsWith('.csv')) {
      return { esValido: false, error: 'El archivo debe tener extensión .csv' }
    }

    // Validar tamaño (máximo 10MB)
    const maxSize = 10 * 1024 * 1024 // 10MB
    if (archivo.size > maxSize) {
      return { esValido: false, error: 'El archivo no puede ser mayor a 10MB' }
    }

    return { esValido: true }
  }

  /**
   * Previsualizar contenido del CSV antes de importar
   */
  async previsualizarCSV(
    archivo: File
  ): Promise<{ columnas: string[]; filas: Record<string, string>[]; error?: string }> {
    return new Promise((resolve) => {
      const reader = new FileReader()

      reader.onload = (e) => {
        try {
          const contenido = e.target?.result as string
          const lineas = contenido.split('\n').filter((linea) => linea.trim())

          if (lineas.length < 2) {
            resolve({
              columnas: [],
              filas: [],
              error: 'El archivo debe tener al menos un encabezado y una fila de datos',
            })
            return
          }

          // Parsear encabezados
          const columnas = lineas[0].split(',').map((col) => col.trim().replace(/"/g, ''))

          // Parsear primeras 5 filas como preview
          const filas = lineas.slice(1, 6).map((linea) => {
            const valores = linea.split(',').map((val) => val.trim().replace(/"/g, ''))
            const fila: Record<string, string> = {}
            columnas.forEach((col, index) => {
              fila[col] = valores[index] || ''
            })
            return fila
          })

          resolve({ columnas, filas })
        } catch (error) {
          resolve({
            columnas: [],
            filas: [],
            error: 'Error al parsear el archivo CSV',
          })
        }
      }

      reader.onerror = () => {
        resolve({
          columnas: [],
          filas: [],
          error: 'Error al leer el archivo',
        })
      }

      reader.readAsText(archivo, 'UTF-8')
    })
  }

  /**
   * Descargar plantilla CSV según tipo de presupuesto
   */
  async descargarPlantillaCSV(tipoPresupuesto: 'INGRESO' | 'GASTO'): Promise<void> {
    const response = await api.get(
      `${this.baseURL}/plantilla-csv/?tipo_presupuesto=${tipoPresupuesto}`,
      {
        responseType: 'blob',
      }
    )

    // Crear enlace de descarga
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `plantilla_rubros_${tipoPresupuesto.toLowerCase()}.csv`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  }
}

// Exportar instancia única del servicio
export const importacionService = new ImportacionService()

// Export default para compatibilidad
export default {
  procesarArchivoExcel,
  importarDatos,
  exportarAExcel,
  importacionService
}