import React, { useState, memo } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Upload, Download, AlertCircle, CheckCircle2, FileText } from 'lucide-react'
import { cdpCrudService } from '../services/cdp.crud.service'
import { getModuleColors } from '@/lib/module-colors'
import { cn } from '@/lib/theme'
import { logger } from '@/utils/logger'

interface ImportarCDPModalProps {
  isOpen: boolean
  onClose: () => void
  onImportSuccess: () => void
}

const ImportarCDPModal: React.FC<ImportarCDPModalProps> = ({
  isOpen,
  onClose,
  onImportSuccess,
}) => {
  const moduleColors = getModuleColors('presupuestal')
  const [archivo, setArchivo] = useState<File | null>(null)
  const [importando, setImportando] = useState(false)
  const [resultado, setResultado] = useState<{
    tipo: 'success' | 'error' | 'warning' | null
    mensaje: string
    detalles?: string[]
  }>({
    tipo: null,
    mensaje: '',
  })

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      // Validar que sea CSV o Excel
      const extensionValida = file.name.endsWith('.csv') || 
                              file.name.endsWith('.xlsx') || 
                              file.name.endsWith('.xls')
      
      if (!extensionValida) {
        setResultado({
          tipo: 'error',
          mensaje: 'El archivo debe ser formato CSV (.csv) o Excel (.xlsx, .xls)',
        })
        return
      }
      setArchivo(file)
      setResultado({ tipo: null, mensaje: '' })
    }
  }

  const handleImportar = async () => {
    if (!archivo) {
      setResultado({
        tipo: 'error',
        mensaje: 'Debe seleccionar un archivo CSV',
      })
      return
    }

    setImportando(true)
    setResultado({ tipo: null, mensaje: '' })

    try {
      const formData = new FormData()
      formData.append('archivo', archivo)

      const response = await cdpCrudService.importarCDPs(formData)

      setResultado({
        tipo: 'success',
        mensaje: response.mensaje || 'CDPs importados exitosamente',
        detalles: response.detalles,
      })

      // Esperar 2 segundos para que el usuario vea el mensaje
      setTimeout(() => {
        onImportSuccess()
        handleCerrar()
      }, 2000)
    } catch (error: unknown) {
      const err = error as { response?: { data?: { error?: string; detalles?: string[] } } }
      logger.error('Error al importar CDPs:', error)
      setResultado({
        tipo: 'error',
        mensaje: err.response?.data?.error || 'Error al importar CDPs',
        detalles: err.response?.data?.detalles,
      })
    } finally {
      setImportando(false)
    }
  }

  const handleDescargarPlantilla = async () => {
    try {
      const response = await cdpCrudService.descargarPlantillaImportacion()
      
      // Crear blob y descargar
      const blob = new Blob([response], { 
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' 
      })
      const link = document.createElement('a')
      const url = URL.createObjectURL(blob)
      
      link.setAttribute('href', url)
      link.setAttribute('download', 'plantilla_importacion_cdps.xlsx')
      link.style.visibility = 'hidden'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      
      setResultado({
        tipo: 'success',
        mensaje: 'Plantilla Excel descargada exitosamente',
      })
    } catch (error: unknown) {
      logger.error('Error al descargar plantilla:', error)
      const err = error as { response?: { status?: number; data?: { error?: string } }; message?: string; config?: { url?: string } }
      const detalleError = err.response?.status 
        ? `Error ${err.response.status}: ${err.response.data?.error || err.message || 'Error desconocido'}`
        : `Error: ${err.message || 'No se pudo conectar con el servidor'}`
      logger.debug('URL solicitada:', err.config?.url)
      logger.debug('Detalles del error:', detalleError)
      setResultado({
        tipo: 'error',
        mensaje: 'Error al descargar la plantilla: ' + detalleError,
      })
    }
  }

  const handleCerrar = () => {
    setArchivo(null)
    setResultado({ tipo: null, mensaje: '' })
    onClose()
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleCerrar}>
      <DialogContent className="sm:max-w-[600px] bg-pres-bg-card border-pres-border transition-colors">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 pres-title text-pres-text transition-colors">
            <div className={cn('p-1.5 rounded-md', moduleColors.iconBg)}>
              <Upload className={cn('h-5 w-5', moduleColors.icon)} />
            </div>
            Importar CDPs desde Excel/CSV
          </DialogTitle>
          <DialogDescription className="pres-description text-pres-text-secondary transition-colors">
            Carga un archivo Excel o CSV con los datos de los CDPs a importar. Útil para migrar datos o cargar información masiva.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Instrucciones */}
          <Alert className="bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-700/50 transition-colors">
            <FileText className="h-4 w-4 text-blue-600 dark:text-blue-400" />
            <AlertDescription className="text-xs">
              <p className="pres-subtitle text-blue-900 dark:text-blue-100 mb-1 transition-colors">Instrucciones:</p>
              <ol className="list-decimal list-inside space-y-0.5 text-xs text-blue-800 dark:text-blue-200 transition-colors">
                <li>Descarga la plantilla Excel haciendo clic en el botón de abajo</li>
                <li>Abre el archivo y revisa las notas en los encabezados (pasa el mouse sobre ellos)</li>
                <li>Completa los datos de los CDPs siguiendo los ejemplos</li>
                <li>Guarda el archivo en formato Excel (.xlsx) o CSV (.csv)</li>
                <li>Sube el archivo completado usando el selector de archivos</li>
                <li>Haz clic en "Importar" para procesar los datos</li>
              </ol>
            </AlertDescription>
          </Alert>

          {/* Botón descargar plantilla */}
          <div>
            <Button
              type="button"
              variant="outline"
              onClick={handleDescargarPlantilla}
              className="w-full bg-pres-bg-card border-pres-border hover:bg-pres-bg-inset hover:border-pres-border-subtle text-pres-text transition-all"
            >
              <Download className="h-4 w-4 mr-2" />
              Descargar Plantilla Excel
            </Button>
          </div>

          {/* Selector de archivo */}
          <div className="space-y-2">
            <label className="pres-subtitle text-pres-text-secondary transition-colors">Archivo Excel o CSV</label>
            <Input
              type="file"
              accept=".csv,.xlsx,.xls"
              onChange={handleFileChange}
              disabled={importando}
              className="cursor-pointer bg-pres-bg-card border-pres-border hover:border-pres-border-subtle focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 text-pres-text transition-all"
            />
            {archivo && (
              <p className="text-xs text-pres-text-secondary transition-colors">
                Archivo seleccionado: <span className="pres-code text-blue-600 dark:text-blue-400">{archivo.name}</span>
              </p>
            )}
          </div>

          {/* Mensajes de resultado */}
          {resultado.tipo && (
            <Alert
              variant={resultado.tipo === 'error' ? 'destructive' : 'default'}
              className={cn(
                'border-2 transition-colors',
                resultado.tipo === 'success'
                  ? 'border-green-500 dark:border-green-600 bg-green-50 dark:bg-green-900/20 text-green-900 dark:text-green-100'
                  : resultado.tipo === 'warning'
                  ? 'border-yellow-500 dark:border-yellow-600 bg-yellow-50 dark:bg-yellow-900/20 text-yellow-900 dark:text-yellow-100'
                  : 'border-red-500 dark:border-red-600 bg-red-50 dark:bg-red-900/20 text-red-900 dark:text-red-100'
              )}
            >
              {resultado.tipo === 'success' && <CheckCircle2 className="h-4 w-4 text-green-600 dark:text-green-400" />}
              {resultado.tipo === 'error' && <AlertCircle className="h-4 w-4 text-red-600 dark:text-red-400" />}
              {resultado.tipo === 'warning' && <AlertCircle className="h-4 w-4 text-yellow-600 dark:text-yellow-400" />}
              <AlertDescription>
                <p className="pres-subtitle">{resultado.mensaje}</p>
                {resultado.detalles && resultado.detalles.length > 0 && (
                  <ul className="list-disc list-inside mt-2 text-xs space-y-0.5">
                    {resultado.detalles.map((detalle, index) => (
                      <li key={index}>{detalle}</li>
                    ))}
                  </ul>
                )}
              </AlertDescription>
            </Alert>
          )}
        </div>

        <DialogFooter>
          <Button
            type="button"
            variant="outline"
            onClick={handleCerrar}
            disabled={importando}
            className="bg-pres-bg-card border-pres-border hover:bg-pres-bg-inset text-pres-text transition-all"
          >
            Cancelar
          </Button>
          <Button
            type="button"
            onClick={handleImportar}
            disabled={!archivo || importando}
            className={cn(
              'shadow-md transition-all',
              moduleColors.icon,
              'bg-blue-600 hover:bg-blue-700 dark:bg-blue-600 dark:hover:bg-blue-700 text-white',
              'disabled:opacity-50 disabled:cursor-not-allowed'
            )}
          >
            {importando ? (
              <>
                <Upload className="h-4 w-4 mr-2 animate-pulse" />
                Importando...
              </>
            ) : (
              <>
                <Upload className="h-4 w-4 mr-2" />
                Importar CDPs
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

export default memo(ImportarCDPModal)
