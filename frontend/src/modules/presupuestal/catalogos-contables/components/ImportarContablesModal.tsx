/**
 * Modal para Importar Catálogos Contables desde CSV
 */
import React, { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import {
  Loader2,
  Upload,
  FileText,
  CheckCircle2,
  AlertCircle,
  Info,
} from 'lucide-react'
import { catalogosContablesService } from '../services/catalogosContablesService'
import type {
  TipoEntidadContable,
  ModoImportacionContable,
  ResultadoImportacionContable,
} from '../types/catalogoContable.types'

interface ImportarContablesModalProps {
  isOpen: boolean
  onClose: () => void
  tipoEntidad: TipoEntidadContable
  onSuccess?: () => void
}

export const ImportarContablesModal: React.FC<ImportarContablesModalProps> = ({
  isOpen,
  onClose,
  tipoEntidad,
  onSuccess,
}) => {
  const [archivo, setArchivo] = useState<File | null>(null)
  const [modo, setModo] = useState<ModoImportacionContable>('AGREGAR_NUEVOS')
  const [isLoading, setIsLoading] = useState(false)
  const [resultado, setResultado] = useState<ResultadoImportacionContable | null>(null)
  const [error, setError] = useState<string | null>(null)

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setArchivo(acceptedFiles[0])
      setResultado(null)
      setError(null)
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'text/csv': ['.csv'],
    },
    maxFiles: 1,
    disabled: isLoading,
  })

  const handleImportar = async () => {
    if (!archivo) {
      setError('Debe seleccionar un archivo CSV')
      return
    }

    setIsLoading(true)
    setError(null)
    setResultado(null)

    try {
      const resultado = await catalogosContablesService.importar({
        tipo_entidad: tipoEntidad,
        modo,
        archivo_csv: archivo,
        validar_solo: false,
      })

      setResultado(resultado)

      if (resultado.errores === 0 && onSuccess) {
        setTimeout(() => {
          onSuccess()
          handleClose()
        }, 2000)
      }
    } catch (err: unknown) {
      const error = err as { response?: { data?: { error?: string } } }
      setError(error.response?.data?.error || 'Error al importar catálogo')
    } finally {
      setIsLoading(false)
    }
  }

  const handleClose = () => {
    setArchivo(null)
    setModo('AGREGAR_NUEVOS')
    setResultado(null)
    setError(null)
    onClose()
  }

  const getNombreTipoEntidad = (tipo: TipoEntidadContable) => {
    return tipo === 'PUBLICA' ? 'Entidades Públicas' : 'Empresas EICE'
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Importar Catálogo Contable</DialogTitle>
          <DialogDescription>
            Importar catálogo contable para {getNombreTipoEntidad(tipoEntidad)}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6 py-4">
          {/* Dropzone */}
          <div>
            <Label>Archivo CSV</Label>
            <div
              {...getRootProps()}
              className={`
                mt-2 border-2 border-dashed rounded-lg p-8 text-center cursor-pointer
                transition-colors
                ${isDragActive ? 'border-blue-500 bg-blue-50' : 'border-gray-300 hover:border-gray-400'}
                ${isLoading ? 'opacity-50 cursor-not-allowed' : ''}
              `}
            >
              <input {...getInputProps()} />
              <div className="flex flex-col items-center gap-2">
                {archivo ? (
                  <>
                    <FileText className="h-12 w-12 text-blue-600" />
                    <p className="text-sm font-medium">{archivo.name}</p>
                    <p className="text-xs text-gray-500">
                      {(archivo.size / 1024).toFixed(2)} KB
                    </p>
                  </>
                ) : (
                  <>
                    <Upload className="h-12 w-12 text-gray-400" />
                    <p className="text-sm text-gray-600">
                      Arrastra un archivo CSV o haz clic para seleccionar
                    </p>
                    <p className="text-xs text-gray-500">
                      Formato: CÓDIGO, DENOMINACIÓN
                    </p>
                  </>
                )}
              </div>
            </div>
          </div>

          {/* Modo de Importación */}
          <div>
            <Label>Modo de Importación</Label>
            <RadioGroup
              value={modo}
              onValueChange={(value) => setModo(value as ModoImportacionContable)}
              className="mt-2 space-y-3"
            >
              <div className="flex items-start space-x-3 border rounded-lg p-4">
                <RadioGroupItem value="AGREGAR_NUEVOS" id="agregar-nuevos" />
                <div className="flex-1">
                  <Label
                    htmlFor="agregar-nuevos"
                    className="font-medium cursor-pointer"
                  >
                    Agregar solo nuevas
                  </Label>
                  <p className="text-sm text-gray-500 mt-1">
                    Solo crea cuentas que NO existen. Omite las que ya están en el sistema.
                  </p>
                </div>
              </div>

              <div className="flex items-start space-x-3 border rounded-lg p-4">
                <RadioGroupItem value="AGREGAR" id="agregar" />
                <div className="flex-1">
                  <Label htmlFor="agregar" className="font-medium cursor-pointer">
                    Agregar y actualizar
                  </Label>
                  <p className="text-sm text-gray-500 mt-1">
                    Actualiza cuentas existentes y agrega las nuevas.
                  </p>
                </div>
              </div>
            </RadioGroup>
          </div>

          {/* Info */}
          <Alert>
            <Info className="h-4 w-4" />
            <AlertTitle>Información</AlertTitle>
            <AlertDescription className="text-sm">
              <ul className="list-disc list-inside space-y-1 mt-2">
                <li>El archivo CSV debe tener las columnas: CÓDIGO, DENOMINACIÓN</li>
                <li>Los campos clase, nivel y naturaleza se calculan automáticamente</li>
                <li>Tamaño máximo: 10 MB</li>
              </ul>
            </AlertDescription>
          </Alert>

          {/* Resultado */}
          {resultado && (
            <Alert variant={resultado.errores === 0 ? 'default' : 'destructive'}>
              {resultado.errores === 0 ? (
                <CheckCircle2 className="h-4 w-4" />
              ) : (
                <AlertCircle className="h-4 w-4" />
              )}
              <AlertTitle>
                {resultado.errores === 0 ? 'Importación Exitosa' : 'Importación con Errores'}
              </AlertTitle>
              <AlertDescription>
                <div className="mt-2 space-y-1 text-sm">
                  <p className="font-medium">{resultado.mensaje}</p>
                  <div className="grid grid-cols-3 gap-2 mt-2">
                    <div>
                      <span className="text-gray-600">Creados:</span>{' '}
                      <span className="font-semibold text-green-600">
                        {resultado.exitosos}
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-600">Omitidos:</span>{' '}
                      <span className="font-semibold">{resultado.omitidos}</span>
                    </div>
                    <div>
                      <span className="text-gray-600">Errores:</span>{' '}
                      <span className="font-semibold text-red-600">
                        {resultado.errores}
                      </span>
                    </div>
                  </div>
                </div>
              </AlertDescription>
            </Alert>
          )}

          {/* Error */}
          {error && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertTitle>Error</AlertTitle>
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={handleClose} disabled={isLoading}>
            Cancelar
          </Button>
          <Button onClick={handleImportar} disabled={!archivo || isLoading}>
            {isLoading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Importando...
              </>
            ) : (
              'Importar'
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
