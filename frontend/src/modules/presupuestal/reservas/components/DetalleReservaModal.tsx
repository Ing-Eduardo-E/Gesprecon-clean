import React from 'react'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { formatISODate } from '@/utils/dateUtils'
import {
  X, FileText, Calendar, DollarSign, User, BookOpen, Clock, AlertTriangle,
} from 'lucide-react'
import { cn } from '@/lib/theme'
import { getWorkflowColors } from '@/lib/module-colors'
import { useReserva } from '../hooks/useReservas'
import {
  LABELS_ESTADO_RESERVA,
  LABELS_TIPO_RESERVA,
  LABELS_TIPO_GASTO,
  EstadoReserva,
} from '../types/reserva.types'
import type { ReservaPresupuestal } from '../types/reserva.types'

const reservaColors = getWorkflowColors('reserva')

const formatCurrency = (v: number | string): string =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(Number(v))

const formatDate = (d?: string | null): string => {
  if (!d) return '-'
  return formatISODate(d)
}

const getEstadoBadge = (estado: string) => {
  const colores: Record<string, string> = {
    CONSTITUIDA: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
    EN_EJECUCION: 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-300',
    EJECUTADA: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    CANCELADA: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
    FENECIDA: 'bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-300',
  }
  return colores[estado] || 'bg-gray-100 text-gray-800'
}

interface Props {
  isOpen: boolean
  onClose: () => void
  reserva: ReservaPresupuestal | null
}

