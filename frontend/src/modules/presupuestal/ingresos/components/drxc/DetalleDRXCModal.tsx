/**
 * Modal de detalle de un DRXC - Documento de Recaudo por Clasificar (read-only)
 */
import React from 'react'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog'
import { Badge } from '@/components/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Loader2 } from 'lucide-react'
import { EstadoDRXCColors, OrigenRecaudoLabels } from '../../types/enums'
import { useDRXCDetail } from '../../hooks/useDRXC'
import { formatearMoneda, formatearFecha } from '@/lib/utils/formatters'

interface DetalleDRXCModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  drxcId: number | null
}

export const DetalleDRXCModal: React.FC<DetalleDRXCModalProps> = ({
  open,
  onOpenChange,
  drxcId,
}) => {
  const { data: drxc, isLoading } = useDRXCDetail(drxcId ?? 0)

  if (!drxcId) return null

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Detalle DRXC</DialogTitle>
          <DialogDescription>
            Información completa del Documento de Recaudo por Clasificar.
          </DialogDescription>
        </DialogHeader>

        {isLoading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
          </div>
        ) : !drxc ? (
          <p className="text-center py-8 text-muted-foreground">No se encontró el documento</p>
        ) : (
          <div className="space-y-6">
            {/* Encabezado */}
            <div className="flex items-center justify-between">
              <span className="font-mono text-lg font-bold">{drxc.numero_drxc}</span>
              <Badge className={`${EstadoDRXCColors[drxc.estado]} text-sm`}>
                {drxc.estado_display}
              </Badge>
            </div>

            {/* Datos generales */}
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4 text-sm">
              <InfoItem label="Fecha Recaudo" value={formatearFecha(drxc.fecha_recaudo)} />
              <InfoItem label="Fecha Registro" value={formatearFecha(drxc.fecha_registro)} />
              <InfoItem
                label="Origen"
                value={OrigenRecaudoLabels[drxc.origen_recaudo] ?? drxc.origen_recaudo}
              />
              <InfoItem label="Vigencia" value={String(drxc.vigencia_anio)} />
              <InfoItem label="Empresa" value={drxc.empresa_nombre} />
              <InfoItem label="Registrado por" value={drxc.registrado_por_nombre} />
            </div>

            {/* Montos */}
            <div className="grid grid-cols-3 gap-4 bg-muted/50 rounded-lg p-4">
              <div>
                <span className="text-sm text-muted-foreground">Valor Total</span>
                <p className="text-lg font-bold">{formatearMoneda(drxc.valor_total)}</p>
              </div>
              <div>
                <span className="text-sm text-muted-foreground">Clasificado</span>
                <p className="text-lg font-bold text-green-600">
                  {formatearMoneda(drxc.valor_clasificado)}
                </p>
              </div>
              <div>
                <span className="text-sm text-muted-foreground">Pendiente</span>
                <p className="text-lg font-bold text-amber-600">
                  {formatearMoneda(drxc.valor_pendiente)}
                </p>
              </div>
            </div>

            {/* Datos bancarios */}
            {(drxc.referencia_bancaria || drxc.entidad_bancaria || drxc.cuenta_bancaria) && (
              <div>
                <h4 className="font-semibold text-sm mb-2">Información Bancaria</h4>
                <div className="grid grid-cols-3 gap-4 text-sm">
                  <InfoItem label="Referencia" value={drxc.referencia_bancaria || '—'} />
                  <InfoItem label="Entidad" value={drxc.entidad_bancaria || '—'} />
                  <InfoItem label="Cuenta" value={drxc.cuenta_bancaria || '—'} />
                </div>
              </div>
            )}

            {/* Tercero */}
            {(drxc.tercero_nombre || drxc.tercero_identificacion) && (
              <div>
                <h4 className="font-semibold text-sm mb-2">Tercero</h4>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <InfoItem label="Nombre" value={drxc.tercero_nombre || '—'} />
                  <InfoItem label="Identificación" value={drxc.tercero_identificacion || '—'} />
                </div>
              </div>
            )}

            {/* Concepto y observaciones */}
            {drxc.concepto && <InfoItem label="Concepto" value={drxc.concepto} />}
            {drxc.observaciones && <InfoItem label="Observaciones" value={drxc.observaciones} />}

            {/* Clasificaciones */}
            <div>
              <h4 className="font-semibold text-sm mb-2">
                Clasificaciones ({drxc.clasificaciones?.length ?? 0})
              </h4>
              {drxc.clasificaciones && drxc.clasificaciones.length > 0 ? (
                <div className="border rounded-md">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Rubro</TableHead>
                        <TableHead>Reconocimiento</TableHead>
                        <TableHead>Recaudo</TableHead>
                        <TableHead className="text-right">Valor</TableHead>
                        <TableHead>Clasificado por</TableHead>
                        <TableHead>Fecha</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {drxc.clasificaciones.map((c) => (
                        <TableRow key={c.id}>
                          <TableCell>
                            <div>
                              <span className="font-mono text-xs">{c.rubro_codigo}</span>
                              <p className="text-xs text-muted-foreground truncate max-w-[200px]">
                                {c.rubro_nombre}
                              </p>
                            </div>
                          </TableCell>
                          <TableCell>
                            <span className="font-mono text-xs text-blue-600">
                              {c.reconocimiento_numero ?? '—'}
                            </span>
                          </TableCell>
                          <TableCell>
                            <span className="font-mono text-xs text-green-600">
                              {c.recaudo_numero ?? '—'}
                            </span>
                          </TableCell>
                          <TableCell className="text-right font-mono text-sm">
                            {formatearMoneda(c.valor)}
                          </TableCell>
                          <TableCell className="text-xs">{c.clasificado_por_nombre}</TableCell>
                          <TableCell className="text-xs">{formatearFecha(c.fecha_clasificacion)}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              ) : (
                <p className="text-sm text-muted-foreground py-4 text-center">
                  No hay clasificaciones registradas
                </p>
              )}
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}

const InfoItem: React.FC<{ label: string; value: string }> = ({ label, value }) => (
  <div>
    <span className="text-muted-foreground">{label}</span>
    <p className="font-medium">{value}</p>
  </div>
)
