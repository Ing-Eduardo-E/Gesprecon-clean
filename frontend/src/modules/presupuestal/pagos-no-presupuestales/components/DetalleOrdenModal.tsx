/**
 * Modal de detalle (solo lectura) de una Orden de Pago No Presupuestal
 * Muestra datos principales y lista de deducciones asociadas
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Separator } from '@/components/ui/separator'
import { cn } from '@/lib/theme'
import { formatISODate } from '@/utils/dateUtils'
import {
  EstadoPagoNoPresupuestal,
  LABELS_ESTADO_PAGO_NP,
  LABELS_TIPO_DEDUCCION,
  LABELS_MEDIO_PAGO_NP,
} from '../types/pagos-no-presupuestales.types'
import type { OrdenPagoNoPresupuestal } from '../types/pagos-no-presupuestales.types'

// ── Utilidades ─────────────────────────────────────────────────────────

const formatCurrency = (value: number): string =>
  new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
  }).format(value)

const getEstadoBadgeClass = (estado: EstadoPagoNoPresupuestal): string => {
  const clases: Record<EstadoPagoNoPresupuestal, string> = {
    [EstadoPagoNoPresupuestal.PENDIENTE]: 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-300',
    [EstadoPagoNoPresupuestal.PAGADO]: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-300',
    [EstadoPagoNoPresupuestal.ANULADO]: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
  }
  return clases[estado] || 'bg-gray-100 text-gray-800'
}

// ── Props ──────────────────────────────────────────────────────────────

type DetalleOrdenModalProps = {
  open: boolean
  onClose: () => void
  orden: OrdenPagoNoPresupuestal | null
}

// ── Componente auxiliar: campo de detalle ───────────────────────────────

function Campo({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div>
      <dt className="text-xs font-medium text-muted-foreground">{label}</dt>
      <dd className="text-sm font-medium">{value || '—'}</dd>
    </div>
  )
}

// ── Componente principal ───────────────────────────────────────────────

export function DetalleOrdenModal({ open, onClose, orden }: DetalleOrdenModalProps) {
  if (!orden) return null

  return (
    <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
      <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-3">
            Orden {orden.numero_orden}
            <Badge className={cn('text-xs', getEstadoBadgeClass(orden.estado))}>
              {LABELS_ESTADO_PAGO_NP[orden.estado]}
            </Badge>
          </DialogTitle>
          <DialogDescription>
            Detalle de la orden de pago no presupuestal
          </DialogDescription>
        </DialogHeader>

        {/* Datos generales */}
        <dl className="grid grid-cols-2 md:grid-cols-3 gap-4">
          <Campo label="Fecha" value={formatISODate(orden.fecha)} />
          <Campo label="Tipo de Deducción" value={LABELS_TIPO_DEDUCCION[orden.tipo_deduccion]} />
          <Campo label="Vigencia Fiscal" value={orden.vigencia_fiscal} />
          <Campo label="Beneficiario" value={orden.beneficiario_nombre} />
          <Campo label="Documento" value={orden.beneficiario_documento} />
          <Campo label="Valor Total" value={formatCurrency(orden.valor_total)} />
          <Campo label="Deducciones" value={`${orden.cantidad_deducciones} deducción(es)`} />
          {orden.medio_pago && (
            <Campo label="Medio de Pago" value={LABELS_MEDIO_PAGO_NP[orden.medio_pago]} />
          )}
          {orden.numero_comprobante && (
            <Campo label="Nº Comprobante" value={orden.numero_comprobante} />
          )}
          {orden.fecha_pago && (
            <Campo label="Fecha Pago" value={formatISODate(orden.fecha_pago)} />
          )}
          {orden.banco && <Campo label="Banco" value={orden.banco} />}
          {orden.numero_cuenta && (
            <Campo
              label="Cuenta"
              value={`${orden.tipo_cuenta || ''} ${orden.numero_cuenta}`}
            />
          )}
        </dl>

        {orden.observaciones && (
          <div className="mt-2">
            <p className="text-xs font-medium text-muted-foreground">Observaciones</p>
            <p className="text-sm">{orden.observaciones}</p>
          </div>
        )}

        <Separator />

        {/* Deducciones asociadas */}
        <div>
          <h4 className="text-sm font-semibold mb-2">Deducciones incluidas</h4>
          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Pago Origen</TableHead>
                  <TableHead>Concepto</TableHead>
                  <TableHead className="text-right">Base Gravable</TableHead>
                  <TableHead className="text-right">%</TableHead>
                  <TableHead className="text-right">Valor</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {(orden.deducciones ?? []).length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={5} className="h-12 text-center text-muted-foreground">
                      Sin deducciones detalladas
                    </TableCell>
                  </TableRow>
                ) : (
                  orden.deducciones.map((d) => (
                    <TableRow key={d.id}>
                      <TableCell className="font-medium">{d.pago_origen_numero}</TableCell>
                      <TableCell className="max-w-[200px] truncate">{d.concepto}</TableCell>
                      <TableCell className="text-right tabular-nums">{formatCurrency(d.base_gravable)}</TableCell>
                      <TableCell className="text-right tabular-nums">{d.porcentaje}%</TableCell>
                      <TableCell className="text-right font-medium tabular-nums">{formatCurrency(d.valor)}</TableCell>
                    </TableRow>
                  ))
                )}
                {orden.deducciones.length > 0 && (
                  <TableRow className="bg-muted/30 font-bold">
                    <TableCell colSpan={4} className="text-right">
                      Total
                    </TableCell>
                    <TableCell className="text-right tabular-nums">
                      {formatCurrency(orden.valor_total)}
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}
