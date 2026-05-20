import React from 'react'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle,
} from '@/components/ui/dialog'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table'
import { formatISODate } from '@/utils/dateUtils'
import {
  X, FileText, Calendar, DollarSign, User, BookOpen, Link,
} from 'lucide-react'
import { cn } from '@/lib/theme'
import { useVigenciaFutura } from '../hooks/useVigenciasFuturas'
import {
  LABELS_TIPO_VF, LABELS_ESTADO_VF, LABELS_ORGANISMO,
} from '../types/vigencia-futura.types'
import type { AutorizacionVigenciaFutura } from '../types/vigencia-futura.types'

const formatCurrency = (v: number | string): string =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(Number(v))

const getEstadoColor = (estado: string): string => {
  const colores: Record<string, string> = {
    SOLICITADA: 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-300',
    APROBADA: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
    COMPROMETIDA: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    EJECUTADA: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-300',
    ANULADA: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
    CADUCADA: 'bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-300',
  }
  return colores[estado] || 'bg-gray-100 text-gray-800'
}

interface Props {
  isOpen: boolean
  onClose: () => void
  vigenciaFutura: AutorizacionVigenciaFutura | null
}

export function DetalleVigenciaFuturaModal({ isOpen, onClose, vigenciaFutura }: Props) {
  const { data: detalle, isLoading } = useVigenciaFutura(vigenciaFutura?.id ?? 0, isOpen && !!vigenciaFutura)

  if (!vigenciaFutura) return null

  const data = detalle ?? vigenciaFutura

  return (
    <Dialog open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto bg-pres-bg-card border-pres-border">
        <DialogHeader>
          <div className="flex items-center justify-between">
            <DialogTitle className="flex items-center gap-2 text-pres-text">
              <FileText className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
              {data.numero_autorizacion}
            </DialogTitle>
            <Button variant="ghost" size="icon" onClick={onClose}>
              <X className="h-4 w-4" />
            </Button>
          </div>
        </DialogHeader>

        {isLoading ? (
          <div className="flex justify-center py-12">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-500" />
          </div>
        ) : (
          <div className="space-y-4">
            {/* Estado y tipo */}
            <div className="flex gap-2">
              <Badge className={getEstadoColor(data.estado)} variant="outline">
                {LABELS_ESTADO_VF[data.estado] ?? data.estado_display}
              </Badge>
              <Badge variant="outline">
                {LABELS_TIPO_VF[data.tipo] ?? data.tipo_display}
              </Badge>
            </div>

            {/* Información general */}
            <Card className="bg-pres-bg border-pres-border">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm text-pres-text-secondary">Información General</CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <p className="text-pres-text-secondary flex items-center gap-1"><Calendar className="h-3 w-3" /> Vigencia Solicitud</p>
                  <p className="font-medium text-pres-text">{data.vigencia_solicitud}</p>
                </div>
                <div>
                  <p className="text-pres-text-secondary flex items-center gap-1"><User className="h-3 w-3" /> Organismo Aprobador</p>
                  <p className="font-medium text-pres-text">{LABELS_ORGANISMO[data.organismo_aprobador] ?? data.organismo_aprobador_display}</p>
                </div>
                <div>
                  <p className="text-pres-text-secondary flex items-center gap-1"><Calendar className="h-3 w-3" /> Fecha Solicitud</p>
                  <p className="font-medium text-pres-text">{data.fecha_solicitud ? formatISODate(data.fecha_solicitud) : '-'}</p>
                </div>
                <div>
                  <p className="text-pres-text-secondary flex items-center gap-1"><Calendar className="h-3 w-3" /> Fecha Aprobación</p>
                  <p className="font-medium text-pres-text">{data.fecha_aprobacion ? formatISODate(data.fecha_aprobacion) : '-'}</p>
                </div>
                {data.numero_acto_aprobacion && (
                  <div className="col-span-2">
                    <p className="text-pres-text-secondary">Acto de Aprobación</p>
                    <p className="font-medium text-pres-text">{data.numero_acto_aprobacion}</p>
                  </div>
                )}
                <div className="col-span-2">
                  <p className="text-pres-text-secondary flex items-center gap-1"><BookOpen className="h-3 w-3" /> Rubro</p>
                  <p className="font-medium text-pres-text">{data.rubro_codigo} - {data.rubro_nombre}</p>
                </div>
              </CardContent>
            </Card>

            {/* Objeto y justificación */}
            <Card className="bg-pres-bg border-pres-border">
              <CardContent className="pt-4 space-y-3 text-sm">
                <div>
                  <p className="text-pres-text-secondary font-medium">Objeto</p>
                  <p className="text-pres-text">{data.objeto}</p>
                </div>
                <div>
                  <p className="text-pres-text-secondary font-medium">Justificación</p>
                  <p className="text-pres-text">{data.justificacion}</p>
                </div>
              </CardContent>
            </Card>

            {/* Valores */}
            <Card className="bg-pres-bg border-pres-border">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm text-pres-text-secondary flex items-center gap-1">
                  <DollarSign className="h-4 w-4" /> Valores
                </CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-3 gap-4 text-sm">
                <div>
                  <p className="text-pres-text-secondary">Valor Total</p>
                  <p className="font-bold text-pres-text text-lg">{formatCurrency(data.valor_total)}</p>
                </div>
                <div>
                  <p className="text-pres-text-secondary">Vigencia Actual</p>
                  <p className="font-medium text-pres-text">{formatCurrency(data.valor_vigencia_actual)}</p>
                </div>
                <div>
                  <p className="text-pres-text-secondary">Ejecutado</p>
                  <p className="font-medium text-pres-text">{formatCurrency(data.valor_ejecutado)}</p>
                </div>
              </CardContent>
            </Card>

            {/* Detalles por año */}
            {detalle?.detalles && detalle.detalles.length > 0 && (
              <Card className="bg-pres-bg border-pres-border">
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm text-pres-text-secondary">Distribución por Año</CardTitle>
                </CardHeader>
                <CardContent>
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="text-pres-text-secondary">Año</TableHead>
                        <TableHead className="text-pres-text-secondary text-right">Valor Autorizado</TableHead>
                        <TableHead className="text-pres-text-secondary text-right">Valor Ejecutado</TableHead>
                        <TableHead className="text-pres-text-secondary">Observaciones</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {detalle.detalles.map((d) => (
                        <TableRow key={d.id}>
                          <TableCell className="font-medium text-pres-text">{d.anio}</TableCell>
                          <TableCell className="text-right font-mono text-pres-text">{formatCurrency(d.valor)}</TableCell>
                          <TableCell className="text-right font-mono text-pres-text">{formatCurrency(d.valor_ejecutado)}</TableCell>
                          <TableCell className="text-pres-text text-sm">{d.observaciones ?? '-'}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>
            )}

            {/* CDP / RP vinculados */}
            {(detalle?.cdp_vinculado || detalle?.rp_vinculado) && (
              <Card className="bg-pres-bg border-pres-border">
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm text-pres-text-secondary flex items-center gap-1">
                    <Link className="h-4 w-4" /> Documentos Vinculados
                  </CardTitle>
                </CardHeader>
                <CardContent className="grid grid-cols-2 gap-4 text-sm">
                  {detalle.cdp_vinculado && (
                    <div>
                      <p className="text-pres-text-secondary">CDP</p>
                      <p className="font-medium text-pres-text">
                        {detalle.cdp_vinculado.numero} — {detalle.cdp_vinculado.estado}
                      </p>
                      <p className="text-pres-text-secondary">{formatCurrency(detalle.cdp_vinculado.valor)}</p>
                    </div>
                  )}
                  {detalle.rp_vinculado && (
                    <div>
                      <p className="text-pres-text-secondary">RP</p>
                      <p className="font-medium text-pres-text">
                        {detalle.rp_vinculado.numero} — {detalle.rp_vinculado.estado}
                      </p>
                      <p className="text-pres-text-secondary">{formatCurrency(detalle.rp_vinculado.valor)}</p>
                    </div>
                  )}
                </CardContent>
              </Card>
            )}

            {/* Info de anulación */}
            {detalle?.justificacion_anulacion && (
              <Card className="bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800">
                <CardContent className="pt-4 text-sm">
                  <p className="text-red-700 dark:text-red-300 font-medium">Motivo de Anulación</p>
                  <p className="text-red-600 dark:text-red-400">{detalle.justificacion_anulacion}</p>
                  {detalle.fecha_anulacion && (
                    <p className="text-red-500 dark:text-red-400 mt-1 text-xs">
                      Anulada el {formatISODate(detalle.fecha_anulacion)}
                      {detalle.anulado_por_nombre && ` por ${detalle.anulado_por_nombre}`}
                    </p>
                  )}
                </CardContent>
              </Card>
            )}
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}
