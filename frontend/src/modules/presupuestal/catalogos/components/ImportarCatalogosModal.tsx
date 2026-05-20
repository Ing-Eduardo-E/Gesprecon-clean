/**
 * Modal para Importar Catálogos desde CSV
 * Soporta 3 modos: REEMPLAZAR, AGREGAR, AGREGAR_NUEVOS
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
import { Checkbox } from '@/components/ui/checkbox'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import {
  Loader2,
  Upload,
  FileText,
  CheckCircle2,
  AlertCircle,
  Info,
} from 'lucide-react'
import { useImportarCatalogo } from '../hooks/useCatalogosMaestros'
import type { TipoCatalogo } from '../types/catalogos.types'
import type { ResultadoImportacion } from '../services/catalogosMaestrosService'
import { logger } from '@/utils/logger'

interface ImportarCatalogosModalProps {
  isOpen: boolean
  onClose: () => void
  tipoCatalogo: TipoCatalogo
}

type ModoImportacion = 'AGREGAR' | 'AGREGAR_NUEVOS'

export const ImportarCatalogosModal: React.FC<ImportarCatalogosModalProps> = ({
  isOpen,
  onClose,
  tipoCatalogo,
}) => {
  const [archivo, setArchivo] = useState<File | null>(null)
  const [modo, setModo] = useState<ModoImportacion>('AGREGAR_NUEVOS')
  const [validarSolo, setValidarSolo] = useState(false)
  const [resultado, setResultado] = useState<ResultadoImportacion | null>(null)

  const importarMutation = useImportarCatalogo()

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setArchivo(acceptedFiles[0])
      setResultado(null) // Limpiar resultado anterior
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'text/csv': ['.csv'],
    },
    maxFiles: 1,
  })

  const handleImportar = async () => {
    if (!archivo) return

    try {
      const resultado = await importarMutation.mutateAsync({
        tipo_catalogo: tipoCatalogo,
        modo,
        archivo_csv: archivo,
        validar_solo: validarSolo,
      })

      setResultado(resultado)

      // Si no es validación y fue exitoso, cerrar después de 3 segundos
      if (!validarSolo && resultado.errores === 0) {
        setTimeout(() => {
          handleClose()
        }, 3000)
      }
    } catch (error) {
      logger.error('Error en importación:', error)
    }
  }

  const handleClose = () => {
    setArchivo(null)
    setModo('AGREGAR_NUEVOS')
    setValidarSolo(false)
    setResultado(null)
    onClose()
  }

  const isLoading = importarMutation.isPending

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="sm:max-w-[600px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center space-x-2">
            <div className="w-8 h-8 rounded-full bg-blue-500/20 flex items-center justify-center">
              <Upload className="w-4 h-4 text-blue-400" />
            </div>
            <span>Importar Catálogo desde CSV</span>
          </DialogTitle>
          <DialogDescription>
            Carga un archivo CSV para importar rubros al catálogo
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Información */}
          <Alert>
            <Info className="h-4 w-4" />
            <AlertTitle>Formato CSV requerido</AlertTitle>
            <AlertDescription className="text-xs mt-1">
              El archivo debe tener las columnas: <code>codigo_completo,nombre_cuenta,nivel,tipo</code>
            </AlertDescription>
          </Alert>

          {/* Dropzone */}
          {!resultado && (
            <div>
              <Label>Archivo CSV</Label>
              <div
                {...getRootProps()}
                className={`mt-2 border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
                  isDragActive
                    ? 'border-blue-500 bg-blue-50'
                    : archivo
                    ? 'border-green-500 bg-green-50'
                    : 'border-slate-300 hover:border-slate-400'
                }`}
              >
                <input {...getInputProps()} />
                {archivo ? (
                  <div className="flex items-center justify-center space-x-3">
                    <FileText className="w-8 h-8 text-green-600" />
                    <div className="text-left">
                      <p className="font-semibold text-green-800">{archivo.name}</p>
                      <p className="text-xs text-green-600">
                        {(archivo.size / 1024).toFixed(2)} KB
                      </p>
                    </div>
                  </div>
                ) : (
                  <div>
                    <Upload className="w-12 h-12 mx-auto text-slate-400 mb-3" />
                    <p className="text-sm font-semibold text-slate-700">
                      Arrastra un archivo CSV aquí
                    </p>
                    <p className="text-xs text-slate-500 mt-1">
                      o haz clic para seleccionar
                    </p>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Modo de importación */}
          {!resultado && (
            <div className="space-y-3">
              <Label>Modo de Importación</Label>
              <RadioGroup value={modo} onValueChange={(v) => setModo(v as ModoImportacion)}>
                <div className="flex items-start space-x-2 p-3 rounded-lg border border-slate-200 hover:bg-slate-50">
                  <RadioGroupItem value="AGREGAR_NUEVOS" id="agregar_nuevos" />
                  <Label htmlFor="agregar_nuevos" className="cursor-pointer flex-1">
                    <p className="font-semibold text-sm">Agregar Solo Nuevos (Recomendado)</p>
                    <p className="text-xs text-slate-500 mt-1">
                      Compara códigos e importa solo los que NO existen en la base de datos
                    </p>
                  </Label>
                </div>

                <div className="flex items-start space-x-2 p-3 rounded-lg border border-slate-200 hover:bg-slate-50">
                  <RadioGroupItem value="AGREGAR" id="agregar" />
                  <Label htmlFor="agregar" className="cursor-pointer flex-1">
                    <p className="font-semibold text-sm">Agregar o Actualizar</p>
                    <p className="text-xs text-slate-500 mt-1">
                      Actualiza rubros existentes y agrega los nuevos
                    </p>
                  </Label>
                </div>
              </RadioGroup>
              
              {/* Nota sobre eliminación */}
              <Alert className="bg-blue-50 border-blue-200">
                <Info className="h-4 w-4 text-blue-600" />
                <AlertDescription className="text-xs text-blue-800">
                  <strong>¿Desea empezar de cero?</strong> Elimine los rubros existentes manualmente 
                  y luego importe la nueva plantilla. Los IDs comenzarán desde 1.
                </AlertDescription>
              </Alert>
            </div>
          )}

          {/* Validar solo */}
          {!resultado && (
            <div className="flex items-center space-x-2">
              <Checkbox
                id="validar"
                checked={validarSolo}
                onCheckedChange={(checked) => setValidarSolo(checked as boolean)}
              />
              <Label htmlFor="validar" className="cursor-pointer">
                <p className="text-sm">Validar solo (no guardar)</p>
                <p className="text-xs text-slate-500">
                  Revisa el archivo sin hacer cambios en la base de datos
                </p>
              </Label>
            </div>
          )}

          {/* Resultado */}
          {resultado && (
            <Alert className={resultado.errores === 0 ? 'border-green-500' : 'border-orange-500'}>
              {resultado.errores === 0 ? (
                <CheckCircle2 className="h-4 w-4 text-green-600" />
              ) : (
                <AlertCircle className="h-4 w-4 text-orange-600" />
              )}
              <AlertTitle>
                {resultado.validacion_solo ? 'Validación Completada' : 'Importación Completada'}
              </AlertTitle>
              <AlertDescription>
                <div className="mt-2 space-y-1 text-sm">
                  <p>
                    ✅ <strong>{resultado.exitosos}</strong> {resultado.validacion_solo ? 'válidos' : 'agregados'}
                  </p>
                  <p>
                    ⚠️ <strong>{resultado.omitidos}</strong> omitidos (ya existían)
                  </p>
                  <p>
                    ❌ <strong>{resultado.errores}</strong> con errores
                  </p>
                </div>

                {resultado.detalles_errores && resultado.detalles_errores.length > 0 && (
                  <div className="mt-3 p-2 bg-slate-100 rounded text-xs max-h-40 overflow-y-auto">
                    <p className="font-semibold mb-1">Errores encontrados:</p>
                    {resultado.detalles_errores.map((err, idx) => (
                      <p key={idx} className="text-red-700">
                        Fila {err.fila} ({err.codigo}): {err.error}
                      </p>
                    ))}
                  </div>
                )}
              </AlertDescription>
            </Alert>
          )}
        </div>

        <DialogFooter>
          {resultado ? (
            <Button onClick={handleClose}>Cerrar</Button>
          ) : (
            <>
              <Button variant="outline" onClick={handleClose} disabled={isLoading}>
                Cancelar
              </Button>
              <Button
                onClick={handleImportar}
                disabled={!archivo || isLoading}
                className="bg-blue-600 hover:bg-blue-700"
              >
                {isLoading ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Procesando...
                  </>
                ) : (
                  <>{validarSolo ? 'Validar Archivo' : 'Importar Catálogo'}</>
                )}
              </Button>
            </>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

export default ImportarCatalogosModal
