/**
 * Modal para importar Registros Presupuestales desde Excel
 */
import React, { useState } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Upload, Download, FileSpreadsheet, CheckCircle2, XCircle, AlertCircle, Loader2 } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { useImportarRPExcel, useDescargarPlantillaRP } from '../hooks/useImportarRP'

interface ImportarRPModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
  vigenciaActual: number
}

interface DetalleImportacion {
  fila: number
  estado: 'exitoso' | 'error' | 'omitido'
  mensaje: string
  numero_rp?: string
}

interface ResultadosImportacion {
  total: number
  exitosos: number
  errores: number
  omitidos: number
  detalles: DetalleImportacion[]
}

export const ImportarRPModal: React.FC<ImportarRPModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  vigenciaActual,
}) => {
  const [archivo, setArchivo] = useState<File | null>(null)
  const [vigenciaFiscal] = useState<number>(vigenciaActual)
  const [resultados, setResultados] = useState<ResultadosImportacion | null>(null)
  
  const importarMutation = useImportarRPExcel()
  const descargarPlantilla = useDescargarPlantillaRP()

  const handleArchivoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      setArchivo(file)
      setResultados(null) // Limpiar resultados previos
    }
  }

  const handleDescargarPlantilla = () => {
    descargarPlantilla.mutate({ vigenciaFiscal })
  }

  const handleImportar = async () => {
    if (!archivo) return

    const formData = new FormData()
    formData.append('file', archivo)
    formData.append('vigencia_fiscal', vigenciaFiscal.toString())

    importarMutation.mutate(
      { formData },
      {
        onSuccess: (data) => {
          setResultados(data)
          // No llamar onSuccess aquí para permitir que el usuario vea los resultados
          // El refresh se hará al cerrar el modal
        },
      }
    )
  }

  const handleCerrar = () => {
    // Si hubo importaciones exitosas, recargar la página al cerrar
    const huboCambios = resultados && resultados.exitosos > 0
    
    setArchivo(null)
    setResultados(null)
    importarMutation.reset()
    onClose()
    
    // Recargar la página para reflejar los cambios
    if (huboCambios) {
      window.location.reload()
    }
  }

  const getEstadoIcon = (estado: string) => {
    switch (estado) {
      case 'exitoso':
        return <CheckCircle2 className="h-4 w-4 text-green-600" />
      case 'error':
        return <XCircle className="h-4 w-4 text-red-600" />
      case 'omitido':
        return <AlertCircle className="h-4 w-4 text-yellow-600" />
      default:
        return null
    }
  }

  const getEstadoBadge = (estado: string) => {
    switch (estado) {
      case 'exitoso':
        return <Badge className="bg-green-100 text-green-800 hover:bg-green-100 dark:bg-green-900/30 dark:text-green-300 transition-colors">Exitoso</Badge>
      case 'error':
        return <Badge variant="destructive">Error</Badge>
      case 'omitido':
        return <Badge className="bg-yellow-100 text-yellow-800 hover:bg-yellow-100 dark:bg-yellow-900/30 dark:text-yellow-300 transition-colors">Omitido</Badge>
      default:
        return null
    }
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleCerrar}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <FileSpreadsheet className="h-5 w-5 text-green-600 dark:text-green-400" />
            Importar Registros Presupuestales desde Excel
          </DialogTitle>
          <DialogDescription>
            Importe masivamente RPs desde un archivo Excel. Los RPs se crearán en estado BORRADOR para su revisión.
          </DialogDescription>
        </DialogHeader>

        {!resultados ? (
          // Formulario de carga
          <div className="space-y-6 py-4">
            {/* Botón descargar plantilla */}
            <Alert>
              <Download className="h-4 w-4" />
              <AlertTitle>Primero descargue la plantilla</AlertTitle>
              <AlertDescription className="flex items-center justify-between mt-2">
                <span className="text-sm">
                  La plantilla incluye instrucciones, ejemplos y validaciones para facilitar el llenado.
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleDescargarPlantilla}
                  disabled={descargarPlantilla.isPending}
                >
                  {descargarPlantilla.isPending ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Descargando...
                    </>
                  ) : (
                    <>
                      <Download className="mr-2 h-4 w-4" />
                      Descargar Plantilla
                    </>
                  )}
                </Button>
              </AlertDescription>
            </Alert>

            {/* Información sobre tipos no contractuales */}
            <Alert className="bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800">
              <FileSpreadsheet className="h-4 w-4 text-green-600 dark:text-green-400" />
              <AlertTitle className="text-green-900 dark:text-green-100">Soporte para Gastos No Contractuales</AlertTitle>
              <AlertDescription>
                <div className="mt-2 space-y-2 text-sm text-green-800 dark:text-green-200">
                  <p>La importación ahora soporta gastos no contractuales como:</p>
                  <ul className="list-disc list-inside ml-2">
                    <li><strong>Nómina y Seguridad Social:</strong> Solo requieren CDP, objeto y valor</li>
                    <li><strong>Servicios Públicos:</strong> Gastos de energía, agua, teléfono, etc.</li>
                    <li><strong>Viáticos y Gastos Generales:</strong> Gastos administrativos recurrentes</li>
                    <li><strong>Transferencias y Sentencias:</strong> Obligaciones legales</li>
                  </ul>
                  <p className="mt-2 text-xs">
                    Para estos tipos, los campos contractuales (modalidad selección, fechas contrato) son opcionales.
                  </p>
                </div>
              </AlertDescription>
            </Alert>

            {/* Selector de vigencia */}
            <div className="space-y-2">
              <Label htmlFor="vigencia">Vigencia Fiscal</Label>
              <Input
                id="vigencia"
                type="number"
                value={vigenciaFiscal}
                disabled
                className="w-40 bg-muted"
              />
              <p className="text-sm text-muted-foreground">
                La importación se realizará en la vigencia fiscal actual ({vigenciaFiscal}). Los CDPs deben pertenecer a esta vigencia.
              </p>
            </div>

            {/* Selector de archivo */}
            <div className="space-y-2">
              <Label htmlFor="archivo">Archivo Excel</Label>
              <div className="flex items-center gap-2">
                <Input
                  id="archivo"
                  type="file"
                  accept=".xlsx,.xls"
                  onChange={handleArchivoChange}
                  disabled={importarMutation.isPending}
                />
                {archivo && (
                  <Badge variant="outline" className="flex items-center gap-1">
                    <FileSpreadsheet className="h-3 w-3" />
                    {archivo.name}
                  </Badge>
                )}
              </div>
              <p className="text-sm text-muted-foreground">
                Formatos permitidos: .xlsx, .xls
              </p>
            </div>

            {/* Error de importación */}
            {importarMutation.isError && (
              <Alert variant="destructive">
                <XCircle className="h-4 w-4" />
                <AlertTitle>Error al importar</AlertTitle>
                <AlertDescription className="whitespace-pre-wrap">
                  {(() => {
                    const error = importarMutation.error as {
                      response?: { data?: { mensaje?: string; error?: string; detail?: string } }
                      message?: string
                    } | null
                    // Primero intentar extraer el mensaje detallado del backend
                    if (error?.response?.data?.mensaje) {
                      return error.response.data.mensaje
                    } else if (error?.response?.data?.error) {
                      return error.response.data.error
                    } else if (error?.response?.data?.detail) {
                      return error.response.data.detail
                    } else if (error instanceof Error) {
                      return error.message
                    }
                    return 'Ocurrió un error al importar el archivo'
                  })()}
                </AlertDescription>
              </Alert>
            )}
          </div>
        ) : (
          // Resultados de la importación
          <div className="space-y-4 py-4">
            {/* Resumen */}
            <div className="grid grid-cols-4 gap-4">
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium text-muted-foreground">
                    Total
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-2xl font-bold">{resultados.total}</p>
                </CardContent>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium text-green-600">
                    Exitosos
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-2xl font-bold text-green-600">{resultados.exitosos}</p>
                </CardContent>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium text-red-600">
                    Errores
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-2xl font-bold text-red-600">{resultados.errores}</p>
                </CardContent>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium text-yellow-600">
                    Omitidos
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-2xl font-bold text-yellow-600">{resultados.omitidos}</p>
                </CardContent>
              </Card>
            </div>

            {/* Tabla de detalles */}
            <div className="border rounded-lg">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="w-20">Fila</TableHead>
                    <TableHead className="w-32">Estado</TableHead>
                    <TableHead className="w-40">Número RP</TableHead>
                    <TableHead>Mensaje</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {resultados.detalles && resultados.detalles.length > 0 ? (
                    resultados.detalles.map((detalle, idx) => (
                      <TableRow key={idx}>
                        <TableCell className="font-mono text-sm">{detalle.fila}</TableCell>
                        <TableCell>
                          <div className="flex items-center gap-2">
                            {getEstadoIcon(detalle.estado)}
                            {getEstadoBadge(detalle.estado)}
                          </div>
                        </TableCell>
                        <TableCell className="font-mono text-sm">
                          {detalle.numero_rp || '-'}
                        </TableCell>
                        <TableCell className="text-sm">{detalle.mensaje}</TableCell>
                      </TableRow>
                    ))
                  ) : (
                    <TableRow>
                      <TableCell colSpan={4} className="text-center text-muted-foreground">
                        No hay detalles para mostrar
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </div>

            {/* Mensaje de éxito */}
            {resultados.exitosos > 0 && (
              <Alert>
                <CheckCircle2 className="h-4 w-4" />
                <AlertTitle>Importación completada</AlertTitle>
                <AlertDescription>
                  Se importaron exitosamente {resultados.exitosos} RP(s). 
                  Recuerde que están en estado <strong>BORRADOR</strong> y deben ser expedidos manualmente.
                </AlertDescription>
              </Alert>
            )}
          </div>
        )}

        <DialogFooter>
          {!resultados ? (
            <>
              <Button variant="outline" onClick={handleCerrar} disabled={importarMutation.isPending}>
                Cancelar
              </Button>
              <Button
                onClick={handleImportar}
                disabled={!archivo || importarMutation.isPending}
                className="bg-green-600 hover:bg-green-700 dark:bg-green-700 dark:hover:bg-green-600 transition-colors"
              >
                {importarMutation.isPending ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Importando...
                  </>
                ) : (
                  <>
                    <Upload className="mr-2 h-4 w-4" />
                    Importar
                  </>
                )}
              </Button>
            </>
          ) : (
            <Button onClick={handleCerrar} className="bg-green-600 hover:bg-green-700 dark:bg-green-700 dark:hover:bg-green-600 transition-colors">
              Cerrar
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
