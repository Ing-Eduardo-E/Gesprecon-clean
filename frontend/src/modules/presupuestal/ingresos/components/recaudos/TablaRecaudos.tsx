/**
 * Tabla de Recaudos de Ingresos
 * Muestra todos los recaudos registrados con acciones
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
import { Eye, XCircle, CheckCircle2, ArrowUpDown, ChevronLeft, ChevronRight } from 'lucide-react'
import { EstadoRecaudo, MedioPago } from '../../types/enums'
import type { IngresoRecaudadoList } from '../../types/ingreso-recaudado.types'
import { formatearMoneda, formatearFecha } from '@/lib/utils/formatters'

interface TablaRecaudosProps {
  data: IngresoRecaudadoList[]
  loading?: boolean
  onVerDetalle: (recaudo: IngresoRecaudadoList) => void
  onAnular?: (recaudo: IngresoRecaudadoList) => void
  onConciliar?: (recaudo: IngresoRecaudadoList) => void
}

export const TablaRecaudos: React.FC<TablaRecaudosProps> = ({
  data,
  loading = false,
  onVerDetalle,
  onAnular,
  onConciliar,
}) => {
  const [sorting, setSorting] = React.useState<SortingState>([])
  const [globalFilter, setGlobalFilter] = React.useState('')

  // Función para obtener color del badge de estado
  const getEstadoColor = (estado: EstadoRecaudo) => {
    switch (estado) {
      case EstadoRecaudo.RECAUDADO:
        return 'bg-blue-100 text-blue-800'
      case EstadoRecaudo.CONCILIADO:
        return 'bg-green-100 text-green-800'
      case EstadoRecaudo.ANULADO:
        return 'bg-red-100 text-red-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  // Función para obtener color del badge de medio de pago
  const getMedioPagoColor = (medio: MedioPago) => {
    switch (medio) {
      case MedioPago.EFECTIVO:
        return 'bg-green-100 text-green-800'
      case MedioPago.TRANSFERENCIA:
        return 'bg-blue-100 text-blue-800'
      case MedioPago.CHEQUE:
        return 'bg-purple-100 text-purple-800'
      case MedioPago.PSE:
        return 'bg-indigo-100 text-indigo-800'
      case MedioPago.DATAFONO:
        return 'bg-cyan-100 text-cyan-800'
      case MedioPago.CONSIGNACION:
        return 'bg-teal-100 text-teal-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  const columns: ColumnDef<IngresoRecaudadoList>[] = [
    {
      accessorKey: 'numero_recaudo',
      header: ({ column }) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
          className="h-8 px-2"
        >
          Número Recaudo
          <ArrowUpDown className="ml-2 h-3 w-3" />
        </Button>
      ),
      cell: ({ row }) => (
        <span className="font-mono text-sm font-semibold">{row.original.numero_recaudo}</span>
      ),
    },
    {
      accessorKey: 'reconocimiento_numero',
      header: 'Reconocimiento',
      cell: ({ row }) => (
        <span className="font-mono text-sm text-blue-600 hover:underline cursor-pointer">
          {row.original.reconocimiento_numero}
        </span>
      ),
    },
    {
      id: 'tercero',
      accessorFn: (row) => `${row.tercero_nombre} - ${row.tercero_nit}`,
      header: 'Tercero',
      cell: ({ row }) => (
        <div>
          <div className="font-medium text-sm">{row.original.tercero_nombre}</div>
          <div className="text-xs text-muted-foreground">NIT: {row.original.tercero_nit}</div>
        </div>
      ),
    },
    {
      accessorKey: 'valor_recaudado',
      header: ({ column }) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
          className="h-8 px-2"
        >
          Valor Recaudado
          <ArrowUpDown className="ml-2 h-3 w-3" />
        </Button>
      ),
      cell: ({ row }) => (
        <span className="text-right font-mono font-semibold">
          {formatearMoneda(parseFloat(row.original.valor_recaudado))}
        </span>
      ),
    },
    {
      accessorKey: 'medio_pago',
      header: 'Medio de Pago',
      cell: ({ row }) => (
        <Badge className={`${getMedioPagoColor(row.original.medio_pago)} border-0`}>
          {row.original.medio_pago_display}
        </Badge>
      ),
    },
    {
      id: 'banco_transaccion',
      header: 'Banco / Transacción',
      cell: ({ row }) => {
        if (!row.original.banco && !row.original.numero_transaccion) {
          return <span className="text-muted-foreground text-xs">N/A</span>
        }
        return (
          <div className="text-xs">
            {row.original.banco && <div className="font-medium">{row.original.banco}</div>}
            {row.original.numero_transaccion && (
              <div className="text-muted-foreground">{row.original.numero_transaccion}</div>
            )}
          </div>
        )
      },
    },
    {
      accessorKey: 'fecha_recaudo',
      header: 'Fecha Recaudo',
      cell: ({ row }) => formatearFecha(row.original.fecha_recaudo),
    },
    {
      accessorKey: 'estado',
      header: 'Estado',
      cell: ({ row }) => (
        <Badge className={`${getEstadoColor(row.original.estado)} border-0`}>
          {row.original.estado_display}
        </Badge>
      ),
    },
    {
      id: 'acciones',
      header: 'Acciones',
      cell: ({ row }) => (
        <div className="flex items-center gap-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onVerDetalle(row.original)}
            title="Ver detalle"
          >
            <Eye className="h-4 w-4" />
          </Button>
          {row.original.estado === EstadoRecaudo.RECAUDADO && onConciliar && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onConciliar(row.original)}
              title="Conciliar recaudo"
              className="text-green-600 hover:text-green-700"
            >
              <CheckCircle2 className="h-4 w-4" />
            </Button>
          )}
          {row.original.puede_anularse && onAnular && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onAnular(row.original)}
              title="Anular recaudo"
              className="text-red-600 hover:text-red-700"
            >
              <XCircle className="h-4 w-4" />
            </Button>
          )}
        </div>
      ),
    },
  ]

  const table = useReactTable({
    data,
    columns,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    onSortingChange: setSorting,
    onGlobalFilterChange: setGlobalFilter,
    state: {
      sorting,
      globalFilter,
    },
    initialState: {
      pagination: {
        pageSize: 10,
      },
    },
  })

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="text-muted-foreground">Cargando recaudos...</div>
      </div>
    )
  }

  if (!data || data.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <p className="text-muted-foreground mb-2">No se encontraron recaudos</p>
        <p className="text-xs text-muted-foreground">
          Los recaudos aparecerán aquí cuando se registren pagos
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Tabla */}
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            {table.getHeaderGroups().map((headerGroup) => (
              <TableRow key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <TableHead key={header.id}>
                    {header.isPlaceholder
                      ? null
                      : flexRender(header.column.columnDef.header, header.getContext())}
                  </TableHead>
                ))}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {table.getRowModel().rows.map((row) => (
              <TableRow key={row.id}>
                {row.getVisibleCells().map((cell) => (
                  <TableCell key={cell.id}>
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      {/* Paginación */}
      <div className="flex items-center justify-between">
        <div className="text-sm text-muted-foreground">
          Mostrando {table.getState().pagination.pageIndex * table.getState().pagination.pageSize + 1} a{' '}
          {Math.min(
            (table.getState().pagination.pageIndex + 1) * table.getState().pagination.pageSize,
            table.getFilteredRowModel().rows.length
          )}{' '}
          de {table.getFilteredRowModel().rows.length} recaudos
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => table.previousPage()}
            disabled={!table.getCanPreviousPage()}
          >
            <ChevronLeft className="h-4 w-4 mr-1" />
            Anterior
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => table.nextPage()}
            disabled={!table.getCanNextPage()}
          >
            Siguiente
            <ChevronRight className="h-4 w-4 ml-1" />
          </Button>
        </div>
      </div>
    </div>
  )
}

export default TablaRecaudos
