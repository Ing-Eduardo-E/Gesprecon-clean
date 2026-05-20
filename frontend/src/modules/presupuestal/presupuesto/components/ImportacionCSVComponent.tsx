import React from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { 
  Upload, 
  FileText, 
  Download, 
  CheckCircle, 
  AlertTriangle, 
  X,
  Info,
  Settings
} from 'lucide-react'
import type { EstadisticasImportacion } from '@/services/importacionService'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import { useImportacionCSV } from '../hooks/useImportacionCSV'

interface Props {
  tipoPresupuesto: TipoPresupuesto
  onImportacionExitosa?: (estadisticas: EstadisticasImportacion) => void
  className?: string
}

export const ImportacionCSVComponent: React.FC<Props> = ({ 
  tipoPresupuesto, 
  onImportacionExitosa,
  className = '' 
}) => {
  const {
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
    descargarPlantilla
  } = useImportacionCSV(tipoPresupuesto, onImportacionExitosa)

  return (
    <div className={`space-y-2 ${className}`}>
      <Card>
        <CardHeader className="pb-2 pt-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1">
              <Upload className="w-3 h-3 text-primary" />
              <CardTitle className="text-sm">
                Importar {tipoPresupuesto}S desde Excel/CSV
              </CardTitle>
            </div>
            <div className="flex items-center gap-1">
              <Badge variant="outline" className="text-xs px-1 py-0">
                {nombreEmpresa}
              </Badge>
              {esEICE && (
                <Badge variant="secondary" className="text-xs px-1 py-0">
                  EICE - Con centros de costos
                </Badge>
              )}
            </div>
          </div>
        </CardHeader>

        <CardContent className="space-y-2 pt-2">
          
          {/* Información de ayuda */}
          <Alert className="py-2">
            <Info className="h-3 w-3" />
            <AlertDescription className="text-xs">
              <strong>Formato requerido:</strong> Archive CSV con columnas: código, nombre, valor{esEICE ? ', centro_costos' : ''}, descripción.
              Los códigos deben empezar con {tipoPresupuesto === 'INGRESO' ? '1' : '2'} según normativa presupuestal colombiana.
            </AlertDescription>
          </Alert>

          {/* Botones de acción principales */}
          <div className="flex gap-2">
            <Button
              variant="outline"
              onClick={descargarPlantilla}
              className="flex items-center gap-1 h-7 px-2 text-xs"
              data-tutorial="descargar-plantilla"
            >
              <Download className="w-3 h-3" />
              Descargar Plantilla
            </Button>
            
            <Button
              variant="outline"
              onClick={() => setMostrarConfiguracion(!mostrarConfiguracion)}
              className="flex items-center gap-1 h-7 px-2 text-xs"
            >
              <Settings className="w-3 h-3" />
              Configuración
            </Button>
          </div>

          {/* Configuración avanzada */}
          {mostrarConfiguracion && (
            <Card className="bg-blue-50 border-blue-200">
              <CardContent className="p-2 space-y-2">
                <h4 className="text-xs font-medium text-blue-800">Opciones de Importación</h4>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                  <div>
                    <label className="text-xs font-medium text-blue-700 mb-0.5 block">
                      Modo de importación:
                    </label>
                    <Select value={modo} onValueChange={(value: 'solo_nuevos' | 'actualizar' | 'reemplazar') => setModo(value)}>
                      <SelectTrigger className="h-6 text-xs px-2">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="solo_nuevos">Solo crear nuevos rubros</SelectItem>
                        <SelectItem value="actualizar">Actualizar existentes</SelectItem>
                        <SelectItem value="reemplazar">Reemplazar completamente</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="flex items-center space-x-1">
                    <input
                      id="limpiar"
                      type="checkbox"
                      checked={limpiarExistentes}
                      onChange={(e) => setLimpiarExistentes(e.target.checked)}
                      className="w-3 h-3 text-blue-600 rounded"
                    />
                    <label htmlFor="limpiar" className="text-xs text-blue-700">
                      Limpiar rubros existentes antes de importar
                    </label>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Selección de archivo */}
          <div className="border-2 border-dashed border-gray-300 rounded-lg p-2 text-center" data-tutorial="subir-archivo">
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv"
              onChange={seleccionarArchivo}
              className="hidden"
              title="Seleccionar archivo CSV"
              aria-label="Seleccionar archivo CSV para importar"
            />
            
            {!archivo ? (
              <div className="space-y-1">
                <FileText className="w-6 h-6 text-gray-400 mx-auto" />
                <div>
                  <Button
                    variant="outline"
                    onClick={() => fileInputRef.current?.click()}
                    className="text-xs h-6 px-2"
                  >
                    Seleccionar archivo CSV
                  </Button>
                </div>
                <p className="text-xs text-gray-500">
                  O arrastra y suelta tu archivo aquí
                </p>
              </div>
            ) : (
              <div className="space-y-1">
                <div className="flex items-center justify-center gap-1">
                  <FileText className="w-4 h-4 text-green-600" />
                  <span className="text-xs font-medium">{archivo.name}</span>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={reiniciar}
                    className="h-4 w-4 p-0 text-gray-500 hover:text-red-600"
                  >
                    <X className="w-3 h-3" />
                  </Button>
                </div>
                <p className="text-xs text-gray-500">
                  {(archivo.size / 1024).toFixed(1)} KB
                </p>
              </div>
            )}
          </div>

          {/* Preview del archivo */}
          {previewData && (
            <Card className="bg-gray-50" data-tutorial="validar-datos">
              <CardContent className="p-2">
                <h4 className="text-xs font-medium mb-1">Vista previa del archivo:</h4>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs border border-gray-300">
                    <thead>
                      <tr className="bg-gray-200">
                        {previewData.columnas.map((col, index) => (
                          <th key={index} className="border border-gray-300 px-1 py-0.5 text-left">
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {previewData.filas.map((fila, index) => (
                        <tr key={index} className="hover:bg-gray-100">
                          {previewData.columnas.map((col, colIndex) => (
                            <td key={colIndex} className="border border-gray-300 px-1 py-0.5">
                              {fila[col] || '-'}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Barra de progreso */}
          {importando && (
            <div className="space-y-1">
              <div className="flex items-center justify-between text-xs">
                <span>Procesando archivo...</span>
                <span>{progreso}%</span>
              </div>
              <Progress value={progreso} className="h-1" />
            </div>
          )}

          {/* Estadísticas de importación */}
          {estadisticas && (
            <Card className="bg-green-50 border-green-200">
              <CardContent className="p-2">
                <div className="flex items-center gap-1 mb-1">
                  <CheckCircle className="w-3 h-3 text-green-600" />
                  <h4 className="text-xs font-medium text-green-800">Importación Completada</h4>
                </div>
                
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-xs">
                  <div className="text-center">
                    <div className="font-bold text-blue-600">{estadisticas.filas_procesadas}</div>
                    <div className="text-gray-600">Filas procesadas</div>
                  </div>
                  <div className="text-center">
                    <div className="font-bold text-green-600">{estadisticas.rubros_creados}</div>
                    <div className="text-gray-600">Rubros creados</div>
                  </div>
                  <div className="text-center">
                    <div className="font-bold text-orange-600">{estadisticas.padres_creados}</div>
                    <div className="text-gray-600">Padres generados</div>
                  </div>
                  <div className="text-center">
                    <div className="font-bold text-red-600">{estadisticas.errores.length}</div>
                    <div className="text-gray-600">Errores</div>
                  </div>
                </div>

                {estadisticas.errores.length > 0 && (
                  <div className="mt-2 p-1 bg-red-50 border border-red-200 rounded">
                    <div className="flex items-center gap-1 mb-0.5">
                      <AlertTriangle className="w-3 h-3 text-red-600" />
                      <span className="text-xs font-medium text-red-800">Errores encontrados:</span>
                    </div>
                    <div className="text-xs text-red-700 space-y-0.5 max-h-16 overflow-y-auto">
                      {estadisticas.errores.slice(0, 5).map((error, index) => (
                        <div key={index}>• {error}</div>
                      ))}
                      {estadisticas.errores.length > 5 && (
                        <div className="text-gray-600">... y {estadisticas.errores.length - 5} errores más</div>
                      )}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          )}

          {/* Botón de importación */}
          <div className="flex justify-end gap-1">
            {archivo && (
              <Button
                variant="outline"
                onClick={reiniciar}
                disabled={importando}
                className="h-7 px-2 text-xs"
              >
                Cancelar
              </Button>
            )}
            
            <Button
              onClick={ejecutarImportacion}
              disabled={!archivo || importando}
              className="bg-primary hover:bg-primary/90 h-7 px-2 text-xs"
              data-tutorial="importar-btn"
            >
              {importando ? 'Importando...' : `Importar ${tipoPresupuesto}S`}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

export default ImportacionCSVComponent
