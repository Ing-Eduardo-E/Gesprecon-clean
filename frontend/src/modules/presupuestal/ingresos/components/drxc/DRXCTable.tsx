/**
 * Tabla de DRXC - Documentos de Recaudo por Clasificar
 */
import React from 'react'
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  flexRender,
  type ColumnDef,
  type SortingState,
} from '@tanstack/react-table'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Eye, XCircle, Tags, ArrowUpDown, ChevronLeft, ChevronRight, Search } from 'lucide-react'
import { EstadoDRXCColors, OrigenRecaudoLabels } from '../../types/enums'
import type { DRXCList } from '../../types/drxc.types'
import { formatearMoneda, formatearFecha } from '@/lib/utils/formatters'

interface DRXCTableProps {
  data: DRXCList[]
  loading?: boolean
  onVerDetalle: (drxc: DRXCList) => void
  onClasificar?: (drxc: DRXCList) => void
  onAnular?: (drxc: DRXCList) => void
}

export const DRXCTable: React.FC<DRXCTableProps> = ({
  data,
  loading = false,
  onVerDetalle,
  onClasificar,
  onAnular,
}) => {
  const [sorting, setSorting] = React.useState<SortingState>([])
  const [globalFilter, setGlobalFilter] = React.useState('')

  const columns: ColumnDef<DRXCList>[] = [
    {
      accessorKey: 'numero_drxc',
      header: ({ column }) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
          className="h-8 px-2"
        >
          Número DRXC
          <ArrowUpDown className="ml-2 h-3 w-3" />
        </Button>
      ),
      cell: ({ row }) => (
        <span className="font-mono text-sm font-semibold">{row.original.numero_drxc}</span>
      ),
    },
    {
      accessorKey: 'fecha_recaudo',
      header: 'Fecha Recaudo',
      cell: ({ row }) => formatearFecha(row.original.fecha_recaudo),
    },
    {
      accessorKey: 'origen_recaudo',
      header: 'Origen',
      cell: ({ row }) => (
        <span className="text-sm">
          {OrigenRecaudoLabels[row.original.origen_recaudo] ?? row.original.origen_recaudo}
        </span>
      ),
    },
    {
      accessorKey: 'tercero_nombre',
      header: 'Tercero',
      cell: ({ row }) => (
        <div className="max-w-[180px]">
          <p className="text-sm truncate">{row.original.tercero_nombre || '—'}</p>
          {row.original.tercero_identificacion && (
            <p className="text-xs text-muted-foreground">{row.original.tercero_identificacion}</p>
          )}
        </div>
      ),
    },
    {
      accessorKey: 'valor_total',
      header: ({ column }) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
          className="h-8 px-2"
        >
          Valor Total
          <ArrowUpDown className="ml-2 h-3 w-3" />
        </Button>
      ),
      cell: ({ row }) => (
        <span className="font-mono text-sm font-medium">
          {formatearMoneda(row.original.valor_total)}
        </span>
      ),
    },
    {
      accessorKey: 'valor_pendiente',
      header: 'Pendiente',
      cell: ({ row }) => {
        const pendiente = parseFloat(row.original.valor_pendiente)
        return (
          <span className={`font-mono text-sm ${pendiente > 0 ? 'text-amber-600 font-medium' : 'text-green-600'}`}>
            {formatearMoneda(row.original.valor_pendiente)}
          </span>
        )
      },
    },
    {
      accessorKey: 'estado',
      header: 'Estado',
      cell: ({ row }) => (
        <Badge className={`${EstadoDRXCColors[row.original.estado]} text-xs`}>
          {row.original.estado_display}
        </Badge>
      ),
    },
    {
      id: 'acciones',
      header: 'Acciones',
      cell: ({ row }) => {
        const drxc = row.original
        return (
          <div className="flex gap-1">
            <Button variant="ghost" size="sm" onClick={() => onVerDetalle(drxc)} title="Ver detalle">
              <Eye className="h-4 w-4" />
            </Button>
            {drxc.puede_clasificarse && onClasificar && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onClasificar(drxc)}
                title="Clasificar"
                className="text-blue-600 hover:text-blue-800"
              >
                <Tags className="h-4 w-4" />
              </Button>
            )}
            {drxc.puede_anularse && onAnular && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onAnular(drxc)}
                title="Anular"
                className="text-red-600 hover:text-red-800"
              >
                <XCircle className="h-4 w-4" />
              </Button>
            )}
          </div>
        )
      },
    },
  ]

  const table = useReactTable({
    data,
    columns,
    state: { sorting, globalFilter },
    onSortingChange: setSorting,
    onGlobalFilterChange: setGlobalFilter,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    initialState: { pagination: { pageSize: 15 } },
  })

  return (
    <div className="space-y-4">
      <div className="relative max-w-sm">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Buscar por número, tercero, referencia..."
          value={globalFilter}
          onChange={(e) => setGlobalFilter(e.target.value)}
          className="pl-9"
        />
      </div>

      <div className="border rounded-md">
        <Table>
          <TableHeader>
            {table.getHeaderGroups().map((headerGroup) => (
              <TableRow key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <TableHead key={header.id}>
                    {header.isPlaceholder ? null : flexRender(header.column.columnDef.header, header.getContext())}
                  </TableHead>
                ))}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {loading ? (
              <TableRow>
                <TableCell colSpan={columns.length} className="text-center py-8 text-muted-foreground">
                  Cargando documentos...
                </TableCell>
              </TableRow>
            ) : table.getRowModel().rows.length === 0 ? (
              <TableRow>
                <TableCell colSpan={columns.length} className="text-center py-8 text-muted-foreground">
                  No se encontraron DRXC
                </TableCell>
              </TableRow>
            ) : (
              table.getRowModel().rows.map((row) => (
                <TableRow key={row.id} className="hover:bg-muted/50 cursor-pointer" onClick={() => onVerDetalle(row.original)}>
                  {row.getVisibleCells().map((cell) => (
                    <TableCell key={cell.id}>
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </TableCell>
                  ))}
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      <div className="flex items-center justify-between">
        <span className="text-sm text-muted-foreground">
          {table.getFilteredRowModel().rows.length} documento(s)
        </span>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => table.previousPage()}
            disabled={!table.getCanPreviousPage()}
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <span className="text-sm py-1 px-2">
            Página {table.getState().pagination.pageIndex + 1} de {table.getPageCount()}
          </span>
          <Button
            variant="outline"
            size="sm"
            onClick={() => table.nextPage()}
            disabled={!table.getCanNextPage()}
          >
            <ChevronRight className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  )
}
