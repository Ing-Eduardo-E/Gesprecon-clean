/**
 * Tabla de Deducciones Presupuestales
 * Muestra deducciones con filtros por tipo y estado
 */
import React, { useState, useCallback, memo } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Checkbox } from '@/components/ui/checkbox'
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
import { Search, Loader2, PackagePlus } from 'lucide-react'
import { cn } from '@/lib/theme'
import {
  TipoDeduccion,
  EstadoDeduccion,
  LABELS_TIPO_DEDUCCION,
  LABELS_ESTADO_DEDUCCION,
} from '../types/pagos-no-presupuestales.types'
import type {
  DeduccionPresupuestal,
  FiltrosDeducciones,
} from '../types/pagos-no-presupuestales.types'

// ── Utilidades ─────────────────────────────────────────────────────────

const formatCurrency = (value: number): string =>
  new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
  }).format(value)

const getEstadoBadgeClass = (estado: EstadoDeduccion): string => {
  const clases: Record<EstadoDeduccion, string> = {
    [EstadoDeduccion.CAUSADA]: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300',
    [EstadoDeduccion.ACUMULADA]: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
    [EstadoDeduccion.PAGADA]: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    [EstadoDeduccion.ANULADA]: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
  }
  return clases[estado] || 'bg-gray-100 text-gray-800'
}

const getTipoBadgeClass = (tipo: TipoDeduccion): string => {
  const esRetencion = [TipoDeduccion.RETEFUENTE, TipoDeduccion.RETEIVA, TipoDeduccion.RETEICA].includes(tipo)
  if (esRetencion) return 'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-300'
  if (tipo === TipoDeduccion.ESTAMPILLA) return 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-300'
  return 'bg-slate-100 text-slate-800 dark:bg-slate-900/30 dark:text-slate-300'
}

// ── Props ──────────────────────────────────────────────────────────────

type DeduccionesTableProps = {
  deducciones: DeduccionPresupuestal[]
  isLoading: boolean
  filtros: FiltrosDeducciones
  onFiltrosChange: (filtros: FiltrosDeducciones) => void
  seleccionadas?: number[]
  onSeleccionChange?: (ids: number[]) => void
  onAcumular?: () => void
  acumulando?: boolean
}

// ── Componente ─────────────────────────────────────────────────────────

export const DeduccionesTable = memo(function DeduccionesTable({
  deducciones,
  isLoading,
  filtros,
  onFiltrosChange,
  seleccionadas = [],
  onSeleccionChange,
  onAcumular,
  acumulando = false,
}: DeduccionesTableProps) {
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
        estado: value === 'TODOS' ? undefined : (value as EstadoDeduccion),
        page: 1,
      })
    },
    [filtros, onFiltrosChange],
  )

  const toggleSeleccion = useCallback(
    (id: number) => {
      if (!onSeleccionChange) return
      const next = seleccionadas.includes(id)
        ? seleccionadas.filter((s) => s !== id)
        : [...seleccionadas, id]
      onSeleccionChange(next)
    },
    [seleccionadas, onSeleccionChange],
  )

  const toggleTodas = useCallback(() => {
    if (!onSeleccionChange) return
    const causadas = deducciones.filter((d) => d.estado === EstadoDeduccion.CAUSADA)
    if (seleccionadas.length === causadas.length && causadas.length > 0) {
      onSeleccionChange([])
    } else {
      onSeleccionChange(causadas.map((d) => d.id))
    }
  }, [deducciones, seleccionadas, onSeleccionChange])

  const causadasCount = deducciones.filter((d) => d.estado === EstadoDeduccion.CAUSADA).length

  return (
    <div className="space-y-4">
      {/* Filtros */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Buscar por concepto, beneficiario..."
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
            {Object.entries(LABELS_ESTADO_DEDUCCION).map(([key, label]) => (
              <SelectItem key={key} value={key}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {onAcumular && seleccionadas.length > 0 && (
          <Button onClick={onAcumular} disabled={acumulando} variant="default" size="sm">
            {acumulando ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <PackagePlus className="mr-2 h-4 w-4" />
            )}
            Acumular ({seleccionadas.length})
          </Button>
        )}
      </div>

      {/* Tabla */}
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              {onSeleccionChange && (
                <TableHead className="w-[40px]">
                  <Checkbox
                    checked={causadasCount > 0 && seleccionadas.length === causadasCount}
                    onCheckedChange={toggleTodas}
                    aria-label="Seleccionar todas"
                  />
                </TableHead>
              )}
              <TableHead>Pago Origen</TableHead>
              <TableHead>Tipo</TableHead>
              <TableHead>Concepto</TableHead>
              <TableHead className="text-right">Base Gravable</TableHead>
              <TableHead className="text-right">%</TableHead>
              <TableHead className="text-right">Valor</TableHead>
              <TableHead>Beneficiario Destino</TableHead>
              <TableHead>Estado</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={onSeleccionChange ? 9 : 8} className="h-24 text-center">
                  <Loader2 className="mx-auto h-6 w-6 animate-spin text-muted-foreground" />
                </TableCell>
              </TableRow>
            ) : deducciones.length === 0 ? (
              <TableRow>
                <TableCell colSpan={onSeleccionChange ? 9 : 8} className="h-24 text-center text-muted-foreground">
                  No se encontraron deducciones
                </TableCell>
              </TableRow>
            ) : (
              deducciones.map((d) => (
                <TableRow key={d.id}>
                  {onSeleccionChange && (
                    <TableCell>
                      <Checkbox
                        checked={seleccionadas.includes(d.id)}
                        onCheckedChange={() => toggleSeleccion(d.id)}
                        disabled={d.estado !== EstadoDeduccion.CAUSADA}
                        aria-label={`Seleccionar deducción ${d.id}`}
                      />
                    </TableCell>
                  )}
                  <TableCell className="font-medium">{d.pago_origen_numero}</TableCell>
                  <TableCell>
                    <Badge className={cn('text-xs', getTipoBadgeClass(d.tipo_deduccion))}>
                      {LABELS_TIPO_DEDUCCION[d.tipo_deduccion]}
                    </Badge>
                  </TableCell>
                  <TableCell className="max-w-[200px] truncate">{d.concepto}</TableCell>
                  <TableCell className="text-right tabular-nums">{formatCurrency(d.base_gravable)}</TableCell>
                  <TableCell className="text-right tabular-nums">{d.porcentaje}%</TableCell>
                  <TableCell className="text-right font-medium tabular-nums">{formatCurrency(d.valor)}</TableCell>
                  <TableCell className="max-w-[180px] truncate" title={d.beneficiario_destino_nombre}>
                    {d.beneficiario_destino_nombre}
                  </TableCell>
                  <TableCell>
                    <Badge className={cn('text-xs', getEstadoBadgeClass(d.estado))}>
                      {LABELS_ESTADO_DEDUCCION[d.estado]}
                    </Badge>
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
