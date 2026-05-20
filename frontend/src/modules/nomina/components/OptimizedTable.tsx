import React, { useMemo, useCallback, useState } from 'react'
import { ChevronUp, ChevronDown, ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { usePagination, useDebounce } from '../utils/optimization'

interface Column<T> {
  key: keyof T
  title: string
  sortable?: boolean
  filterable?: boolean
  width?: string
  render?: (value: unknown, item: T) => React.ReactNode
}

interface OptimizedTableProps<T> {
  data: T[]
  columns: Column<T>[]
  pageSize?: number
  searchable?: boolean
  filterable?: boolean
  sortable?: boolean
  pagination?: boolean
  className?: string
  onRowClick?: (item: T) => void
  loading?: boolean
  emptyMessage?: string
}

/**
 * Componente de tabla optimizado para manejar grandes volúmenes de datos
 */
export function OptimizedTable<T extends Record<string, unknown>>({
  data,
  columns,
  pageSize = 50,
  searchable = true,
  filterable = true,
  sortable = true,
  pagination = true,
  className = '',
  onRowClick,
  loading = false,
  emptyMessage = 'No hay datos disponibles'
}: OptimizedTableProps<T>) {
  const [searchTerm, setSearchTerm] = useState('')
  const [filters, setFilters] = useState<Record<string, string>>({})
  const [sortConfig, setSortConfig] = useState<{ key: keyof T; direction: 'asc' | 'desc' } | null>(null)
  
  // Debounce para búsqueda
  const debouncedSearch = useDebounce((term: string) => {
    setSearchTerm(term)
  }, 300)
  
  // Paginación optimizada
  const {
    currentPage,
    totalPages,
    nextPage,
    prevPage,
    goToPage
  } = usePagination(data, pageSize)
  
  // Filtrado y ordenamiento optimizados
  const processedData = useMemo(() => {
    let result = [...data]
    
    // Aplicar búsqueda
    if (searchTerm) {
      result = result.filter(item =>
        Object.values(item).some(value =>
          String(value).toLowerCase().includes(searchTerm.toLowerCase())
        )
      )
    }
    
    // Aplicar filtros
    Object.entries(filters).forEach(([key, value]) => {
      if (value) {
        result = result.filter(item =>
          String(item[key]).toLowerCase().includes(value.toLowerCase())
        )
      }
    })
    
    // Aplicar ordenamiento
    if (sortConfig) {
      result.sort((a, b) => {
        const aValue = a[sortConfig.key]
        const bValue = b[sortConfig.key]
        
        if (aValue === undefined || aValue === null) return 1
        if (bValue === undefined || bValue === null) return -1
        
        const comparison = String(aValue).localeCompare(String(bValue))
        return sortConfig.direction === 'asc' ? comparison : -comparison
      })
    }
    
    return result
  }, [data, searchTerm, filters, sortConfig])
  
  // Datos paginados y procesados
  const displayData = useMemo(() => {
    if (!pagination) return processedData
    
    const startIndex = (currentPage - 1) * pageSize
    const endIndex = startIndex + pageSize
    return processedData.slice(startIndex, endIndex)
  }, [processedData, currentPage, pageSize, pagination])
  
  // Manejadores de eventos
  const handleSort = useCallback((key: keyof T) => {
    if (!sortable) return
    
    setSortConfig(prev => {
      if (!prev || prev.key !== key) {
        return { key, direction: 'asc' }
      }
      if (prev.direction === 'asc') {
        return { key, direction: 'desc' }
      }
      return null
    })
  }, [sortable])
  
  const handleFilter = useCallback((key: keyof T, value: string) => {
    setFilters(prev => ({
      ...prev,
      [key]: value
    }))
  }, [])
  
  const handleSearch = useCallback((event: React.ChangeEvent<HTMLInputElement>) => {
    debouncedSearch(event.target.value)
  }, [debouncedSearch])
  
  const handleRowClick = useCallback((item: T) => {
    onRowClick?.(item)
  }, [onRowClick])
  
  // Renderizado de celdas
  const renderCell = useCallback((column: Column<T>, item: T) => {
    const value = item[column.key]
    
    if (column.render) {
      return column.render(value, item)
    }
    
    return String(value || '')
  }, [])
  
  // Renderizado de controles de paginación
  const renderPagination = useCallback(() => {
    if (!pagination || totalPages <= 1) return null
    
    return (
      <div className="flex items-center justify-between px-2 py-4">
        <div className="text-sm text-muted-foreground">
          Mostrando {displayData.length} de {processedData.length} resultados
        </div>
        <div className="flex items-center space-x-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => goToPage(1)}
            disabled={currentPage === 1}
          >
            <ChevronsLeft className="h-4 w-4" />
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={prevPage}
            disabled={currentPage === 1}
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <span className="text-sm font-medium px-2">
            Página {currentPage} de {totalPages}
          </span>
          <Button
            variant="outline"
            size="sm"
            onClick={nextPage}
            disabled={currentPage === totalPages}
          >
            <ChevronRight className="h-4 w-4" />
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => goToPage(totalPages)}
            disabled={currentPage === totalPages}
          >
            <ChevronsRight className="h-4 w-4" />
          </Button>
        </div>
      </div>
    )
  }, [pagination, totalPages, displayData.length, processedData.length, currentPage, goToPage, prevPage, nextPage])
  
  return (
    <Card className={className}>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <span>Tabla de Datos</span>
          {searchable && (
            <div className="flex items-center space-x-2">
              <Input
                placeholder="Buscar..."
                onChange={handleSearch}
                className="w-64"
              />
            </div>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent>
        {/* Filtros */}
        {filterable && (
          <div className="flex items-center space-x-2 mb-4">
            {columns
              .filter(column => column.filterable)
              .map(column => (
                <Input
                  key={String(column.key)}
                  placeholder={`Filtrar por ${column.title}`}
                  onChange={(e) => handleFilter(column.key, e.target.value)}
                  className="w-48"
                />
              ))}
          </div>
        )}
        
        {/* Tabla */}
        <div className="rounded-md border">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b bg-muted/50">
                  {columns.map(column => (
                    <th
                      key={String(column.key)}
                      className="h-12 px-4 text-left align-middle font-medium text-muted-foreground"
                      style={{ width: column.width }}
                    >
                      {column.sortable ? (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="h-auto p-0 font-semibold"
                          onClick={() => handleSort(column.key)}
                        >
                          {column.title}
                          {sortConfig?.key === column.key && (
                            sortConfig.direction === 'asc' ? (
                              <ChevronUp className="ml-2 h-4 w-4" />
                            ) : (
                              <ChevronDown className="ml-2 h-4 w-4" />
                            )
                          )}
                        </Button>
                      ) : (
                        column.title
                      )}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr>
                    <td colSpan={columns.length} className="h-24 text-center">
                      Cargando...
                    </td>
                  </tr>
                ) : displayData.length === 0 ? (
                  <tr>
                    <td colSpan={columns.length} className="h-24 text-center">
                      {emptyMessage}
                    </td>
                  </tr>
                ) : (
                  displayData.map((item, index) => (
                    <tr
                      key={index}
                      className={`border-b transition-colors hover:bg-muted/50 ${
                        onRowClick ? 'cursor-pointer' : ''
                      }`}
                      onClick={() => handleRowClick(item)}
                    >
                      {columns.map(column => (
                        <td key={String(column.key)} className="p-4 align-middle">
                          {renderCell(column, item)}
                        </td>
                      ))}
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
        
        {/* Paginación */}
        {renderPagination()}
      </CardContent>
    </Card>
  )
}

export default OptimizedTable