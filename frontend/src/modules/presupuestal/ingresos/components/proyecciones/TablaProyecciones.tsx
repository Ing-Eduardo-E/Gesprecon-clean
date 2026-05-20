/**
 * Tabla de Proyecciones de Ingresos
 * Muestra las proyecciones presupuestales vs ejecución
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
import { Eye, Edit, ArrowUpDown, ChevronLeft, ChevronRight, TrendingUp, TrendingDown } from 'lucide-react'
import { EstadoProyeccion } from '../../types/enums'
import type { IngresoProyectadoList } from '../../types/ingreso-proyectado.types'
import { formatCurrency, formatDate } from '@/lib/utils'
import { Progress } from '@/components/ui/progress'

interface TablaProyeccionesProps {
  data: IngresoProyectadoList[]
  loading?: boolean
  onVerDetalle: (proyeccion: IngresoProyectadoList) => void
  onAjustar?: (id: number) => void
}

export const TablaProyecciones: React.FC<TablaProyeccionesProps> = ({
  data,
  loading = false,
  onVerDetalle,
  onAjustar,
}) => {
  const [sorting, setSorting] = React.useState<SortingState>([])
  const [globalFilter, setGlobalFilter] = React.useState('')

  const getEstadoColor = (estado: EstadoProyeccion) => {
    switch (estado) {
      case EstadoProyeccion.PROYECTADO:
        return 'bg-green-100 text-green-800'
      case EstadoProyeccion.AJUSTADO:
        return 'bg-blue-100 text-blue-800'
      case EstadoProyeccion.CERRADO:
        return 'bg-gray-100 text-gray-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  const columns: ColumnDef<IngresoProyectadoList>[] = [
    {
      accessorKey: 'rubro_codigo',
      header: ({ column }) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
          className="h-8 px-2"
        >
          Rubro
          <ArrowUpDown className="ml-2 h-3 w-3" />
        </Button>
      ),
      cell: ({ row }) => (
        <div>
          <div className="font-mono text-sm font-semibold">{row.original.rubro_codigo}</div>
          <div className="text-xs text-muted-foreground line-clamp-1">{row.original.rubro_nombre}</div>
        </div>
      ),
    },
    {
      accessorKey: 'valor_proyectado_actual',
      header: ({ column }) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
          className="h-8 px-2"
        >
          Valor Proyectado
          <ArrowUpDown className="ml-2 h-3 w-3" />
        </Button>
      ),
      cell: ({ row }) => (
        <div className="text-right">
          <div className="font-semibold">{formatCurrency(parseFloat(row.original.valor_proyectado_actual))}</div>
        </div>
      ),
    },
    {
      accessorKey: 'valor_reconocido',
      header: 'Reconocido',
      cell: ({ row }) => (
        <div className="text-right">
          <div className="font-medium text-blue-700">{formatCurrency(parseFloat(row.original.valor_reconocido))}</div>
        </div>
      ),
    },
    {
      accessorKey: 'valor_recaudado',
      header: 'Recaudado',
      cell: ({ row }) => (
        <div className="text-right">
          <div className="font-medium text-green-700">{formatCurrency(parseFloat(row.original.valor_recaudado))}</div>
        </div>
      ),
    },
    {
      id: 'ejecucion',
      header: 'Ejecución',
      cell: ({ row }) => {
        const proyectado = parseFloat(row.original.valor_proyectado_actual)
        const reconocido = parseFloat(row.original.valor_reconocido)
        const porcentaje = proyectado > 0 ? (reconocido / proyectado) * 100 : 0
        const color = porcentaje >= 90 ? 'bg-green-500' : porcentaje >= 60 ? 'bg-yellow-500' : 'bg-red-500'

        return (
          <div className="space-y-1 min-w-[120px]">
            <div className="flex items-center justify-between text-xs">
              <span>{porcentaje.toFixed(1)}%</span>
              {porcentaje >= 100 ? (
                <TrendingUp className="h-3 w-3 text-green-600" />
              ) : (
                <TrendingDown className="h-3 w-3 text-yellow-600" />
              )}
            </div>
            <Progress value={Math.min(porcentaje, 100)} className="h-2" indicatorClassName={color} />
          </div>
        )
      },
    },
    {
      accessorKey: 'saldo_por_reconocer',
      header: 'Saldo',
      cell: ({ row }) => {
        const saldo = parseFloat(row.original.saldo_por_reconocer)
        return (
          <div className="text-right">
            <div className="font-medium">
              {formatCurrency(saldo)}
            </div>
          </div>
        )
      },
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
          {row.original.estado === EstadoProyeccion.PROYECTADO && onAjustar && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onAjustar(row.original.id)}
              title="Ajustar proyección"
              className="text-blue-600 hover:text-blue-700"
            >
              <Edit className="h-4 w-4" />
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
        <div className="text-muted-foreground">Cargando proyecciones...</div>
      </div>
    )
  }

  if (!data || data.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <p className="text-muted-foreground mb-2">No se encontraron proyecciones</p>
        <p className="text-xs text-muted-foreground">
          Las proyecciones se crean desde el presupuesto de ingresos
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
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

      <div className="flex items-center justify-between">
        <div className="text-sm text-muted-foreground">
          Mostrando {table.getState().pagination.pageIndex * table.getState().pagination.pageSize + 1} a{' '}
          {Math.min(
            (table.getState().pagination.pageIndex + 1) * table.getState().pagination.pageSize,
            table.getFilteredRowModel().rows.length
          )}{' '}
          de {table.getFilteredRowModel().rows.length} proyecciones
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

export default TablaProyecciones
