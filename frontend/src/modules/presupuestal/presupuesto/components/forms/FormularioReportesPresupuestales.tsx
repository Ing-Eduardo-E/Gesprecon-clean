/**
 * Formulario para generar reportes presupuestales oficiales
 * CUMPLE REGLAS CLAUDE.md: <400 líneas, embebible, con botón cerrar
 * Interfaz web frontend mencionada en MODIFICACIONES_PRESUPUESTALES_SESION_2025-08-19.md
 */

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Checkbox } from '@/components/ui/checkbox'
import { Badge } from '@/components/ui/badge'
import { X, FileDown, Eye, FileText } from 'lucide-react'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import { useReportesPresupuestales } from '../../hooks/useReportesPresupuestales'
import { TipoReporte, FormatoExportacion } from '../../types/reportes.types'
import type { FormularioGenerarReporte } from '../../types/reportes.types'
import {
  obtenerDescripcionTipoReporte,
  obtenerDescripcionFormato,
  obtenerOpcionesMeses
} from '../../utils/reportesValidation'
import ModificacionesIngresos from '../../../modificaciones/components/forms/ModificacionesIngresos'
import ModificacionesGastos from '../../../modificaciones/components/forms/ModificacionesGastos'
import { logger } from '@/utils/logger'

interface FormularioReportesPresupuestalesProps {
  onCerrar: () => void
}

