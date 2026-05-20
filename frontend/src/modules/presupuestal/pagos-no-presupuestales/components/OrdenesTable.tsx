/**
 * Tabla de Órdenes de Pago No Presupuestal
 * Muestra órdenes con filtros y acciones (pagar, anular, ver detalle)
 */
import React, { useState, useCallback, memo } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Search, Loader2, Eye, CreditCard, XCircle } from 'lucide-react'
import { cn } from '@/lib/theme'
import { formatISODate } from '@/utils/dateUtils'
import {
  TipoDeduccion,
  EstadoPagoNoPresupuestal,
  LABELS_TIPO_DEDUCCION,
  LABELS_ESTADO_PAGO_NP,
} from '../types/pagos-no-presupuestales.types'
import type {
  OrdenPagoNoPresupuestal,
  FiltrosOrdenesPago,
} from '../types/pagos-no-presupuestales.types'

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

type OrdenesTableProps = {
  ordenes: OrdenPagoNoPresupuestal[]
  isLoading: boolean
  filtros: FiltrosOrdenesPago
  onFiltrosChange: (filtros: FiltrosOrdenesPago) => void
  onVerDetalle: (orden: OrdenPagoNoPresupuestal) => void
  onPagar: (orden: OrdenPagoNoPresupuestal) => void
  onAnular: (orden: OrdenPagoNoPresupuestal) => void
}

// ── Componente ─────────────────────────────────────────────────────────

export const OrdenesTable = memo(function OrdenesTable({
  ordenes,
  isLoading,
  filtros,
  onFiltrosChange,
  onVerDetalle,
  onPagar,
  onAnular,
}: OrdenesTableProps) {
  const [search, setSearch] = useState(filtros.search || '')

  const handleSearch = useCallback(() => {
    onFiltrosChange({ ...filtros, search, page: 1 })
  }, [filtros, search, onFiltrosChange])

  const handleSearchKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === 'Enter') handleSearch()
    },
    [handleSearch],
  )

  const handleTipoChange = useCallback(
    (value: string) => {
      onFiltrosChange({
        ...filtros,
        tipo_deduccion: value === 'TODOS' ? undefined : (value as TipoDeduccion),
        page: 1,
      })
    },
    [filtros, onFiltrosChange],
  )

  const handleEstadoChange = useCallback(
    (value: string) => {
      onFiltrosChange({
        ...filtros,
        estado: value === 'TODOS' ? undefined : (value as EstadoPagoNoPresupuestal),
        page: 1,
      })
    },
    [filtros, onFiltrosChange],
  )

  return (
    <div className="space-y-4">
      {/* Filtros */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Buscar por número, beneficiario..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={handleSearchKeyDown}
            className="pl-9"
          />
        </div>

        <Select value={filtros.tipo_deduccion || 'TODOS'} onValueChange={handleTipoChange}>
          <SelectTrigger className="w-[200px]">
            <SelectValue placeholder="Tipo deducción" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="TODOS">Todos los tipos</SelectItem>
            {Object.entries(LABELS_TIPO_DEDUCCION).map(([key, label]) => (
              <SelectItem key={key} value={key}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={filtros.estado || 'TODOS'} onValueChange={handleEstadoChange}>
          <SelectTrigger className="w-[160px]">
            <SelectValue placeholder="Estado" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="TODOS">Todos</SelectItem>
            {Object.entries(LABELS_ESTADO_PAGO_NP).map(([key, label]) => (
              <SelectItem key={key} value={key}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Tabla */}
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Nº Orden</TableHead>
              <TableHead>Fecha</TableHead>
              <TableHead>Tipo</TableHead>
              <TableHead>Beneficiario</TableHead>
              <TableHead className="text-right">Valor Total</TableHead>
              <TableHead>Estado</TableHead>
              <TableHead className="text-right">Acciones</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={7} className="h-24 text-center">
                  <Loader2 className="mx-auto h-6 w-6 animate-spin text-muted-foreground" />
                </TableCell>
              </TableRow>
            ) : ordenes.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} className="h-24 text-center text-muted-foreground">
                  No se encontraron órdenes de pago
                </TableCell>
              </TableRow>
            ) : (
              ordenes.map((o) => (
                <TableRow key={o.id}>
                  <TableCell className="font-medium">{o.numero_orden}</TableCell>
                  <TableCell>{formatISODate(o.fecha)}</TableCell>
                  <TableCell>
                    <Badge variant="outline" className="text-xs">
                      {LABELS_TIPO_DEDUCCION[o.tipo_deduccion]}
                    </Badge>
                  </TableCell>
                  <TableCell className="max-w-[200px] truncate" title={o.beneficiario_nombre}>
                    {o.beneficiario_nombre}
                  </TableCell>
                  <TableCell className="text-right font-medium tabular-nums">
                    {formatCurrency(o.valor_total)}
                  </TableCell>
                  <TableCell>
                    <Badge className={cn('text-xs', getEstadoBadgeClass(o.estado))}>
                      {LABELS_ESTADO_PAGO_NP[o.estado]}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex items-center justify-end gap-1">
                      <Button variant="ghost" size="icon" onClick={() => onVerDetalle(o)} title="Ver detalle">
                        <Eye className="h-4 w-4" />
                      </Button>
                      {o.estado === EstadoPagoNoPresupuestal.PENDIENTE && (
                        <>
                          <Button variant="ghost" size="icon" onClick={() => onPagar(o)} title="Registrar pago">
                            <CreditCard className="h-4 w-4 text-emerald-600" />
                          </Button>
                          <Button variant="ghost" size="icon" onClick={() => onAnular(o)} title="Anular">
                            <XCircle className="h-4 w-4 text-red-500" />
                          </Button>
                        </>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  )
})