export function DetalleReservaModal({ isOpen, onClose, reserva }: Props) {
  const { data: detalle, isLoading } = useReserva(reserva?.id ?? 0, isOpen && !!reserva)

  if (!reserva) return null

  const data = detalle ?? reserva

  return (
    <Dialog open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto bg-pres-bg-card border-pres-border">
        <DialogHeader>
          <div className="flex items-center justify-between">
            <DialogTitle className="flex items-center gap-2 text-pres-text">
              <FileText className={cn('h-5 w-5', reservaColors.icon)} />
              {data.numero_reserva}
            </DialogTitle>
            <Button variant="ghost" size="icon" onClick={onClose}>
              <X className="h-4 w-4" />
            </Button>
          </div>
        </DialogHeader>

        {isLoading ? (
          <div className="flex justify-center py-12">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-orange-500" />
          </div>
        ) : (
          <div className="space-y-4">
            {/* Info general */}
            <Card className="bg-pres-bg-card border-pres-border">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium text-pres-text">Información General</CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-pres-text-secondary">Tipo</span>
                  <p className="font-medium text-pres-text">{LABELS_TIPO_RESERVA[data.tipo_reserva as keyof typeof LABELS_TIPO_RESERVA] ?? data.tipo_reserva}</p>
                </div>
                <div>
                  <span className="text-pres-text-secondary">Estado</span>
                  <div className="mt-1">
                    <Badge className={getEstadoBadge(data.estado)}>
                      {LABELS_ESTADO_RESERVA[data.estado as keyof typeof LABELS_ESTADO_RESERVA] ?? data.estado}
                    </Badge>
                  </div>
                </div>
                <div>
                  <span className="text-pres-text-secondary">Tipo de Gasto</span>
                  <p className="font-medium text-pres-text">{LABELS_TIPO_GASTO[data.tipo_gasto as keyof typeof LABELS_TIPO_GASTO] ?? data.tipo_gasto}</p>
                </div>
                <div>
                  <span className="text-pres-text-secondary">Concepto</span>
                  <p className="font-medium text-pres-text">{data.concepto || '-'}</p>
                </div>
              </CardContent>
            </Card>

            {/* Vigencias */}
            <Card className="bg-pres-bg-card border-pres-border">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium text-pres-text flex items-center gap-2">
                  <Calendar className="h-4 w-4" /> Vigencias y Fechas
                </CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-pres-text-secondary">Vigencia Origen</span>
                  <p className="font-medium text-pres-text">{data.vigencia_origen_anio}</p>
                </div>
                <div>
                  <span className="text-pres-text-secondary">Vigencia Ejecución</span>
                  <p className="font-medium text-pres-text">{data.vigencia_ejecucion_anio}</p>
                </div>
                <div>
                  <span className="text-pres-text-secondary">Fecha Constitución</span>
                  <p className="font-medium text-pres-text">{formatDate(data.fecha_constitucion)}</p>
                </div>
                <div>
                  <span className="text-pres-text-secondary">Fecha Límite</span>
                  <div className="flex items-center gap-2">
                    <p className="font-medium text-pres-text">{formatDate(data.fecha_limite_ejecucion)}</p>
                    {data.esta_vencida && (
                      <Badge variant="destructive" className="text-xs">
                        <AlertTriangle className="h-3 w-3 mr-1" /> Vencida
                      </Badge>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Rubro */}
            <Card className="bg-pres-bg-card border-pres-border">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium text-pres-text flex items-center gap-2">
                  <BookOpen className="h-4 w-4" /> Rubro Presupuestal
                </CardTitle>
              </CardHeader>
              <CardContent className="text-sm">
                <p className="font-mono text-pres-text">{data.rubro_codigo}</p>
                <p className="text-pres-text-secondary">{data.rubro_nombre}</p>
              </CardContent>
            </Card>

            {/* Valores */}
            <Card className="bg-pres-bg-card border-pres-border">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium text-pres-text flex items-center gap-2">
                  <DollarSign className="h-4 w-4" /> Valores
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="flex justify-between">
                  <span className="text-pres-text-secondary">Valor Constituido</span>
                  <span className="font-semibold text-pres-text">{formatCurrency(data.valor_constituido)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-pres-text-secondary">Valor Ejecutado</span>
                  <span className="font-semibold text-green-600 dark:text-green-400">{formatCurrency(data.valor_ejecutado)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-pres-text-secondary">Valor Cancelado</span>
                  <span className="font-semibold text-red-600 dark:text-red-400">{formatCurrency(data.valor_cancelado)}</span>
                </div>
                <div className="h-px bg-pres-border" />
                <div className="flex justify-between">
                  <span className="text-pres-text-secondary font-medium">Saldo Pendiente</span>
                  <span className={cn('font-bold', data.valor_pendiente > 0 ? 'text-amber-600 dark:text-amber-400' : 'text-green-600 dark:text-green-400')}>
                    {formatCurrency(data.valor_pendiente)}
                  </span>
                </div>
                {/* Barra de progreso */}
                <div className="mt-2">
                  <div className="flex justify-between text-xs text-pres-text-secondary mb-1">
                    <span>Ejecución</span>
                    <span>{data.porcentaje_ejecucion.toFixed(1)}%</span>
                  </div>
                  <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
                    <div
                      className={`bg-orange-500 h-2 rounded-full transition-all w-[${Math.min(data.porcentaje_ejecucion, 100)}%]`}
                    />
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Documento Origen */}
            {data.documento_origen && (
              <Card className="bg-pres-bg-card border-pres-border">
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm font-medium text-pres-text">Documento Origen</CardTitle>
                </CardHeader>
                <CardContent className="text-sm">
                  <p className="text-pres-text">
                    <span className="font-medium">{data.documento_origen.tipo}:</span> {data.documento_origen.numero}
                  </p>
                </CardContent>
              </Card>
            )}

            {/* Movimientos (solo si tenemos detalle) */}
            {detalle && detalle.movimientos && detalle.movimientos.length > 0 && (
              <Card className="bg-pres-bg-card border-pres-border">
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm font-medium text-pres-text flex items-center gap-2">
                    <Clock className="h-4 w-4" /> Historial de Movimientos
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    {detalle.movimientos.map((mov) => (
                      <div key={mov.id} className="flex items-center justify-between py-2 border-b border-pres-border last:border-0">
                        <div>
                          <Badge variant="outline" className="text-xs mr-2">{mov.tipo_movimiento_display}</Badge>
                          <span className="text-xs text-pres-text-secondary">{formatDate(mov.fecha)}</span>
                        </div>
                        <div className="text-right">
                          <p className="font-medium text-sm text-pres-text">{formatCurrency(mov.valor)}</p>
                          {mov.observacion && (
                            <p className="text-xs text-pres-text-secondary max-w-xs truncate">{mov.observacion}</p>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}