export default function FormularioReportesPresupuestales({
  onCerrar
}: FormularioReportesPresupuestalesProps) {
  const { vigenciaActual } = useVigenciaContext()
  const { user } = useAuth()

  // Extraer la vigencia fiscal (número) del objeto Vigencia
  const vigenciaFiscal = vigenciaActual?.anio ?? 0 // Sin fallback a fecha del sistema

  // Extraer nombre de empresa
  const empresaNombre = user?.empresa?.nombre ?? 'Empresa'

  const {
    form,
    cargando,
    previsualizando,
    datosPreview,
    tipoReporte,
    generarReporte,
    obtenerPreview
  } = useReportesPresupuestales(vigenciaFiscal)

  const opcionesMeses = obtenerOpcionesMeses()

  const handleGenerarReporte = (data: FormularioGenerarReporte) => {
    logger.debug('📝 handleGenerarReporte llamado con:', data)
    generarReporte(data, onCerrar)
  }

  // Log de errores de validación
  const onInvalid = (errors: unknown) => {
    logger.error('❌ Errores de validación del formulario:', errors)
  }

  return (
    <div className="space-y-4 bg-pres-bg min-h-screen p-6">
      {/* Header con botón cerrar */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-gesprecon-fog">Generar Reportes Presupuestales</h2>
          <p className="text-sm text-muted-foreground">
            Sistema independiente para reportes oficiales de modificaciones presupuestales
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={onCerrar}
          className="h-8 w-8 p-0"
        >
          <X className="h-4 w-4" />
        </Button>
      </div>

      <Form {...form}>
        <form onSubmit={form.handleSubmit(handleGenerarReporte, onInvalid)} className="space-y-4">
          {/* Configuración básica */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">Configuración del Reporte</CardTitle>
              <CardDescription className="text-xs">
                Configure los parámetros para generar el reporte oficial
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {/* Tipo de reporte */}
                <FormField
                  control={form.control}
                  name="tipo_reporte"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-xs">Tipo de Reporte</FormLabel>
                      <Select onValueChange={field.onChange} defaultValue={field.value}>
                        <FormControl>
                          <SelectTrigger className="h-8 text-xs">
                            <SelectValue placeholder="Seleccione tipo" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {Object.values(TipoReporte).map((tipo) => (
                            <SelectItem key={tipo} value={tipo} className="text-xs">
                              {tipo === TipoReporte.MODIFICACIONES_INGRESOS && 'Modificaciones Presupuestales de Ingresos'}
                              {tipo === TipoReporte.MODIFICACIONES_GASTOS && 'Modificaciones Presupuestales de Gastos'}
                              {tipo === TipoReporte.EJECUCION_INGRESOS && 'Ejecuciones Presupuestales de Ingresos'}
                              {tipo === TipoReporte.EJECUCION_GASTOS && 'Ejecuciones Presupuestales de Gastos'}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormDescription className="text-xs">
                        {obtenerDescripcionTipoReporte(tipoReporte)}
                      </FormDescription>
                      <FormMessage className="text-xs" />
                    </FormItem>
                  )}
                />

                {/* Vigencia fiscal */}
                <FormField
                  control={form.control}
                  name="vigencia_fiscal"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-xs">Vigencia Fiscal</FormLabel>
                      <FormControl>
                        <Input
                          {...field}
                          type="number"
                          min="2020"
                          max={new Date().getFullYear()}
                          className="h-8 text-xs"
                          onChange={(e) => field.onChange(Number(e.target.value))}
                        />
                      </FormControl>
                      <FormMessage className="text-xs" />
                    </FormItem>
                  )}
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {/* Formato de exportación */}
                <FormField
                  control={form.control}
                  name="formato_exportacion"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-xs">Formato</FormLabel>
                      <Select onValueChange={field.onChange} defaultValue={field.value}>
                        <FormControl>
                          <SelectTrigger className="h-8 text-xs">
                            <SelectValue placeholder="Seleccione formato" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {Object.values(FormatoExportacion).map((formato) => (
                            <SelectItem key={formato} value={formato} className="text-xs">
                              {formato === FormatoExportacion.EXCEL_CONTRALORIA
                                ? 'Excel Presupuestales (.xlsx)'
                                : 'PDF Oficial (.pdf)'
                              }
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormDescription className="text-xs">
                        {obtenerDescripcionFormato(field.value)}
                      </FormDescription>
                      <FormMessage className="text-xs" />
                    </FormItem>
                  )}
                />

                {/* Mes hasta */}
                <FormField
                  control={form.control}
                  name="mes_hasta"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-xs">Incluir hasta el mes</FormLabel>
                      <Select
                        onValueChange={(value) => field.onChange(Number(value))}
                        defaultValue={field.value?.toString()}
                      >
                        <FormControl>
                          <SelectTrigger className="h-8 text-xs">
                            <SelectValue placeholder="Seleccione mes" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {opcionesMeses.map((mes) => (
                            <SelectItem key={mes.value} value={mes.value.toString()} className="text-xs">
                              {mes.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormDescription className="text-xs">
                        Reporte acumulativo hasta el mes seleccionado
                      </FormDescription>
                      <FormMessage className="text-xs" />
                    </FormItem>
                  )}
                />
              </div>
            </CardContent>
          </Card>

          {/* Opciones adicionales */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">Opciones Adicionales</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <FormField
                  control={form.control}
                  name="incluir_detalle"
                  render={({ field }) => (
                    <FormItem className="flex flex-row items-center space-x-2 space-y-0">
                      <FormControl>
                        <Checkbox
                          checked={field.value}
                          onCheckedChange={field.onChange}
                        />
                      </FormControl>
                      <div className="space-y-1 leading-none">
                        <FormLabel className="text-xs">Incluir detalle por rubro</FormLabel>
                        <FormDescription className="text-xs">
                          Incluye información detallada de cada rubro afectado
                        </FormDescription>
                      </div>
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="incluir_acumulado"
                  render={({ field }) => (
                    <FormItem className="flex flex-row items-center space-x-2 space-y-0">
                      <FormControl>
                        <Checkbox
                          checked={field.value}
                          onCheckedChange={field.onChange}
                        />
                      </FormControl>
                      <div className="space-y-1 leading-none">
                        <FormLabel className="text-xs">Incluir datos acumulados</FormLabel>
                        <FormDescription className="text-xs">
                          Incluye totales acumulados desde enero hasta el mes seleccionado
                        </FormDescription>
                      </div>
                    </FormItem>
                  )}
                />
              </div>
            </CardContent>
          </Card>

          {/* Vista previa específica */}
          {datosPreview.length > 0 && (
            <>
              {tipoReporte === TipoReporte.MODIFICACIONES_INGRESOS ? (
                /* Vista detallada para Modificaciones Presupuestales de Ingresos */
                <ModificacionesIngresos
                  registros={datosPreview as never[]}
                  vigenciaFiscal={vigenciaFiscal}
                  empresaNombre={empresaNombre}
                  empresaNit={user?.empresa?.nit ?? ''}
                  empresaDireccion={(user?.empresa as unknown as { direccion_completa?: string })?.direccion_completa ?? ''}
                  mesHasta={form.watch('mes_hasta') || 12}
                />
              ) : tipoReporte === TipoReporte.MODIFICACIONES_GASTOS ? (
                /* Vista detallada para Modificaciones Presupuestales de Gastos */
                <ModificacionesGastos
                  registros={datosPreview as never[]}
                  vigenciaFiscal={vigenciaFiscal}
                  empresaNombre={empresaNombre}
                  empresaNit={user?.empresa?.nit ?? ''}
                  empresaDireccion={(user?.empresa as unknown as { direccion_completa?: string })?.direccion_completa ?? ''}
                  mesHasta={form.watch('mes_hasta') || 12}
                />
              ) : (
                /* Vista simplificada para otros tipos de reporte */
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm flex items-center gap-2">
                      <Eye className="h-4 w-4" />
                      Vista Previa del Reporte
                      <Badge variant="outline" className="text-xs">
                        {obtenerDescripcionTipoReporte(tipoReporte)}
                      </Badge>
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="text-center py-6">
                      <FileText className="h-12 w-12 mx-auto mb-4 text-blue-500" />
                      <p className="text-sm text-gray-800 mb-2">
                        Reporte de {obtenerDescripcionTipoReporte(tipoReporte)}
                      </p>
                      <p className="text-xs text-gray-700 mb-4">
                        Se generará en formato Excel con {datosPreview.length} registros
                      </p>
                      <div className="grid grid-cols-2 gap-4 text-xs text-gray-600 max-w-md mx-auto">
                        <div>
                          <span className="font-medium">Vigencia:</span>
                          <span className="ml-2">{vigenciaFiscal}</span>
                        </div>
                        <div>
                          <span className="font-medium">Hasta mes:</span>
                          <span className="ml-2">{form.watch('mes_hasta') || 12}</span>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              )}
            </>
          )}

          {/* Botones de acción */}
          <div className="flex gap-2 justify-end">
            {/* DEBUG: Botón de prueba directa */}
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={async () => {
                logger.debug('🧪 Prueba directa de API...')
                try {
                  const response = await fetch('http://localhost:8000/api/presupuestal/reportes/presupuestales/modificaciones/', {
                    method: 'POST',
                    headers: {
                      'Content-Type': 'application/json',
                      'Authorization': `Bearer ${localStorage.getItem('accessToken') || sessionStorage.getItem('accessToken')}`
                    },
                    body: JSON.stringify({
                      tipo_reporte: 'modificaciones_ingresos',
                      vigencia_fiscal: 2025,
                      formato_exportacion: 'excel_contraloria',
                      parametros: { mes_hasta: 11 }
                    })
                  })
                  logger.debug('📡 Status:', response.status)
                  if (response.ok) {
                    const blob = await response.blob()
                    logger.debug('✅ Blob recibido:', blob.size, 'bytes')
                    const url = window.URL.createObjectURL(blob)
                    const a = document.createElement('a')
                    a.href = url
                    a.download = 'test_reporte.xlsx'
                    a.click()
                    window.URL.revokeObjectURL(url)
                  } else {
                    const text = await response.text()
                    logger.error('❌ Error:', text)
                  }
                } catch (err) {
                  logger.error('❌ Error de fetch:', err)
                }
              }}
            >
              🧪 Test API
            </Button>

            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={obtenerPreview}
              disabled={cargando || previsualizando}
            >
              {previsualizando ? (
                <>Cargando...</>
              ) : (
                <>
                  <Eye className="h-3 w-3 mr-1" />
                  Vista Previa
                </>
              )}
            </Button>

            <Button
              type="submit"
              size="sm"
              disabled={cargando}
              className="bg-gesprecon-anakiwa hover:bg-gesprecon-anakiwa/90"
            >
              {cargando ? (
                <>Generando...</>
              ) : (
                <>
                  <FileDown className="h-3 w-3 mr-1" />
                  Generar Reporte
                </>
              )}
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}