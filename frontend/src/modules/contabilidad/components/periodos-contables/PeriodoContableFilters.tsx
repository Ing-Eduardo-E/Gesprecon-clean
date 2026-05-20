/**
 * Componente de filtros para períodos contables
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Label } from '@/components/ui/label'
import { 
  Filter,
  X,
  Calendar,
  User
} from 'lucide-react'
import { cn } from '@/lib/utils'

interface PeriodoContableFiltersProps {
  filters: {
    nombre: string
    estado: string
    fecha_inicio: string
    fecha_fin: string
    creado_por: string
    anio_fiscal: string
  }
  onFiltersChange: (filters: Record<string, string>) => void
  onReset?: () => void
  className?: string
}

const PeriodoContableFilters: React.FC<PeriodoContableFiltersProps> = ({
  filters,
  onFiltersChange,
  onReset,
  className
}) => {
  const handleFilterChange = (field: string, value: string) => {
    onFiltersChange({
      ...filters,
      [field]: value
    })
  }

  const handleReset = () => {
    onFiltersChange({
      nombre: '',
      estado: '',
      fecha_inicio: '',
      fecha_fin: '',
      creado_por: '',
      anio_fiscal: ''
    })
    onReset?.()
  }

  const getActiveFiltersCount = () => {
    return Object.values(filters).filter(value => 
      value !== undefined && value !== null && value !== ''
    ).length
  }

  const activeFiltersCount = getActiveFiltersCount()

  // Generar años fiscales (ejemplo: últimos 5 años y próximos 2)
  const currentYear = new Date().getFullYear()
  const aniosFiscales = []
  for (let i = currentYear - 5; i <= currentYear + 2; i++) {
    aniosFiscales.push(i.toString())
  }

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center space-x-2">
            <Filter className="h-5 w-5" />
            <span>Filtros de Períodos Contables</span>
            {activeFiltersCount > 0 && (
              <Badge variant="secondary" className="text-xs">
                {activeFiltersCount} activos
              </Badge>
            )}
          </CardTitle>
          
          {activeFiltersCount > 0 && (
            <Button
              variant="ghost"
              size="sm"
              onClick={handleReset}
            >
              <X className="h-4 w-4 mr-1" />
              Limpiar
            </Button>
          )}
        </div>
      </CardHeader>
      
      <CardContent>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {/* Nombre del período */}
          <div className="space-y-2">
            <Label htmlFor="nombre">Nombre del Período</Label>
            <Input
              id="nombre"
              placeholder="Ej: Enero 2024"
              value={filters.nombre}
              onChange={(e) => handleFilterChange('nombre', e.target.value)}
            />
          </div>

          {/* Estado */}
          <div className="space-y-2">
            <Label htmlFor="estado">Estado</Label>
            <Select
              value={filters.estado}
              onValueChange={(value) => handleFilterChange('estado', value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Todos los estados" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">Todos los estados</SelectItem>
                <SelectItem value="ABIERTO">ABIERTO</SelectItem>
                <SelectItem value="CERRADO">CERRADO</SelectItem>
                <SelectItem value="BLOQUEADO">BLOQUEADO</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Año fiscal */}
          <div className="space-y-2">
            <Label htmlFor="anio_fiscal">Año Fiscal</Label>
            <Select
              value={filters.anio_fiscal}
              onValueChange={(value) => handleFilterChange('anio_fiscal', value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Todos los años" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">Todos los años</SelectItem>
                {aniosFiscales.map(anio => (
                  <SelectItem key={anio} value={anio}>
                    {anio}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Fecha inicio */}
          <div className="space-y-2">
            <Label htmlFor="fecha_inicio">Fecha Inicio</Label>
            <div className="relative">
              <Calendar className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                id="fecha_inicio"
                type="date"
                placeholder="Fecha inicio"
                value={filters.fecha_inicio}
                onChange={(e) => handleFilterChange('fecha_inicio', e.target.value)}
                className="pl-10"
              />
            </div>
          </div>

          {/* Fecha fin */}
          <div className="space-y-2">
            <Label htmlFor="fecha_fin">Fecha Fin</Label>
            <div className="relative">
              <Calendar className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                id="fecha_fin"
                type="date"
                placeholder="Fecha fin"
                value={filters.fecha_fin}
                onChange={(e) => handleFilterChange('fecha_fin', e.target.value)}
                className="pl-10"
              />
            </div>
          </div>

          {/* Creado por */}
          <div className="space-y-2">
            <Label htmlFor="creado_por">Creado por</Label>
            <div className="relative">
              <User className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                id="creado_por"
                placeholder="Nombre del usuario"
                value={filters.creado_por}
                onChange={(e) => handleFilterChange('creado_por', e.target.value)}
                className="pl-10"
              />
            </div>
          </div>
        </div>

        {/* Filtros rápidos */}
        <div className="mt-6 pt-6 border-t border-gray-200">
          <div className="flex items-center justify-between mb-4">
            <span className="text-sm font-medium text-gray-700">Filtros Rápidos</span>
          </div>
          
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleFilterChange('estado', 'ABIERTO')}
              className={cn(
                filters.estado === 'ABIERTO' && 'bg-green-50 border-green-200 text-green-800'
              )}
            >
              <div className="w-2 h-2 bg-green-500 rounded-full mr-2"></div>
              Abiertos
            </Button>
            
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleFilterChange('estado', 'CERRADO')}
              className={cn(
                filters.estado === 'CERRADO' && 'bg-blue-50 border-blue-200 text-blue-800'
              )}
            >
              <div className="w-2 h-2 bg-blue-500 rounded-full mr-2"></div>
              Cerrados
            </Button>
            
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleFilterChange('estado', 'BLOQUEADO')}
              className={cn(
                filters.estado === 'BLOQUEADO' && 'bg-red-50 border-red-200 text-red-800'
              )}
            >
              <div className="w-2 h-2 bg-red-500 rounded-full mr-2"></div>
              Bloqueados
            </Button>
            
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                const currentYear = new Date().getFullYear()
                handleFilterChange('anio_fiscal', currentYear.toString())
              }}
              className={cn(
                filters.anio_fiscal === currentYear.toString() && 'bg-purple-50 border-purple-200 text-purple-800'
              )}
            >
              Año Actual ({currentYear})
            </Button>
            
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                const currentYear = new Date().getFullYear()
                handleFilterChange('anio_fiscal', (currentYear - 1).toString())
              }}
              className={cn(
                filters.anio_fiscal === (currentYear - 1).toString() && 'bg-purple-50 border-purple-200 text-purple-800'
              )}
            >
              Año Anterior ({currentYear - 1})
            </Button>
          </div>
        </div>

        {/* Resumen de filtros activos */}
        {activeFiltersCount > 0 && (
          <div className="mt-6 pt-6 border-t border-gray-200">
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
    </Card>
  )
}

export default PeriodoContableFilters