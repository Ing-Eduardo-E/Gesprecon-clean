/**
 * Componente de controles para filtrado y exportación de catálogos
 * Incluye filtros, búsqueda y opciones de exportación a Excel
 */

import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  Search,
  Download,
  FileSpreadsheet,
  Filter,
  BarChart3,
  Layers,
  Target,
  ChevronDown,
  ChevronUp
} from 'lucide-react'

import { TipoCuenta } from '../../../shared/types/presupuestal.types'
import type { FiltrosCatalogos } from '../../../hooks/usePaginacionExportacion'
import { logger } from '@/utils/logger'

interface ControlesCatalogosProps {
  filtros: FiltrosCatalogos
  onFiltrosChange: (filtros: Partial<FiltrosCatalogos>) => void
  nivelesDisponibles: number[]
  estadisticas: {
    total: number
    auxiliares: number
    finales: number
    filtrados: number
    porNivel: Record<number, number>
  }
  // Funciones de exportación
  onExportarTodos: () => void
  onExportarAuxiliares: () => void
  onExportarFinales: () => void
  onExportarPorNivel: (nivel: number) => void
  onExportarFiltrados: () => void
  // Props adicionales
  tipoPresupuesto: string // "Ingresos" o "Gastos"
  tipoEmpresa: string // "CCPET" o "EICE"
  className?: string
}

