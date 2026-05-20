/**
 * Formulario para aprobación/desaprobación de presupuestos
 * CUMPLE REGLAS CLAUDE.md: <400 líneas, embebible, con botón cerrar, compacto
 */

import { useCallback } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { X, Shield, ShieldOff, AlertTriangle, CheckCircle, Lock, Unlock } from 'lucide-react'

import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { useAprobaciones } from '../../presupuesto/hooks/useAprobaciones'
import { logger } from '@/utils/logger'

interface FormularioAprobacionProps {
  onCerrar: () => void
  onAprobacionExitosa?: () => void
}

export default function FormularioAprobacion({ onCerrar, onAprobacionExitosa }: FormularioAprobacionProps) {
  const { vigenciaActual } = useVigenciaContext()

  // Extraer la vigencia fiscal (número) del objeto Vigencia
  const vigenciaFiscal = vigenciaActual?.anio ?? null

  const {
    form,
    cargando,
    permisos,
    aprobarPresupuesto,
    desaprobarPresupuesto,
    obtenerEstadoTipo,
    estaAprobado
  } = useAprobaciones(vigenciaFiscal)

  const tipoPresupuesto = form.watch('tipo_presupuesto')
  const presupuestoAprobado = vigenciaFiscal ? estaAprobado(tipoPresupuesto, vigenciaFiscal) : false

  const onSubmit = form.handleSubmit(async (data) => {
    try {
      if (presupuestoAprobado) {
        // Desaprobar
        await desaprobarPresupuesto(0, data.tipo_presupuesto, vigenciaFiscal || 0, data.observaciones)
      } else {
        // Aprobar
        await aprobarPresupuesto(data)
      }

      // Notificar al componente padre que la aprobación fue exitosa
      if (onAprobacionExitosa) {
        await onAprobacionExitosa()
      }

      // Pequeño retraso para asegurar que el estado se propague
      setTimeout(() => {
        onCerrar()
      }, 100)
    } catch (error) {
      logger.error('Error en operación:', error)
    }
  })

  const obtenerColorEstado = useCallback((aprobado: boolean) => {
    return aprobado
      ? 'bg-green-100 text-green-800 border-green-200'
      : 'bg-yellow-100 text-yellow-800 border-yellow-200'
  }, [])

  const obtenerTextoAccion = useCallback(() => {
    return presupuestoAprobado ? 'Desaprobar' : 'Aprobar'
  }, [presupuestoAprobado])

  return (
    <div className="space-y-4 bg-pres-bg min-h-screen p-6">
      {/* Header con botón cerrar */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-pres-text">
            Control de Aprobaciones Presupuestales
          </h2>
          <p className="text-sm text-pres-text-muted">
            Vigencia fiscal {vigenciaFiscal || 'No definida'}
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={onCerrar}
          className="h-8 w-8 p-0 hover:bg-red-50 dark:hover:bg-red-900/30 hover:border-red-300 dark:hover:border-red-700"
          title="Cerrar y volver al dashboard"
        >
          <X className="h-4 w-4 text-pres-text-secondary" />
        </Button>
      </div>

      {/* Estado actual */}
      <Card className="border-blue-200 dark:border-blue-800 bg-blue-50/30 dark:bg-blue-900/20">
        <CardHeader className="pb-3">
          <CardTitle className="text-sm flex items-center gap-2 text-pres-text">
            {presupuestoAprobado ? (
              <Lock className="h-4 w-4 text-green-600" />
            ) : (
              <Unlock className="h-4 w-4 text-yellow-600" />
            )}
            Estado Actual del Presupuesto
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Estado Ingresos */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-pres-text-secondary">Presupuesto de Ingresos</span>
                <Badge className={obtenerColorEstado(vigenciaFiscal ? estaAprobado(TipoPresupuesto.INGRESO, vigenciaFiscal) : false)}>
                  {vigenciaFiscal && estaAprobado(TipoPresupuesto.INGRESO, vigenciaFiscal) ? (
                    <>
                      <CheckCircle className="h-3 w-3 mr-1" />
                      Aprobado
                    </>
                  ) : (
                    <>
                      <AlertTriangle className="h-3 w-3 mr-1" />
                      Borrador
                    </>
                  )}
                </Badge>
              </div>
              {vigenciaFiscal && obtenerEstadoTipo(TipoPresupuesto.INGRESO, vigenciaFiscal)?.fecha_aprobacion && (
                <p className="text-xs text-pres-text-secondary">
                  Aprobado: {obtenerEstadoTipo(TipoPresupuesto.INGRESO, vigenciaFiscal)?.fecha_aprobacion}
                </p>
              )}
            </div>

            {/* Estado Gastos */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-pres-text-secondary">Presupuesto de Gastos</span>
                <Badge className={obtenerColorEstado(vigenciaFiscal ? estaAprobado(TipoPresupuesto.GASTO, vigenciaFiscal) : false)}>
                  {vigenciaFiscal && estaAprobado(TipoPresupuesto.GASTO, vigenciaFiscal) ? (
                    <>
                      <CheckCircle className="h-3 w-3 mr-1" />
                      Aprobado
                    </>
                  ) : (
                    <>
                      <AlertTriangle className="h-3 w-3 mr-1" />
                      Borrador
                    </>
                  )}
                </Badge>
              </div>
              {vigenciaFiscal && obtenerEstadoTipo(TipoPresupuesto.GASTO, vigenciaFiscal)?.fecha_aprobacion && (
                <p className="text-xs text-pres-text-secondary">
                  Aprobado: {obtenerEstadoTipo(TipoPresupuesto.GASTO, vigenciaFiscal)?.fecha_aprobacion}
                </p>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Formulario de acción */}
      <Form {...form}>
        <form onSubmit={onSubmit} className="space-y-4">
          <Card className="bg-pres-bg-card border-pres-border">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm flex items-center gap-2 text-pres-text">
                {presupuestoAprobado ? (
                  <ShieldOff className="h-4 w-4 text-orange-600" />
                ) : (
                  <Shield className="h-4 w-4 text-green-600" />
                )}
                {obtenerTextoAccion()} Presupuesto
              </CardTitle>
              <CardDescription className="text-xs text-pres-text-muted">
                {presupuestoAprobado
                  ? 'Desbloquear el presupuesto para permitir modificaciones'
                  : 'Aprobar y bloquear el presupuesto contra modificaciones'
                }
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <FormField
                control={form.control}
                name="tipo_presupuesto"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-xs">Tipo de Presupuesto</FormLabel>
                    <Select onValueChange={field.onChange} defaultValue={field.value}>
                      <FormControl>
                        <SelectTrigger className="h-8 text-xs">
                          <SelectValue />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value={TipoPresupuesto.INGRESO}>
                          <div className="flex items-center gap-2">
                            <Badge className="bg-green-100 text-green-800" variant="secondary">
                              Ingresos
                            </Badge>
                          </div>
                        </SelectItem>
                        <SelectItem value={TipoPresupuesto.GASTO}>
                          <div className="flex items-center gap-2">
                            <Badge className="bg-red-100 text-red-800" variant="secondary">
                              Gastos
                            </Badge>
                          </div>
                        </SelectItem>
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="observaciones"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-xs">
                      Observaciones {!presupuestoAprobado && '(Opcional)'}
                    </FormLabel>
                    <FormControl>
                      <Textarea
                        placeholder={presupuestoAprobado
                          ? 'Motivo de la desaprobación...'
                          : 'Observaciones sobre la aprobación (opcional)...'
                        }
                        className="text-xs resize-none bg-pres-bg-card border-pres-border"
                        rows={3}
                        {...field}
                      />
                    </FormControl>
                    <FormDescription className="text-xs text-pres-text-muted">
                      {presupuestoAprobado
                        ? 'Explique por qué se requiere desaprobar este presupuesto'
                        : 'Comentarios adicionales sobre esta aprobación'
                      }
                    </FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />

              {/* Advertencias según el estado */}
              {presupuestoAprobado ? (
                <Alert className="border-orange-200 dark:border-orange-800 bg-orange-50 dark:bg-orange-900/20">
                  <AlertTriangle className="h-4 w-4 text-orange-600 dark:text-orange-400" />
                  <AlertDescription className="text-xs text-orange-800 dark:text-orange-200">
                    Al desaprobar este presupuesto, se permitirán nuevas modificaciones presupuestales.
                    Esta acción puede afectar la integridad de los datos ya procesados.
                  </AlertDescription>
                </Alert>
              ) : (
                <Alert className="border-green-200 dark:border-green-800 bg-green-50 dark:bg-green-900/20">
                  <CheckCircle className="h-4 w-4 text-green-600 dark:text-green-400" />
                  <AlertDescription className="text-xs text-green-800 dark:text-green-200">
                    Al aprobar este presupuesto, se bloqueará contra modificaciones hasta nueva autorización.
                    Esto garantiza la integridad de los datos presupuestales.
                  </AlertDescription>
                </Alert>
              )}

              {/* Verificación de permisos */}
              {permisos && !permisos.puede_aprobar && !presupuestoAprobado && (
                <Alert className="border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20">
                  <X className="h-4 w-4 text-red-600 dark:text-red-400" />
                  <AlertDescription className="text-xs text-red-800 dark:text-red-200">
                    No tiene permisos para aprobar presupuestos.
                  </AlertDescription>
                </Alert>
              )}

              {permisos && !permisos.puede_desaprobar && presupuestoAprobado && (
                <Alert className="border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20">
                  <X className="h-4 w-4 text-red-600 dark:text-red-400" />
                  <AlertDescription className="text-xs text-red-800 dark:text-red-200">
                    No tiene permisos para desaprobar presupuestos.
                  </AlertDescription>
                </Alert>
              )}
            </CardContent>
          </Card>

          {/* Botones */}
          <div className="flex justify-end gap-2 pt-2">
            <Button
              type="button"
              variant="outline"
              onClick={onCerrar}
              className="h-8 px-3 text-xs"
            >
              Cancelar
            </Button>
            <Button
              type="submit"
              disabled={
                cargando ||
                (!permisos?.puede_aprobar && !presupuestoAprobado) ||
                (!permisos?.puede_desaprobar && presupuestoAprobado)
              }
              className={`h-8 px-3 text-xs ${presupuestoAprobado
                  ? 'bg-orange-600 hover:bg-orange-700'
                  : 'bg-green-600 hover:bg-green-700'
                }`}
            >
              {cargando ? 'Procesando...' : obtenerTextoAccion()} Presupuesto
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}