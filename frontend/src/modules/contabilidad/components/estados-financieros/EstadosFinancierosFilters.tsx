/**
 * Componente de filtros para Estados Financieros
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
  FileText,
  BarChart3
} from 'lucide-react'
import { cn } from '@/lib/utils'

interface EstadosFinancierosFiltersProps {
  filters: {
    tipo_estado: string
    periodo_contable: string
    anio_fiscal: string
    fecha_inicio: string
    fecha_fin: string
    nivel_detalle: string
    metodo_flujo_efectivo: string
    comparar_periodo: boolean
    mostrar_variaciones: boolean
  }
  onFiltersChange: (filters: EstadosFinancierosFiltersProps['filters']) => void
  onReset?: () => void
  className?: string
}

const EstadosFinancierosFilters: React.FC<EstadosFinancierosFiltersProps> = ({
  filters,
  onFiltersChange,
  onReset,
  className
}) => {
  const handleFilterChange = (field: string, value: string | boolean) => {
    onFiltersChange({
      ...filters,
      [field]: value
    })
  }

  const handleReset = () => {
    onFiltersChange({
      tipo_estado: '',
      periodo_contable: '',
      anio_fiscal: '',
      fecha_inicio: '',
      fecha_fin: '',
      nivel_detalle: 'resumido',
      metodo_flujo_efectivo: 'indirecto',
      comparar_periodo: false,
      mostrar_variaciones: true
    })
    onReset?.()
  }

  const getActiveFiltersCount = () => {
    return Object.values(filters).filter(value => 
      value !== undefined && value !== null && value !== '' && value !== false
    ).length
  }

  const activeFiltersCount = getActiveFiltersCount()

  // Generar años fiscales (ejemplo: últimos 5 años y próximos 2)
  const currentYear = new Date().getFullYear()
  const aniosFiscales = []
  for (let i = currentYear - 5; i <= currentYear + 2; i++) {
    aniosFiscales.push(i.toString())
  }

  // Generar períodos contables (ejemplo)
  const periodosContables = [
    { value: 'enero', label: 'Enero' },
    { value: 'febrero', label: 'Febrero' },
    { value: 'marzo', label: 'Marzo' },
    { value: 'abril', label: 'Abril' },
    { value: 'mayo', label: 'Mayo' },
    { value: 'junio', label: 'Junio' },
    { value: 'julio', label: 'Julio' },
    { value: 'agosto', label: 'Agosto' },
    { value: 'septiembre', label: 'Septiembre' },
    { value: 'octubre', label: 'Octubre' },
    { value: 'noviembre', label: 'Noviembre' },
    { value: 'diciembre', label: 'Diciembre' },
    { value: 'trimestre1', label: 'Primer Trimestre' },
    { value: 'trimestre2', label: 'Segundo Trimestre' },
    { value: 'trimestre3', label: 'Tercer Trimestre' },
    { value: 'trimestre4', label: 'Cuarto Trimestre' },
    { value: 'semestre1', label: 'Primer Semestre' },
    { value: 'semestre2', label: 'Segundo Semestre' },
    { value: 'anual', label: 'Anual' }
  ]

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center space-x-2">
            <Filter className="h-5 w-5" />
            <span>Filtros de Estados Financieros</span>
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
          {/* Tipo de Estado Financiero */}
          <div className="space-y-2">
            <Label htmlFor="tipo_estado">Tipo de Estado</Label>
            <Select
              value={filters.tipo_estado}
              onValueChange={(value) => handleFilterChange('tipo_estado', value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Todos los estados" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">Todos los estados</SelectItem>
                <SelectItem value="balance_general">Balance General</SelectItem>
                <SelectItem value="estado_resultados">Estado de Resultados</SelectItem>
                <SelectItem value="estado_cambios_patrimonio">Estado de Cambios en Patrimonio</SelectItem>
                <SelectItem value="estado_flujos_efectivo">Estado de Flujos de Efectivo</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Período Contable */}
          <div className="space-y-2">
            <Label htmlFor="periodo_contable">Período Contable</Label>
            <Select
              value={filters.periodo_contable}
              onValueChange={(value) => handleFilterChange('periodo_contable', value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Todos los períodos" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">Todos los períodos</SelectItem>
                {periodosContables.map(periodo => (
                  <SelectItem key={periodo.value} value={periodo.value}>
                    {periodo.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Año Fiscal */}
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

          {/* Nivel de Detalle */}
          <div className="space-y-2">
            <Label htmlFor="nivel_detalle">Nivel de Detalle</Label>
            <Select
              value={filters.nivel_detalle}
              onValueChange={(value) => handleFilterChange('nivel_detalle', value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Nivel de detalle" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="resumido">Resumido</SelectItem>
                <SelectItem value="detallado">Detallado</SelectItem>
                <SelectItem value="completo">Completo</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Método Flujo de Efectivo (solo para Estado de Flujos) */}
          <div className="space-y-2">
            <Label htmlFor="metodo_flujo_efectivo">Método Flujo de Efectivo</Label>
            <Select
              value={filters.metodo_flujo_efectivo}
              onValueChange={(value) => handleFilterChange('metodo_flujo_efectivo', value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Método" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="indirecto">Método Indirecto</SelectItem>
                <SelectItem value="directo">Método Directo</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        {/* Opciones Adicionales */}
        <div className="mt-6 pt-6 border-t border-gray-200">
          <div className="flex items-center justify-between mb-4">
            <span className="text-sm font-medium text-gray-700">Opciones Adicionales</span>
          </div>
          
          <div className="flex flex-wrap gap-4">
            <div className="flex items-center space-x-2">
              <input
                type="checkbox"
                id="comparar_periodo"
                checked={filters.comparar_periodo}
                onChange={(e) => handleFilterChange('comparar_periodo', e.target.checked)}
                className="rounded"
                aria-label="Comparar con período anterior"
              />
              <Label htmlFor="comparar_periodo">Comparar con período anterior</Label>
            </div>
            
            <div className="flex items-center space-x-2">
              <input
                type="checkbox"
                id="mostrar_variaciones"
                checked={filters.mostrar_variaciones}
                onChange={(e) => handleFilterChange('mostrar_variaciones', e.target.checked)}
                className="rounded"
                aria-label="Mostrar variaciones"
              />
              <Label htmlFor="mostrar_variaciones">Mostrar variaciones</Label>
            </div>
          </div>
        </div>

        {/* Filtros Rápidos */}
        <div className="mt-6 pt-6 border-t border-gray-200">
          <div className="flex items-center justify-between mb-4">
            <span className="text-sm font-medium text-gray-700">Filtros Rápidos</span>
          </div>
          
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleFilterChange('tipo_estado', 'balance_general')}
              className={cn(
                filters.tipo_estado === 'balance_general' && 'bg-blue-50 border-blue-200 text-blue-800'
              )}
            >
              <BarChart3 className="h-4 w-4 mr-2" />
              Balance General
            </Button>
            
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleFilterChange('tipo_estado', 'estado_resultados')}
              className={cn(
                filters.tipo_estado === 'estado_resultados' && 'bg-green-50 border-green-200 text-green-800'
              )}
            >
              <FileText className="h-4 w-4 mr-2" />
              Estado Resultados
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
            
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleFilterChange('periodo_contable', 'trimestre4')}
              className={cn(
                filters.periodo_contable === 'trimestre4' && 'bg-orange-50 border-orange-200 text-orange-800'
              )}
            >
              Último Trimestre
            </Button>
            
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleFilterChange('periodo_contable', 'anual')}
              className={cn(
                filters.periodo_contable === 'anual' && 'bg-indigo-50 border-indigo-200 text-indigo-800'
              )}
            >
              Período Anual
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

export default EstadosFinancierosFilters