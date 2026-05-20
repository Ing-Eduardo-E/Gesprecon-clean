/**
 * Componente de filtros base para el módulo de contabilidad
 */

import React, { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import {
  Filter,
  X,
  ChevronDown,
  Search
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { toISODateString } from '@/utils/dateUtils'

interface FilterOption {
  value: string
  label: string
  count?: number
}

interface FilterGroup {
  key: string
  title: string
  type: 'select' | 'multiselect' | 'date' | 'daterange' | 'text' | 'number'
  options?: FilterOption[]
  placeholder?: string
  value?: string | string[] | Date | DateRange
  onChange?: (value: unknown) => void
}

interface DateRange {
  start: Date
  end: Date
}

interface ContabilidadFiltersProps {
  filters: FilterGroup[]
  onFiltersChange: (filters: Record<string, unknown>) => void
  onReset?: () => void
  className?: string
  collapsible?: boolean
  defaultExpanded?: boolean
}

const ContabilidadFilters: React.FC<ContabilidadFiltersProps> = ({
  filters,
  onFiltersChange,
  onReset,
  className,
  collapsible = true,
  defaultExpanded = false
}) => {
  const [expanded, setExpanded] = useState(defaultExpanded)
  const [activeFilters, setActiveFilters] = useState<Record<string, unknown>>({})

  const handleFilterChange = (key: string, value: unknown) => {
    const newFilters = { ...activeFilters, [key]: value }
    setActiveFilters(newFilters)
    onFiltersChange(newFilters)
  }

  const handleReset = () => {
    setActiveFilters({})
    onFiltersChange({})
    onReset?.()
  }

  const getActiveFiltersCount = () => {
    return Object.values(activeFilters).filter(value => 
      value !== undefined && value !== null && value !== '' && 
      (Array.isArray(value) ? value.length > 0 : true)
    ).length
  }

  const renderFilterInput = (filter: FilterGroup) => {
    const { type, key, placeholder, options, value } = filter

    switch (type) {
      case 'select':
        return (
          <select
            value={(value as string) || ''}
            onChange={(e) => handleFilterChange(key, e.target.value)}
            className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm"
            aria-label={filter.title}
          >
            <option value="">{placeholder || `Seleccionar ${filter.title}`}</option>
            {options?.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
                {option.count !== undefined && ` (${option.count})`}
              </option>
            ))}
          </select>
        )

      case 'multiselect':
        return (
          <div className="space-y-2">
            {options?.map((option) => (
              <label key={option.value} className="flex items-center space-x-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={(value as string[])?.includes(option.value) || false}
                  onChange={(e) => {
                    const currentValues = (value as string[]) || []
                    const newValues = e.target.checked
                      ? [...currentValues, option.value]
                      : currentValues.filter(v => v !== option.value)
                    handleFilterChange(key, newValues)
                  }}
                  className="rounded"
                />
                <span className="text-sm">
                  {option.label}
                  {option.count !== undefined && ` (${option.count})`}
                </span>
              </label>
            ))}
          </div>
        )

      case 'date':
        return (
          <input
            type="date"
            value={toISODateString(value as Date) || ''}
            onChange={(e) => {
              const date = e.target.value ? new Date(e.target.value) : null
              handleFilterChange(key, date)
            }}
            className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm"
            aria-label={filter.title}
          />
        )

      case 'daterange': {
        const range = (value as DateRange) || { start: null, end: null }
        return (
          <div className="space-y-2">
            <div>
              <label className="text-xs text-gray-600">Fecha inicio</label>
              <input
                type="date"
                value={toISODateString(range?.start) || ''}
                onChange={(e) => {
                  const start = e.target.value ? new Date(e.target.value) : null
                  handleFilterChange(key, { ...range, start })
                }}
                className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm"
                aria-label={`${filter.title} - fecha inicio`}
              />
            </div>
            <div>
              <label className="text-xs text-gray-600">Fecha fin</label>
              <input
                type="date"
                value={toISODateString(range?.end) || ''}
                onChange={(e) => {
                  const end = e.target.value ? new Date(e.target.value) : null
                  handleFilterChange(key, { ...range, end })
                }}
                className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm"
                aria-label={`${filter.title} - fecha fin`}
              />
            </div>
          </div>
        )
      }

      case 'text':
        return (
          <div className="relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
            <Input
              type="text"
              value={(value as string) || ''}
              onChange={(e) => handleFilterChange(key, e.target.value)}
              placeholder={placeholder || `Buscar ${filter.title}`}
              className="pl-10"
            />
          </div>
        )

      case 'number':
        return (
          <input
            type="number"
            value={typeof value === 'number' ? value : ''}
            onChange={(e) => handleFilterChange(key, e.target.value ? Number(e.target.value) : null)}
            placeholder={placeholder || `Ingresar ${filter.title}`}
            className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm"
            aria-label={filter.title}
          />
        )

      default:
        return null
    }
  }

  const activeFiltersCount = getActiveFiltersCount()

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader 
        className={cn(
          'cursor-pointer transition-colors hover:bg-gray-50',
          collapsible && 'select-none'
        )}
        onClick={() => collapsible && setExpanded(!expanded)}
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Filter className="h-5 w-5 text-gray-600" />
            <CardTitle className="text-lg">Filtros</CardTitle>
            {activeFiltersCount > 0 && (
              <Badge variant="secondary" className="text-xs">
                {activeFiltersCount} activos
              </Badge>
            )}
          </div>
          
          <div className="flex items-center space-x-2">
            {activeFiltersCount > 0 && (
              <Button
                variant="ghost"
                size="sm"
                onClick={(e) => {
                  e.stopPropagation()
                  handleReset()
                }}
              >
                <X className="h-4 w-4 mr-1" />
                Limpiar
              </Button>
            )}
            
            {collapsible && (
              <ChevronDown 
                className={cn(
                  'h-4 w-4 transition-transform',
                  expanded && 'rotate-180'
                )}
              />
            )}
          </div>
        </div>
      </CardHeader>
      
      {(!collapsible || expanded) && (
        <CardContent className="pt-0">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filters.map((filter) => (
              <div key={filter.key} className="space-y-2">
                <label className="text-sm font-medium text-gray-700">
                  {filter.title}
                </label>
                {renderFilterInput(filter)}
              </div>
            ))}
          </div>
          
          {activeFiltersCount > 0 && (
            <div className="mt-4 pt-4 border-t border-gray-200">
              <div className="flex items-center justify-between">
                <div className="text-sm text-gray-600">
                  {activeFiltersCount} filtro{activeFiltersCount !== 1 ? 's' : ''} aplicado{activeFiltersCount !== 1 ? 's' : ''}
                </div>
                
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleReset}
                >
                  <X className="h-4 w-4 mr-2" />
                  Limpiar todos los filtros
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      )}
    </Card>
  )
}

export default ContabilidadFilters