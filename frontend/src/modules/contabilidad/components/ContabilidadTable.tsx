/**
 * Tabla base con filtros comunes para el módulo de contabilidad
 */

import React, { useState } from 'react'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { 
  ChevronLeft, 
  ChevronRight, 
  Search,
  Filter,
  Download,
  RefreshCw
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useContabilidadTheme } from '../contexts/ContabilidadThemeContext'

interface Column<T> {
  key: keyof T
  title: string
  sortable?: boolean
  render?: (value: unknown, row: T) => React.ReactNode
  className?: string
}

interface ContabilidadTableProps<T> {
  data: T[]
  columns: Column<T>[]
  loading?: boolean
  pagination?: {
    page: number
    pageSize: number
    total: number
    totalPages: number
    onPageChange: (page: number) => void
    onPageSizeChange: (pageSize: number) => void
  }
  filters?: {
    search: string
    onSearchChange: (search: string) => void
    placeholder?: string
  }
  actions?: {
    onRefresh?: () => void
    onExport?: () => void
    onFilter?: () => void
  }
  selection?: {
    selectedRows: T[]
    onSelectionChange: (selectedRows: T[]) => void
  }
  className?: string
  emptyMessage?: string
}

function ContabilidadTable<T extends Record<string, unknown>>({
  data,
  columns,
  loading = false,
  pagination,
  filters,
  actions,
  selection,
  className,
  emptyMessage = 'No hay datos disponibles'
}: ContabilidadTableProps<T>) {
  useContabilidadTheme()

  const [sortConfig, setSortConfig] = useState<{
    key: keyof T
    direction: 'asc' | 'desc'
  } | null>(null)

  const handleSort = (key: keyof T) => {
    let direction: 'asc' | 'desc' = 'asc'
    if (sortConfig && sortConfig.key === key && sortConfig.direction === 'asc') {
      direction = 'desc'
    }
    setSortConfig({ key, direction })
  }

  const sortedData = React.useMemo(() => {
    if (!sortConfig) return data

    return [...data].sort((a, b) => {
      const aValue = a[sortConfig.key]
      const bValue = b[sortConfig.key]

      if (aValue === null || aValue === undefined) return 1
      if (bValue === null || bValue === undefined) return -1

      if (aValue < bValue) {
        return sortConfig.direction === 'asc' ? -1 : 1
      }
      if (aValue > bValue) {
        return sortConfig.direction === 'asc' ? 1 : -1
      }
      return 0
    })
  }, [data, sortConfig])

  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      selection?.onSelectionChange(data)
    } else {
      selection?.onSelectionChange([])
    }
  }

  const handleSelectRow = (row: T, checked: boolean) => {
    if (!selection) return

    const newSelection = checked
      ? [...selection.selectedRows, row]
      : selection.selectedRows.filter(r => r !== row)

    selection.onSelectionChange(newSelection)
  }

  const isRowSelected = (row: T) => {
    return selection?.selectedRows.some(r => r === row) || false
  }

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>
            {selection && selection.selectedRows.length > 0 && (
              <Badge variant="secondary" className="mr-2">
                {selection.selectedRows.length} seleccionados
              </Badge>
            )}
            {data.length} registros
          </CardTitle>
          
          <div className="flex items-center space-x-2">
            {filters && (
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-[var(--cont-textMuted)]" />
                <Input
                  placeholder={filters.placeholder || 'Buscar...'}
                  value={filters.search}
                  onChange={(e) => filters.onSearchChange(e.target.value)}
                  className="pl-10 w-64"
                />
              </div>
            )}
            
            {actions && (
              <>
                {actions.onFilter && (
                  <Button variant="outline" size="sm" onClick={actions.onFilter}>
                    <Filter className="h-4 w-4 mr-2" />
                    Filtros
                  </Button>
                )}
                
                {actions.onExport && (
                  <Button variant="outline" size="sm" onClick={actions.onExport}>
                    <Download className="h-4 w-4 mr-2" />
                    Exportar
                  </Button>
                )}
                
                {actions.onRefresh && (
                  <Button variant="outline" size="sm" onClick={actions.onRefresh}>
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Actualizar
                  </Button>
                )}
              </>
            )}
          </div>
        </div>
      </CardHeader>
      
      <CardContent>
        {loading ? (
          <div className="flex items-center justify-center py-8">
            <RefreshCw className="h-6 w-6 animate-spin text-[var(--cont-textMuted)]" />
            <span className="ml-2 text-[var(--cont-textMuted)]">Cargando...</span>
          </div>
        ) : data.length === 0 ? (
          <div className="text-center py-8 text-[var(--cont-textMuted)]">
            {emptyMessage}
          </div>
        ) : (
          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  {selection && (
                    <TableHead className="w-12">
                      <input
                        type="checkbox"
                        checked={selection.selectedRows.length === data.length}
                        onChange={(e) => handleSelectAll(e.target.checked)}
                        className="rounded"
                        aria-label="Seleccionar todos los registros"
                      />
                    </TableHead>
                  )}
                  
                  {columns.map((column) => (
                    <TableHead key={String(column.key)} className={column.className}>
                      {column.sortable ? (
                        <button
                          onClick={() => handleSort(column.key)}
                          className="flex items-center space-x-1 hover:text-[var(--cont-text)]"
                        >
                          <span>{column.title}</span>
                          {sortConfig?.key === column.key && (
                            <span className="text-xs">
                              {sortConfig.direction === 'asc' ? '↑' : '↓'}
                            </span>
                          )}
                        </button>
                      ) : (
                        column.title
                      )}
                    </TableHead>
                  ))}
                </TableRow>
              </TableHeader>
              
              <TableBody>
                {sortedData.map((row, index) => (
                  <TableRow key={index}>
                    {selection && (
                      <TableCell>
                        <input
                          type="checkbox"
                          checked={isRowSelected(row)}
                          onChange={(e) => handleSelectRow(row, e.target.checked)}
                          className="rounded"
                          aria-label={`Seleccionar fila ${index + 1}`}
                        />
                      </TableCell>
                    )}
                    
                    {columns.map((column) => (
                      <TableCell key={String(column.key)} className={column.className}>
                        {column.render 
                          ? column.render(row[column.key], row)
                          : String(row[column.key] || '')
                        }
                      </TableCell>
                    ))}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
        
        {/* Paginación */}
        {pagination && (
          <div className="flex items-center justify-between mt-4">
            <div className="flex items-center space-x-2">
              <span className="text-sm text-[var(--cont-textMuted)]">
                Mostrando {(pagination.page - 1) * pagination.pageSize + 1} -{' '}
                {Math.min(pagination.page * pagination.pageSize, pagination.total)} de{' '}
                {pagination.total} registros
              </span>
              
              <select
                value={pagination.pageSize}
                onChange={(e) => pagination.onPageSizeChange(Number(e.target.value))}
                className="border border-[var(--cont-border)] rounded px-2 py-1 text-sm bg-[var(--cont-background)] text-[var(--cont-text)]"
                aria-label="Registros por página"
              >
                <option value={10}>10</option>
                <option value={25}>25</option>
                <option value={50}>50</option>
                <option value={100}>100</option>
              </select>
            </div>
            
            <div className="flex items-center space-x-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => pagination.onPageChange(pagination.page - 1)}
                disabled={pagination.page === 1}
              >
                <ChevronLeft className="h-4 w-4" />
              </Button>
              
              <span className="text-sm text-[var(--cont-textMuted)]">
                Página {pagination.page} de {pagination.totalPages}
              </span>
              
              <Button
                variant="outline"
                size="sm"
                onClick={() => pagination.onPageChange(pagination.page + 1)}
                disabled={pagination.page === pagination.totalPages}
              >
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default ContabilidadTable