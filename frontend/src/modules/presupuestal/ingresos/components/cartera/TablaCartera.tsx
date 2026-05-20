/**
 * Tabla de Cartera de Ingresos
 * Muestra análisis aging de reconocimientos pendientes de recaudo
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
import { Eye, DollarSign, ArrowUpDown, ChevronLeft, ChevronRight, AlertTriangle } from 'lucide-react'
import { EstadoReconocimiento } from '../../types/enums'
import type { IngresoReconocidoList } from '../../types/ingreso-reconocido.types'
import { formatCurrency, formatDate } from '@/lib/utils'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'

interface TablaCarteraProps {
  data: IngresoReconocidoList[]
  loading?: boolean
  onVerDetalle: (reconocimiento: IngresoReconocidoList) => void
  onRegistrarRecaudo?: (reconocimientoId: number) => void
}

export const TablaCartera: React.FC<TablaCarteraProps> = ({
  data,
  loading = false,
  onVerDetalle,
  onRegistrarRecaudo,
}) => {
  const [sorting, setSorting] = React.useState<SortingState>([
    { id: 'dias_vencidos', desc: true }, // Ordenar por más vencidos primero
  ])
  const [globalFilter, setGlobalFilter] = React.useState('')
  const [bucketFilter, setBucketFilter] = React.useState<string>('todos')

  // Función para determinar bucket de aging
  const getAgingBucket = (diasVencidos: number | undefined): string => {
    if (!diasVencidos || diasVencidos <= 0) return 'vigente'
    if (diasVencidos <= 30) return '0-30'
    if (diasVencidos <= 60) return '31-60'
    if (diasVencidos <= 90) return '61-90'
    if (diasVencidos <= 180) return '91-180'
    return '>180'
  }

  // Función para obtener color del bucket
  const getBucketColor = (bucket: string) => {
    switch (bucket) {
      case 'vigente':
        return 'bg-green-100 text-green-800'
      case '0-30':
        return 'bg-yellow-100 text-yellow-800'
      case '31-60':
        return 'bg-orange-100 text-orange-800'
      case '61-90':
        return 'bg-red-100 text-red-800'
      case '91-180':
        return 'bg-red-200 text-red-900'
      case '>180':
        return 'bg-red-300 text-red-950'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  // Función para obtener etiqueta del bucket
  const getBucketLabel = (bucket: string) => {
    switch (bucket) {
      case 'vigente':
        return 'Vigente'
      case '0-30':
        return '0-30 días'
      case '31-60':
        return '31-60 días'
      case '61-90':
        return '61-90 días'
      case '91-180':
        return '91-180 días'
      case '>180':
        return '+180 días'
      default:
        return bucket
    }
  }

  // Filtrar datos por bucket
  const dataFiltrada = React.useMemo(() => {
    if (bucketFilter === 'todos') return data
    if (bucketFilter === 'vencidos') {
      return data.filter((item) => item.esta_vencido)
    }
    return data.filter((item) => {
      const bucket = getAgingBucket(item.dias_vencidos)
      return bucket === bucketFilter
    })
  }, [data, bucketFilter])

  const columns: ColumnDef<IngresoReconocidoList>[] = [
    {
      accessorKey: 'numero_reconocimiento',
      header: ({ column }) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
          className="h-8 px-2"
        >
          Reconocimiento
          <ArrowUpDown className="ml-2 h-3 w-3" />
        </Button>
      ),
      cell: ({ row }) => (
        <span className="font-mono text-sm font-semibold">{row.original.numero_reconocimiento}</span>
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
      accessorKey: 'concepto',
      header: 'Concepto',
      cell: ({ row }) => (
        <div className="max-w-[200px] truncate" title={row.original.concepto}>
          {row.original.concepto}
        </div>
      ),
    },
    {
      accessorKey: 'valor_reconocido',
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
        <div className="text-right">
          <div className="font-semibold">{formatCurrency(parseFloat(row.original.valor_reconocido))}</div>
        </div>
      ),
    },
    {
      accessorKey: 'saldo_por_recaudar',
      header: ({ column }) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
          className="h-8 px-2"
        >
          Saldo Pendiente
          <ArrowUpDown className="ml-2 h-3 w-3" />
        </Button>
      ),
      cell: ({ row }) => {
        const saldo = parseFloat(row.original.saldo_por_recaudar)
        return (
          <div className="text-right">
            <div className="font-semibold">
              {formatCurrency(saldo)}
            </div>
          </div>
        )
      },
    },
    {
      accessorKey: 'fecha_vencimiento',
      header: 'Vencimiento',
      cell: ({ row }) => (
        <div className="text-sm">
          {row.original.fecha_vencimiento ? formatDate(row.original.fecha_vencimiento) : (
            <span className="text-muted-foreground">Sin vencimiento</span>
          )}
        </div>
      ),
    },
    {
      accessorKey: 'dias_vencidos',
      header: ({ column }) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}
          className="h-8 px-2"
        >
          Días Vencido
          <ArrowUpDown className="ml-2 h-3 w-3" />
        </Button>
      ),
      cell: ({ row }) => {
        const diasVencidos = row.original.dias_vencidos || 0
        const estaVencido = row.original.esta_vencido

        if (!estaVencido) {
          return <Badge className="bg-green-100 text-green-800 border-0">Al día</Badge>
        }

        return (
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-red-600" />
            <span className="font-semibold text-red-700">{diasVencidos}</span>
          </div>
        )
      },
    },
    {
      id: 'bucket',
      header: 'Aging',
      cell: ({ row }) => {
        const bucket = getAgingBucket(row.original.dias_vencidos)
        return (
          <Badge className={`${getBucketColor(bucket)} border-0`}>
            {getBucketLabel(bucket)}
          </Badge>
        )
      },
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
          {row.original.puede_recaudarse && onRegistrarRecaudo && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onRegistrarRecaudo(row.original.id)}
              title="Registrar recaudo"
              className="text-green-600 hover:text-green-700"
            >
              <DollarSign className="h-4 w-4" />
            </Button>
          )}
        </div>
      ),
    },
  ]

  const table = useReactTable({
    data: dataFiltrada,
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
        <div className="text-muted-foreground">Cargando cartera...</div>
      </div>
    )
  }

  if (!data || data.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <p className="text-muted-foreground mb-2">No hay cartera pendiente</p>
        <p className="text-xs text-muted-foreground">
          Todos los reconocimientos han sido recaudados completamente
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Filtro por bucket */}
      <div className="flex items-center gap-4">
        <label className="text-sm font-medium">Filtrar por aging:</label>
        <Select value={bucketFilter} onValueChange={setBucketFilter}>
          <SelectTrigger className="w-[200px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="todos">Todos</SelectItem>
            <SelectItem value="vencidos">Solo Vencidos</SelectItem>
            <SelectItem value="vigente">Vigente</SelectItem>
            <SelectItem value="0-30">0-30 días</SelectItem>
            <SelectItem value="31-60">31-60 días</SelectItem>
            <SelectItem value="61-90">61-90 días</SelectItem>
            <SelectItem value="91-180">91-180 días</SelectItem>
            <SelectItem value=">180">&gt;180 días</SelectItem>
          </SelectContent>
        </Select>
        <span className="text-sm text-muted-foreground">
          {dataFiltrada.length} de {data.length} registros
        </span>
      </div>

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
              <TableRow key={row.id} className={row.original.esta_vencido ? 'bg-red-50 dark:bg-red-900/20' : ''}>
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
          de {table.getFilteredRowModel().rows.length} registros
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

export default TablaCartera
