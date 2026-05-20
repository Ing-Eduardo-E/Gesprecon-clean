/**
 * Tabla de Reintegros de Ingresos
 * Muestra todos los reintegros con acciones según estado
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
import { Eye, CheckCircle2, CreditCard, XCircle, Ban, ArrowUpDown, ChevronLeft, ChevronRight, Search } from 'lucide-react'
import {
  EstadoReintegroColors,
  MotivoReintegroLabels,
  type ReintegroIngreso,
} from '../../types/reintegro.types'
import { formatearMoneda, formatearFecha } from '@/lib/utils/formatters'

interface ReintegrosTableProps {
  data: ReintegroIngreso[]
  loading?: boolean
  onVerDetalle: (reintegro: ReintegroIngreso) => void
  onAprobar?: (reintegro: ReintegroIngreso) => void
  onPagar?: (reintegro: ReintegroIngreso) => void
  onRechazar?: (reintegro: ReintegroIngreso) => void
  onAnular?: (reintegro: ReintegroIngreso) => void
}

export const ReintegrosTable: React.FC<ReintegrosTableProps> = ({
  data,
  loading = false,
  onVerDetalle,
  onAprobar,
  onPagar,
  onRechazar,
  onAnular,
}) => {
  const [sorting, setSorting] = React.useState<SortingState>([])
  const [globalFilter, setGlobalFilter] = React.useState('')

  const columns: ColumnDef<ReintegroIngreso>[] = [
    {
      accessorKey: 'numero_reintegro',
      header: ({ column }) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
          className="h-8 px-2"
        >
          Número
          <ArrowUpDown className="ml-2 h-3 w-3" />
        </Button>
      ),
      cell: ({ row }) => (
        <span className="font-mono text-sm font-semibold">{row.original.numero_reintegro}</span>
      ),
    },
    {
      accessorKey: 'fecha_solicitud',
      header: 'Fecha',
      cell: ({ row }) => formatearFecha(row.original.fecha_solicitud),
    },
    {
      accessorKey: 'recaudo_numero',
      header: 'Recaudo',
      cell: ({ row }) => (
        <span className="font-mono text-sm text-blue-600">{row.original.recaudo_numero}</span>
      ),
    },
    {
      accessorKey: 'beneficiario_nombre',
      header: 'Beneficiario',
      cell: ({ row }) => (
        <div className="max-w-[200px]">
          <div className="text-sm font-medium truncate">{row.original.beneficiario_nombre}</div>
          <div className="text-xs text-muted-foreground">{row.original.beneficiario_nit}</div>
        </div>
      ),
    },
    {
      accessorKey: 'rubro_nombre',
      header: 'Rubro',
      cell: ({ row }) => (
        <div className="max-w-[180px]">
          <div className="text-xs font-mono text-muted-foreground">{row.original.rubro_codigo}</div>
          <div className="text-sm truncate">{row.original.rubro_nombre}</div>
        </div>
      ),
    },
    {
      accessorKey: 'valor_reintegro',
      header: ({ column }) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
          className="h-8 px-2"
        >
          Valor
          <ArrowUpDown className="ml-2 h-3 w-3" />
        </Button>
      ),
      cell: ({ row }) => (
        <span className="font-semibold text-right block">
          {formatearMoneda(Number(row.original.valor_reintegro))}
        </span>
      ),
    },
    {
      accessorKey: 'motivo',
      header: 'Motivo',
      cell: ({ row }) => (
        <span className="text-sm">{MotivoReintegroLabels[row.original.motivo]}</span>
      ),
    },
    {
      accessorKey: 'estado',
      header: 'Estado',
      cell: ({ row }) => (
        <Badge className={EstadoReintegroColors[row.original.estado]}>
          {row.original.estado_display}
        </Badge>
      ),
    },
    {
      id: 'acciones',
      header: 'Acciones',
      cell: ({ row }) => {
        const r = row.original
        return (
          <div className="flex gap-1">
            <Button variant="ghost" size="sm" onClick={() => onVerDetalle(r)} title="Ver detalle">
              <Eye className="h-4 w-4" />
            </Button>
            {r.puede_aprobarse && onAprobar && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onAprobar(r)}
                title="Aprobar"
                className="text-blue-600 hover:text-blue-700"
              >
                <CheckCircle2 className="h-4 w-4" />
              </Button>
            )}
            {r.puede_pagarse && onPagar && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onPagar(r)}
                title="Registrar pago"
                className="text-green-600 hover:text-green-700"
              >
                <CreditCard className="h-4 w-4" />
              </Button>
            )}
            {r.puede_aprobarse && onRechazar && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onRechazar(r)}
                title="Rechazar"
                className="text-red-600 hover:text-red-700"
              >
                <XCircle className="h-4 w-4" />
              </Button>
            )}
            {r.puede_anularse && onAnular && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onAnular(r)}
                title="Anular"
                className="text-gray-600 hover:text-gray-700"
              >
                <Ban className="h-4 w-4" />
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
    initialState: { pagination: { pageSize: 10 } },
  })

  return (
    <div className="space-y-4">
      <div className="relative max-w-sm">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Buscar reintegros..."
          value={globalFilter}
          onChange={(e) => setGlobalFilter(e.target.value)}
          className="pl-9"
        />
      </div>

      <div className="rounded-md border">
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
                  Cargando reintegros...
                </TableCell>
              </TableRow>
            ) : table.getRowModel().rows.length === 0 ? (
              <TableRow>
                <TableCell colSpan={columns.length} className="text-center py-8 text-muted-foreground">
                  No hay reintegros registrados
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

      {/* Paginación */}
      <div className="flex items-center justify-between">
        <div className="text-sm text-muted-foreground">
          {table.getFilteredRowModel().rows.length} reintegro(s)
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => table.previousPage()}
            disabled={!table.getCanPreviousPage()}
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <span className="text-sm">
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