export function ControlesCatalogos({
  filtros,
  onFiltrosChange,
  nivelesDisponibles,
  estadisticas,
  onExportarTodos,
  onExportarAuxiliares,
  onExportarFinales,
  onExportarPorNivel,
  onExportarFiltrados,
  tipoPresupuesto,
  tipoEmpresa,
  className = ''
}: ControlesCatalogosProps) {
  const [exportando, setExportando] = useState(false)
  const [filtrosExpandidos, setFiltrosExpandidos] = useState(false)
  const [exportacionExpandida, setExportacionExpandida] = useState(false)

  const manejarExportacion = async (funcion: () => void) => {
    try {
      setExportando(true)
      await funcion()
    } catch (error) {
      logger.error('Error en exportación:', error)
    } finally {
      setExportando(false)
    }
  }

  return (
    <div className={`space-y-4 ${className}`}>
      {/* Filtros y Búsqueda */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-lg flex items-center gap-2">
                <Filter className="w-4 h-4" />
                Filtros y Búsqueda
              </CardTitle>
              <p className="text-sm text-muted-foreground mt-1">
                Filtra y busca entre los catálogos presupuestales. Los filtros se aplican en tiempo real.
              </p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setFiltrosExpandidos(!filtrosExpandidos)}
              className="flex items-center gap-1"
            >
              {filtrosExpandidos ? (
                <>
                  <ChevronUp className="w-4 h-4" />
                  <span className="hidden sm:inline">Ocultar</span>
                </>
              ) : (
                <>
                  <ChevronDown className="w-4 h-4" />
                  <span className="hidden sm:inline">Mostrar</span>
                </>
              )}
            </Button>
          </div>
        </CardHeader>
        {filtrosExpandidos && (
          <CardContent className="space-y-4">
          {/* Búsqueda */}
          <div className="space-y-2">
            <Label htmlFor="busqueda">Buscar en catálogos</Label>
            <div className="relative">
              <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
              <Input
                id="busqueda"
                placeholder="Buscar por código, nombre o definición..."
                className="pl-10"
                value={filtros.busqueda || ''}
                onChange={(e) => onFiltrosChange({ busqueda: e.target.value })}
              />
            </div>
          </div>

          {/* Filtros */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Filtro por Tipo */}
            <div className="space-y-2">
              <Label>Tipo de Cuenta</Label>
              <Select
                value={filtros.tipo?.toString() || 'TODOS'}
                onValueChange={(value) => 
                  onFiltrosChange({ 
                    tipo: value === 'TODOS' ? 'TODOS' : value as TipoCuenta 
                  })
                }
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar tipo" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="TODOS">Todos los tipos</SelectItem>
                  <SelectItem value={TipoCuenta.AUXILIAR}>
                    Auxiliares ({estadisticas.auxiliares})
                  </SelectItem>
                  <SelectItem value={TipoCuenta.CUENTA_FINAL}>
                    Finales ({estadisticas.finales})
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Filtro por Nivel */}
            <div className="space-y-2">
              <Label>Nivel</Label>
              <Select
                value={filtros.nivel?.toString() || 'TODOS'}
                onValueChange={(value) => 
                  onFiltrosChange({ 
                    nivel: value === 'TODOS' ? 'TODOS' : parseInt(value) 
                  })
                }
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar nivel" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="TODOS">Todos los niveles</SelectItem>
                  {nivelesDisponibles.map(nivel => (
                    <SelectItem key={nivel} value={nivel.toString()}>
                      Nivel {nivel} ({estadisticas.porNivel[nivel] || 0})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          {/* Estadísticas de filtrado */}
          <div className="flex items-center justify-between pt-2 border-t">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <BarChart3 className="w-4 h-4" />
              Mostrando {estadisticas.filtrados} de {estadisticas.total} registros
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onFiltrosChange({ tipo: 'TODOS', nivel: 'TODOS', busqueda: '' })}
            >
              Limpiar filtros
            </Button>
          </div>
          </CardContent>
        )}
      </Card>

      {/* Exportación */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-lg flex items-center gap-2">
                <FileSpreadsheet className="w-4 h-4" />
                Exportar a Excel
              </CardTitle>
              <p className="text-sm text-muted-foreground mt-1">
                Descarga los catálogos en formato Excel (.xlsx). Puedes exportar todos los datos o subconjuntos específicos.
              </p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setExportacionExpandida(!exportacionExpandida)}
              className="flex items-center gap-1"
            >
              {exportacionExpandida ? (
                <>
                  <ChevronUp className="w-4 h-4" />
                  <span className="hidden sm:inline">Ocultar</span>
                </>
              ) : (
                <>
                  <ChevronDown className="w-4 h-4" />
                  <span className="hidden sm:inline">Mostrar</span>
                </>
              )}
            </Button>
          </div>
        </CardHeader>
        {exportacionExpandida && (
          <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {/* Exportar todos */}
            <Button
              variant="outline"
              className="gesprecon-btn-info flex items-center gap-2 h-auto p-3"
              onClick={() => manejarExportacion(onExportarTodos)}
              disabled={exportando}
            >
              <Download className="w-4 h-4" />
              <div className="text-left">
                <div className="font-semibold">Todos los registros</div>
                <div className="text-xs text-muted-foreground">
                  {estadisticas.total} registros
                </div>
              </div>
            </Button>

            {/* Exportar auxiliares */}
            <Button
              variant="outline"
              className="gesprecon-btn-info flex items-center gap-2 h-auto p-3"
              onClick={() => manejarExportacion(onExportarAuxiliares)}
              disabled={exportando}
            >
              <Target className="w-4 h-4" />
              <div className="text-left">
                <div className="font-semibold">Solo Auxiliares</div>
                <div className="text-xs text-muted-foreground">
                  {estadisticas.auxiliares} registros
                </div>
              </div>
            </Button>

            {/* Exportar finales */}
            <Button
              variant="outline"
              className="gesprecon-btn-info flex items-center gap-2 h-auto p-3"
              onClick={() => manejarExportacion(onExportarFinales)}
              disabled={exportando}
            >
              <Layers className="w-4 h-4" />
              <div className="text-left">
                <div className="font-semibold">Solo Finales</div>
                <div className="text-xs text-muted-foreground">
                  {estadisticas.finales} registros
                </div>
              </div>
            </Button>

            {/* Exportar filtrados */}
            <Button
              variant="outline"
              className="gesprecon-btn-info flex items-center gap-2 h-auto p-3"
              onClick={() => manejarExportacion(onExportarFiltrados)}
              disabled={exportando || estadisticas.filtrados === estadisticas.total}
            >
              <Filter className="w-4 h-4" />
              <div className="text-left">
                <div className="font-semibold">Datos filtrados</div>
                <div className="text-xs text-muted-foreground">
                  {estadisticas.filtrados} registros
                </div>
              </div>
            </Button>

            {/* Dropdown para exportar por nivel */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="outline"
                  className="gesprecon-btn-info flex items-center gap-2 h-auto p-3"
                  disabled={exportando}
                >
                  <BarChart3 className="w-4 h-4" />
                  <div className="text-left">
                    <div className="font-semibold">Por nivel</div>
                    <div className="text-xs text-muted-foreground">
                      {nivelesDisponibles.length} niveles
                    </div>
                  </div>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuLabel>Exportar por nivel</DropdownMenuLabel>
                <DropdownMenuSeparator />
                {nivelesDisponibles.map(nivel => (
                  <DropdownMenuItem
                    key={nivel}
                    onClick={() => manejarExportacion(() => onExportarPorNivel(nivel))}
                  >
                    <div className="flex justify-between items-center w-full">
                      <span>Nivel {nivel}</span>
                      <Badge variant="secondary" className="ml-2">
                        {estadisticas.porNivel[nivel] || 0}
                      </Badge>
                    </div>
                  </DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>

            {/* Información del tipo */}
            <div className="flex items-center gap-2 p-3 border rounded-lg bg-muted/50">
              <FileSpreadsheet className="w-4 h-4 text-muted-foreground" />
              <div className="text-left">
                <div className="font-semibold text-sm">{tipoEmpresa}</div>
                <div className="text-xs text-muted-foreground">
                  {tipoPresupuesto}
                </div>
              </div>
            </div>
          </div>

          {exportando && (
            <div className="flex items-center justify-center gap-2 mt-4 p-2 bg-primary/10 rounded-lg">
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-primary"></div>
              <span className="text-sm text-primary">Generando archivo Excel...</span>
            </div>
          )}
          </CardContent>
        )}
      </Card>
    </div>
  )
}
