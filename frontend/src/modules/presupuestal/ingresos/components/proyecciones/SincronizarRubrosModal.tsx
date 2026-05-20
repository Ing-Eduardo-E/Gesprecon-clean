/**
 * Modal para sincronizar rubros de ingresos aprobados con proyecciones
 * Muestra el progreso y los resultados de la sincronización
 */

import React, { useState } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { RefreshCw, CheckCircle2, AlertCircle, TrendingUp, Info, FileText } from 'lucide-react'
import { toast } from 'sonner'
import { useSincronizarRubros } from '../../hooks'
import type { SincronizarRubrosResponse } from '../../services/ingresoProyectadoService'
import { logger } from '@/utils/logger'

interface SincronizarRubrosModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  vigencia?: number
  onSuccess?: () => void
  onVerProyecciones?: () => void
}

export const SincronizarRubrosModal: React.FC<SincronizarRubrosModalProps> = ({
  open,
  onOpenChange,
  vigencia = 0,
  onSuccess,
  onVerProyecciones,
}) => {
  const [resultado, setResultado] = useState<SincronizarRubrosResponse | null>(null)
  const sincronizarMutation = useSincronizarRubros()

  const handleSincronizar = async () => {
    try {
      const response = await sincronizarMutation.mutateAsync(vigencia)
      setResultado(response)
      
      toast.success('Sincronización completada exitosamente', {
        description: `${response.proyecciones_creadas} creadas, ${response.proyecciones_actualizadas} actualizadas - ${formatCurrency(response.total_proyectado)}`,
        duration: 6000,
      })
      
      onSuccess?.()
    } catch (error) {
      logger.error('Error al sincronizar rubros:', error)
      
      toast.error('Error al sincronizar rubros', {
        description: error instanceof Error ? error.message : 'Por favor, intente nuevamente',
        duration: 5000,
      })
    }
  }

  const handleClose = () => {
    setResultado(null)
    onOpenChange(false)
  }

  const handleVerProyecciones = () => {
    handleClose()
    onVerProyecciones?.()
  }

  const formatCurrency = (value: string) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
    }).format(parseFloat(value))
  }

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <RefreshCw className="h-5 w-5" />
            Sincronizar Rubros de Ingresos
          </DialogTitle>
          <DialogDescription>
            Importa automáticamente los rubros de INGRESO tipo C aprobados como proyecciones
            para la vigencia {vigencia}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {/* Información previa a la sincronización */}
          {!resultado && !sincronizarMutation.isPending && (
            <Alert>
              <Info className="h-4 w-4" />
              <AlertDescription>
                <div className="space-y-2">
                  <p className="font-medium">¿Qué hace esta sincronización?</p>
                  <ul className="list-disc list-inside text-sm space-y-1">
                    <li>Busca todos los rubros de INGRESO tipo C (cuentas finales) aprobados</li>
                    <li>Crea proyecciones automáticamente con el valor presupuestado</li>
                    <li>Actualiza proyecciones existentes si el valor cambió</li>
                    <li>Ignora rubros que ya tienen proyección sin cambios</li>
                  </ul>
                </div>
              </AlertDescription>
            </Alert>
          )}

          {/* Estado de carga */}
          {sincronizarMutation.isPending && (
            <Alert>
              <RefreshCw className="h-4 w-4 animate-spin" />
              <AlertDescription>
                Sincronizando rubros aprobados con proyecciones...
              </AlertDescription>
            </Alert>
          )}

          {/* Error */}
          {sincronizarMutation.isError && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                Error al sincronizar: {sincronizarMutation.error?.message || 'Error desconocido'}
              </AlertDescription>
            </Alert>
          )}

          {/* Resultados exitosos */}
          {resultado && (
            <div className="space-y-4">
              <Alert>
                <CheckCircle2 className="h-4 w-4" />
                <AlertDescription>
                  <p className="font-medium">{resultado.mensaje}</p>
                </AlertDescription>
              </Alert>

              {/* Resumen de resultados */}
              <div className="grid grid-cols-2 gap-4">
                <div className="p-4 border rounded-lg">
                  <div className="text-sm text-muted-foreground">Rubros Procesados</div>
                  <div className="text-2xl font-bold">{resultado.rubros_procesados}</div>
                </div>

                <div className="p-4 border rounded-lg">
                  <div className="text-sm text-muted-foreground">Total Proyectado</div>
                  <div className="text-2xl font-bold text-green-600">
                    {formatCurrency(resultado.total_proyectado)}
                  </div>
                </div>

                <div className="p-4 border rounded-lg">
                  <div className="text-sm text-muted-foreground">Proyecciones Creadas</div>
                  <div className="text-2xl font-bold text-blue-600">
                    {resultado.proyecciones_creadas}
                  </div>
                </div>

                <div className="p-4 border rounded-lg">
                  <div className="text-sm text-muted-foreground">Proyecciones Actualizadas</div>
                  <div className="text-2xl font-bold text-orange-600">
                    {resultado.proyecciones_actualizadas}
                  </div>
                </div>

                <div className="p-4 border rounded-lg">
                  <div className="text-sm text-muted-foreground">Ya Existentes (sin cambios)</div>
                  <div className="text-2xl font-bold text-pres-text-secondary">
                    {resultado.proyecciones_existentes}
                  </div>
                </div>

                <div className="p-4 border rounded-lg">
                  <div className="text-sm text-muted-foreground">Vigencia</div>
                  <div className="text-2xl font-bold">{resultado.vigencia}</div>
                </div>
              </div>

              {/* Detalles de cada rubro procesado */}
              {resultado.detalles && resultado.detalles.length > 0 && (
                <div className="space-y-2">
                  <h4 className="text-sm font-medium flex items-center gap-2">
                    <TrendingUp className="h-4 w-4" />
                    Detalles de Sincronización ({resultado.detalles.length} rubros)
                  </h4>
                  <div className="max-h-64 overflow-y-auto space-y-2 border rounded-lg p-4">
                    {resultado.detalles.map((detalle, index) => (
                      <div
                        key={index}
                        className="flex items-center justify-between p-2 bg-muted/50 rounded text-sm"
                      >
                        <div className="flex-1">
                          <span className="font-mono font-medium">{detalle.rubro}</span>
                          <span className="text-muted-foreground ml-2">- {detalle.nombre}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="text-muted-foreground">
                            {formatCurrency(detalle.valor)}
                          </span>
                          <Badge
                            variant={
                              detalle.accion === 'CREADO'
                                ? 'default'
                                : detalle.accion === 'ACTUALIZADO'
                                ? 'secondary'
                                : 'outline'
                            }
                          >
                            {detalle.accion}
                          </Badge>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        <DialogFooter>
          {!resultado ? (
            <>
              <Button variant="outline" onClick={handleClose} disabled={sincronizarMutation.isPending}>
                Cancelar
              </Button>
              <Button
                onClick={handleSincronizar}
                disabled={sincronizarMutation.isPending}
              >
                {sincronizarMutation.isPending ? (
                  <>
                    <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                    Sincronizando...
                  </>
                ) : (
                  <>
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Sincronizar Ahora
                  </>
                )}
              </Button>
            </>
          ) : (
            <>
              <Button variant="outline" onClick={handleClose}>
                <CheckCircle2 className="h-4 w-4 mr-2" />
                Cerrar
              </Button>
              {onVerProyecciones && (
                <Button onClick={handleVerProyecciones}>
                  <FileText className="h-4 w-4 mr-2" />
                  Ver Proyecciones Creadas
                </Button>
              )}
            </>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
