/**
 * Modal de Importación de Beneficiarios desde Excel
 * Sistema GESPRECON
 * 
 * Permite:
 * - Descargar plantilla Excel
 * - Subir archivo Excel
 * - Ver reporte de importación
 */

import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { Upload, Download, FileSpreadsheet, CheckCircle2, XCircle, AlertCircle, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Progress } from '@/components/ui/progress'
import { toast } from 'sonner'
import { getTodayISO } from '@/utils/dateUtils'
import { beneficiariosService, type ImportacionResult } from '../services/beneficiariosService'
import { beneficiariosQueryKeys } from '../hooks/useBeneficiarios'
import { logger } from '@/utils/logger'

interface ModalImportarExcelProps {
  open: boolean
  onClose: () => void
  onSuccess: () => void
}

export function ModalImportarExcel({ open, onClose, onSuccess }: ModalImportarExcelProps) {
  const queryClient = useQueryClient()
  const [file, setFile] = useState<File | null>(null)
  const [importing, setImporting] = useState(false)
  const [result, setResult] = useState<ImportacionResult | null>(null)

  const handleDownloadTemplate = async () => {
    try {
      const blob = await beneficiariosService.descargarPlantilla()
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `plantilla_beneficiarios_${getTodayISO()}.xlsx`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      toast.success('Plantilla descargada exitosamente')
    } catch (error) {
      toast.error('Error al descargar plantilla')
      logger.error(error)
    }
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0]

      // Validación estricta de tipo y extensión
      const validTypes = [
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', // .xlsx
        'application/vnd.ms-excel' // .xls
      ]

      const fileExtension = selectedFile.name.split('.').pop()?.toLowerCase()
      const isValidExtension = fileExtension === 'xlsx' || fileExtension === 'xls'

      if (!validTypes.includes(selectedFile.type) && !isValidExtension) {
        toast.error('Formato de archivo no válido. Solo se permiten archivos Excel (.xlsx, .xls).')
        setFile(null)
        if (e.target) e.target.value = '' // Reset input
        return
      }

      // Sanitización/Validación de Tamaño: máximo 5MB
      const maxSize = 5 * 1024 * 1024
      if (selectedFile.size > maxSize) {
        toast.error('El archivo excede el tamaño máximo permitido de 5MB.')
        setFile(null)
        if (e.target) e.target.value = ''
        return
      }

      setFile(selectedFile)
      setResult(null)
    }
  }

  const handleImport = async () => {
    if (!file) {
      toast.error('Por favor seleccione un archivo')
      return
    }

    setImporting(true)
    setResult(null)

    try {
      const importResult = await beneficiariosService.importarExcel(file)
      setResult(importResult)

      if (importResult.exitosos > 0) {
        // Invalidar todas las queries de beneficiarios para refrescar la lista
        queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.lists() })
        queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.activos() })
        queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.responsables() })

        toast.success(`${importResult.exitosos} beneficiarios importados exitosamente`)
        onSuccess()
      }

      if (importResult.errores > 0) {
        toast.warning(`${importResult.errores} filas con errores`)
      }
    } catch (error: unknown) {
      const err = error as { response?: { data?: { error?: string } } }
      toast.error(err.response?.data?.error || 'Error al importar archivo')
      logger.error(error)
    } finally {
      setImporting(false)
    }
  }

  const handleClose = () => {
    setFile(null)
    setResult(null)
    onClose()
  }

  return (
    <Dialog open={open} onOpenChange={() => !importing && handleClose()}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto bg-benef-bg-card border-benef-border rounded-xl">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-benef-text pres-title-lg">
            <div className="p-2 rounded-lg bg-green-100 dark:bg-green-900/30">
              <FileSpreadsheet className="h-5 w-5 text-green-600 dark:text-green-400" />
            </div>
            Importar Beneficiarios desde Excel
          </DialogTitle>
          <DialogDescription className="text-benef-text-muted">
            Cargue un archivo Excel con los datos de los beneficiarios
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {/* Paso 1: Descargar plantilla */}
          <div className="bg-benef-bg-inset p-4 rounded-lg border border-benef-border transition-colors">
            <h3 className="font-semibold text-benef-text mb-2">1. Descargar Plantilla</h3>
            <p className="text-sm text-benef-text-muted mb-3">
              Descargue la plantilla Excel, complete los datos y guárdela
            </p>
            <Button onClick={handleDownloadTemplate} variant="outline" className="w-full border-benef-border text-benef-text hover:bg-benef-bg-card">
              <Download className="h-4 w-4 mr-2" />
              Descargar Plantilla Excel
            </Button>
          </div>

          {/* Paso 2: Subir archivo */}
          <div className="bg-benef-bg-inset p-4 rounded-lg border border-benef-border transition-colors">
            <h3 className="font-semibold text-benef-text mb-2">2. Seleccionar Archivo</h3>
            <div className="space-y-3">
              <label htmlFor="excel-file-input" className="block text-sm font-medium text-benef-text-muted">
                Archivo Excel (.xlsx, .xls) - Max. 5MB
              </label>
              <input
                id="excel-file-input"
                type="file"
                accept=".xlsx,.xls,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel"
                onChange={handleFileChange}
                disabled={importing}
                aria-label="Seleccionar archivo Excel para importar beneficiarios"
                className="w-full text-sm text-benef-text-muted
                  file:mr-4 file:py-2 file:px-4
                  file:rounded-md file:border-0
                  file:text-sm file:font-semibold
                  file:bg-benef-accent-orange/10 file:text-benef-accent-orange
                  hover:file:bg-benef-accent-orange/20 cursor-pointer
                  focus:outline-none focus:ring-2 focus:ring-benef-accent-orange/50 transition-all
                  disabled:opacity-50 disabled:cursor-not-allowed"
              />
              {file && (
                <p className="text-sm text-benef-text-muted">
                  Archivo seleccionado: <strong className="text-benef-text">{file.name}</strong>
                  <span className="text-xs ml-2">({(file.size / 1024).toFixed(1)} KB)</span>
                </p>
              )}
            </div>
          </div>

          {/* Paso 3: Importar */}
          <div className="flex gap-3">
            <Button
              onClick={handleImport}
              disabled={!file || importing}
              className="flex-1 bg-benef-accent-orange hover:bg-benef-accent-orange/90 text-white transition-colors"
            >
              {importing ? (
                <>
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2" />
                  Procesando Archivo...
                </>
              ) : (
                <>
                  <Upload className="h-4 w-4 mr-2" />
                  Importar Beneficiarios
                </>
              )}
            </Button>
            <Button variant="outline" onClick={handleClose} disabled={importing} className="border-benef-border text-benef-text hover:bg-benef-bg-inset">
              <X className="h-4 w-4 mr-2" />
              Cancelar
            </Button>
          </div>

          {/* Resultado de importación */}
          {result && (
            <div className="mt-4 space-y-3 animate-in fade-in slide-in-from-bottom-2 duration-300">
              <Alert className="bg-benef-bg-inset border-benef-border shadow-sm">
                <AlertDescription>
                  <div className="flex items-center gap-2 mb-2 text-benef-text">
                    <strong>Resultado de Importación:</strong>
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-sm text-benef-text-muted">
                    <div className="border border-benef-border bg-benef-bg-card p-2 rounded text-center">
                      <div className="text-xs">Total Procesados</div>
                      <strong className="text-lg text-benef-text">{result.total}</strong>
                    </div>
                    <div className="border border-green-200 dark:border-green-900/50 bg-green-50 dark:bg-green-900/10 p-2 rounded text-center">
                      <div className="text-xs text-green-700 dark:text-green-400">Exitosos</div>
                      <strong className="text-lg text-green-600 dark:text-green-500">{result.exitosos}</strong>
                    </div>
                    <div className="border border-red-200 dark:border-red-900/50 bg-red-50 dark:bg-red-900/10 p-2 rounded text-center">
                      <div className="text-xs text-red-700 dark:text-red-400">Errores</div>
                      <strong className="text-lg text-red-600 dark:text-red-500">{result.errores}</strong>
                    </div>
                  </div>
                  {result.exitosos > 0 && (
                    <Progress value={(result.exitosos / result.total) * 100} className="mt-3 h-2" />
                  )}
                </AlertDescription>
              </Alert>

              {/* Detalles */}
              {result.detalles.length > 0 && (
                <div className="max-h-60 overflow-y-auto border border-benef-border rounded-lg shadow-sm">
                  <table className="w-full text-sm">
                    <thead className="bg-benef-bg-inset sticky top-0 z-10 shadow-sm border-b border-benef-border">
                      <tr>
                        <th className="px-3 py-2 text-left font-semibold text-benef-text">Fila</th>
                        <th className="px-3 py-2 text-left font-semibold text-benef-text">Identificación</th>
                        <th className="px-3 py-2 text-left font-semibold text-benef-text">Estado</th>
                        <th className="px-3 py-2 text-left font-semibold text-benef-text">Mensaje</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-benef-border bg-benef-bg-card">
                      {result.detalles.map((detalle, index) => (
                        <tr key={index} className="hover:bg-benef-bg-inset/50 transition-colors">
                          <td className="px-3 py-2 text-benef-text font-medium">{detalle.fila}</td>
                          <td className="px-3 py-2 font-mono text-benef-text-muted">{detalle.identificacion}</td>
                          <td className="px-3 py-2">
                            {detalle.status === 'creado' && (
                              <span className="inline-flex items-center gap-1 text-green-600 dark:text-green-500 font-medium">
                                <CheckCircle2 className="h-3.5 w-3.5" />
                                Creado
                              </span>
                            )}
                            {detalle.status === 'omitido' && (
                              <span className="inline-flex items-center gap-1 text-yellow-600 dark:text-yellow-500 font-medium">
                                <AlertCircle className="h-3.5 w-3.5" />
                                Omitido
                              </span>
                            )}
                            {detalle.status === 'error' && (
                              <span className="inline-flex items-center gap-1 text-red-600 dark:text-red-500 font-medium">
                                <XCircle className="h-3.5 w-3.5" />
                                Error
                              </span>
                            )}
                          </td>
                          <td className="px-3 py-2 text-xs text-benef-text-secondary">{detalle.mensaje}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* Instrucciones */}
          <Alert className="bg-blue-50/50 dark:bg-blue-950/20 border-blue-200 dark:border-blue-900/50">
            <AlertCircle className="h-4 w-4 text-blue-600 dark:text-blue-400" />
            <AlertDescription className="text-blue-800 dark:text-blue-300">
              <strong className="text-blue-900 dark:text-blue-200">Instrucciones y recomendaciones:</strong>
              <ul className="list-disc list-inside text-sm mt-2 space-y-1">
                <li>La plantilla incluye <strong>3 hojas</strong>: <em>Beneficiarios</em> (datos), <em>Instrucciones</em> y <em>Tipos_Validos</em> (referencia)</li>
                <li>El archivo debe ser menor a <strong>5 MB</strong> y en formato Excel (.xlsx, .xls)</li>
                <li>No modificar los nombres de las columnas de la hoja <em>Beneficiarios</em></li>
                <li>Consulte la hoja <em>Tipos_Validos</em> para ver los <strong>15 tipos de beneficiario</strong> disponibles</li>
                <li>Pase el cursor sobre los encabezados de la plantilla para ver los <strong>valores permitidos</strong> en cada columna</li>
                <li>Registros con el mismo número de identificación serán omitidos (ya existen en el sistema)</li>
                <li>Guarde una copia de seguridad antes de realizar cargas masivas de información</li>
              </ul>
            </AlertDescription>
          </Alert>
        </div>
      </DialogContent>
    </Dialog>
  )
}
