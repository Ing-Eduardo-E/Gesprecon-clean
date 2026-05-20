import React, { memo } from 'react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/theme'

interface CDPTablePaginationProps {
  page: number
  pageSize: number
  setPageSize: (size: number) => void
  total: number
  cdpsFiltrados: unknown[]
  loading: boolean
  onPageChange: (page: number) => void
  pageSizeOptions?: number[]
}

export const CDPTablePagination: React.FC<CDPTablePaginationProps> = ({
  page,
  pageSize,
  setPageSize,
  total,
  cdpsFiltrados,
  loading,
  onPageChange,
  pageSizeOptions = [10, 20, 50, 100]
}) => {
  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  return (
    <div className="flex flex-col md:flex-row items-center justify-between mt-3 text-[11px] text-pres-text gap-2 transition-colors">
      <div>
        Página {page} de {totalPages} · {cdpsFiltrados.length} registros mostrados
      </div>
      <div className="flex gap-2 items-center">
        <Button
          variant="outline"
          size="sm"
          disabled={page === 1 || loading}
          onClick={() => onPageChange(Math.max(1, page - 1))}
          className="h-6 px-2 border-pres-border text-pres-text hover:bg-pres-bg-inset transition-colors"
        >
          Anterior
        </Button>
        <input
          type="number"
          min={1}
          max={totalPages}
          value={page}
          onChange={e => {
            const val = Number(e.target.value)
            if (val >= 1 && val <= totalPages) onPageChange(val)
          }}
          className={cn(
            'w-10 h-6 border rounded text-center text-xs mx-1 transition-colors',
            'bg-pres-bg-card border-pres-border text-pres-text'
          )}
          disabled={loading}
          title="Número de página"
          placeholder="Página"
        />
        <Button
          variant="outline"
          size="sm"
          disabled={page >= totalPages || loading}
          onClick={() => onPageChange(Math.min(totalPages, page + 1))}
          className="h-6 px-2 border-pres-border text-pres-text hover:bg-pres-bg-inset transition-colors"
        >
          Siguiente
        </Button>
        <span className="ml-2">Registros por página:</span>
        <select
          value={pageSize}
          onChange={e => {
            const size = Number(e.target.value)
            setPageSize(size)
          }}
          className={cn(
            'h-6 text-xs border rounded px-1 transition-colors',
            'bg-pres-bg-card border-pres-border text-pres-text'
          )}
          disabled={loading}
          title="Seleccionar cantidad de registros por página"
        >
          {pageSizeOptions.map(size => (
            <option key={size} value={size}>{size}</option>
          ))}
        </select>
      </div>
    </div>
  )
}

export default memo(CDPTablePagination)