/**
 * Componente de filtros para asientos contables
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

interface AsientoContableFiltersProps {
  filters: {
    numero_asiento: string
    tipo_asiento: string
    estado: string
    fecha_inicio: string
    fecha_fin: string
    creado_por: string
  }
  onFiltersChange: (filters: Record<string, string>) => void
  onReset?: () => void
  className?: string
}

const AsientoContableFilters: React.FC<AsientoContableFiltersProps> = ({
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
      numero_asiento: '',
      tipo_asiento: '',
      estado: '',
      fecha_inicio: '',
      fecha_fin: '',
      creado_por: ''
    })
    onReset?.()
  }

  const getActiveFiltersCount = () => {
    return Object.values(filters).filter(value => 
      value !== undefined && value !== null && value !== ''
    ).length
  }

  const activeFiltersCount = getActiveFiltersCount()

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center space-x-2">
            <Filter className="h-5 w-5" />
            <span>Filtros de Asientos Contables</span>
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
          {/* Número de asiento */}
          <div className="space-y-2">
            <Label htmlFor="numero_asiento">Número de Asiento</Label>
            <Input
              id="numero_asiento"
              placeholder="Ej: AS-001"
              value={filters.numero_asiento}
              onChange={(e) => handleFilterChange('numero_asiento', e.target.value)}
              className="font-mono"
            />
          </div>

          {/* Tipo de asiento */}
          <div className="space-y-2">
            <Label htmlFor="tipo_asiento">Tipo de Asiento</Label>
            <Select
              value={filters.tipo_asiento}
              onValueChange={(value) => handleFilterChange('tipo_asiento', value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Todos los tipos" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">Todos los tipos</SelectItem>
                <SelectItem value="APERTURA">APERTURA</SelectItem>
                <SelectItem value="AJUSTE">AJUSTE</SelectItem>
                <SelectItem value="CIERRE">CIERRE</SelectItem>
                <SelectItem value="DIARIO">DIARIO</SelectItem>
              </SelectContent>
            </Select>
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
                <SelectItem value="BORRADOR">BORRADOR</SelectItem>
                <SelectItem value="REGISTRADO">REGISTRADO</SelectItem>
                <SelectItem value="APROBADO">APROBADO</SelectItem>
                <SelectItem value="ANULADO">ANULADO</SelectItem>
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

export default AsientoContableFilters