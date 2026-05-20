import {
  useReactTable,
  getCoreRowModel,
  flexRender,
  createColumnHelper,
  type PaginationState,
} from '@tanstack/react-table'
import { Pencil, Trash2 } from 'lucide-react'
import { cn } from '@/shared/lib/cn'
import { usePermiso } from '@/shared/hooks/usePermiso'
import type { Cliente } from '../types'

const col = createColumnHelper<Cliente>()

const TIPO_LABEL: Record<string, string> = {
  CC: 'Cédula', TI: 'T.I.', PAS: 'Pasaporte', CE: 'C.E.',
  DNI: 'DNI', RUT: 'RUT', NIT: 'NIT', OTRO: 'Otro',
}

interface Props {
  clientes:   Cliente[]
  totalCount: number
  pagination: PaginationState
  onPaginationChange: (p: PaginationState) => void
  onEdit:   (c: Cliente) => void
  onDelete: (c: Cliente) => void
  isLoading?: boolean
}

export function ClientesTable({
  clientes, totalCount, pagination, onPaginationChange, onEdit, onDelete, isLoading,
}: Props) {
  const puedeEditar  = usePermiso('comercial.clientes.crear')

  const columns = [
    col.accessor('numero_identificacion', {
      header: 'Identificación',
      cell:   (info) => (
        <span className="font-mono text-xs">
          {TIPO_LABEL[info.row.original.tipo_identificacion] ?? ''}{' '}
          {info.getValue()}
        </span>
      ),
    }),
    col.accessor('nombre', {
      header: 'Nombre',
      cell:   (info) => (
        <span className="font-medium text-neutral-900">
          {info.getValue()} {info.row.original.apellido ?? ''}
        </span>
      ),
    }),
    col.accessor('email',    { header: 'Correo' }),
    col.accessor('telefono', { header: 'Teléfono' }),
    col.accessor('activo', {
      header: 'Estado',
      cell:   (info) => (
        <span className={cn(
          'inline-flex rounded-full px-2 py-0.5 text-xs font-medium',
          info.getValue()
            ? 'bg-success-100 text-success-700'
            : 'bg-neutral-100 text-neutral-500',
        )}>
          {info.getValue() ? 'Activo' : 'Inactivo'}
        </span>
      ),
    }),
    col.display({
      id:   'acciones',
      header: '',
      cell: ({ row }) => puedeEditar ? (
        <div className="flex items-center justify-end gap-2">
          <button
            type="button"
            onClick={() => onEdit(row.original)}
            className="rounded p-1 text-neutral-400 hover:bg-neutral-100 hover:text-neutral-700"
            aria-label="Editar cliente"
          >
            <Pencil className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => onDelete(row.original)}
            className="rounded p-1 text-neutral-400 hover:bg-red-50 hover:text-red-600"
            aria-label="Eliminar cliente"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      ) : null,
    }),
  ]

  const pageCount = Math.ceil(totalCount / pagination.pageSize)

  const table = useReactTable({
    data:              clientes,
    columns,
    pageCount,
    state:             { pagination },
    onPaginationChange: (updater) => {
      const next = typeof updater === 'function' ? updater(pagination) : updater
      onPaginationChange(next)
    },
    manualPagination:  true,
    getCoreRowModel:   getCoreRowModel(),
  })

  if (isLoading) {
    return (
      <div className="rounded-lg border border-neutral-200 bg-white">
        <div className="space-y-3 p-6">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="h-10 animate-pulse rounded bg-neutral-100" />
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white">
      <table className="w-full text-sm">
        <thead className="border-b border-neutral-200 bg-neutral-50">
          {table.getHeaderGroups().map((hg) => (
            <tr key={hg.id}>
              {hg.headers.map((h) => (
                <th key={h.id} className="px-4 py-3 text-left font-medium text-neutral-500">
                  {flexRender(h.column.columnDef.header, h.getContext())}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody className="divide-y divide-neutral-100">
          {table.getRowModel().rows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="py-12 text-center text-neutral-400">
                No se encontraron clientes
              </td>
            </tr>
          ) : (
            table.getRowModel().rows.map((row) => (
              <tr key={row.id} className="hover:bg-neutral-50">
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id} className="px-4 py-3 text-neutral-700">
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>

      {/* Paginación */}
      <div className="flex items-center justify-between border-t border-neutral-200 px-4 py-3">
        <span className="text-xs text-neutral-500">
          {totalCount} resultado{totalCount !== 1 ? 's' : ''}
        </span>
        <div className="flex items-center gap-2">
          <button
            onClick={() => table.previousPage()}
            disabled={!table.getCanPreviousPage()}
            className="rounded px-2 py-1 text-xs text-neutral-600 disabled:opacity-40 hover:bg-neutral-100"
          >
            ← Anterior
          </button>
          <span className="text-xs text-neutral-600">
            {pagination.pageIndex + 1} / {Math.max(pageCount, 1)}
          </span>
          <button
            onClick={() => table.nextPage()}
            disabled={!table.getCanNextPage()}
            className="rounded px-2 py-1 text-xs text-neutral-600 disabled:opacity-40 hover:bg-neutral-100"
          >
            Siguiente →
          </button>
        </div>
      </div>
    </div>
  )
}
