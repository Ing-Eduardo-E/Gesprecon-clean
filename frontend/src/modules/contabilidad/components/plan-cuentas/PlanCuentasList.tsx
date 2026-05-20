/**
 * Listado de cuentas del plan contable
 */

import React, { useState, useMemo } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { 
  ChevronRight,
  ChevronDown,
  Search,
  Plus,
  Edit,
  Eye,
  Download,
  Filter
} from 'lucide-react'
import { cn } from '@/lib/utils'
import type { PlanCuentas } from '@/modules/contabilidad/types/plan-cuentas.types'

// Interfaz extendida para manejar la jerarquía
interface PlanCuentasConHijos extends PlanCuentas {
  children?: PlanCuentasConHijos[]
}

interface PlanCuentasListProps {
  cuentas: PlanCuentas[]
  loading?: boolean
  onCuentaClick?: (cuenta: PlanCuentas) => void
  onCuentaEdit?: (cuenta: PlanCuentas) => void
  onCuentaView?: (cuenta: PlanCuentas) => void
  onNuevaCuenta?: () => void
  onExport?: () => void
  onFilter?: () => void
  className?: string
  expandable?: boolean
  showActions?: boolean
  nivelMaximo?: number
}

const PlanCuentasList: React.FC<PlanCuentasListProps> = ({
  cuentas,
  loading = false,
  onCuentaClick,
  onCuentaEdit,
  onCuentaView,
  onNuevaCuenta,
  onExport,
  onFilter,
  className,
  expandable = true,
  showActions = true,
  nivelMaximo = 6
}) => {
  const [searchTerm, setSearchTerm] = useState('')
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(new Set())
  const [selectedCuenta, setSelectedCuenta] = useState<string | null>(null)

  // Filtrar cuentas por término de búsqueda
  const cuentasFiltradas = useMemo(() => {
    if (!searchTerm) return cuentas

    const term = searchTerm.toLowerCase()
    return cuentas.filter(cuenta => 
      cuenta.codigo_completo.toLowerCase().includes(term) ||
      cuenta.nombre_cuenta.toLowerCase().includes(term) ||
      cuenta.descripcion?.toLowerCase().includes(term)
    )
  }, [cuentas, searchTerm])

  // Construir jerarquía de cuentas
  const cuentasJerarquia = useMemo(() => {
    const cuentaMap = new Map<string, PlanCuentas & { children: PlanCuentas[] }>()
    
    // Inicializar todas las cuentas con hijos vacíos
    cuentasFiltradas.forEach(cuenta => {
      cuentaMap.set(cuenta.id, { ...cuenta, children: [] })
    })

    // Construir jerarquía
    const raices: (PlanCuentas & { children: PlanCuentas[] })[] = []
    
    cuentasFiltradas.forEach(cuenta => {
      const cuentaConHijos = cuentaMap.get(cuenta.id)!
      
      if (cuenta.cuenta_padre) {
        const padre = cuenta.cuenta_padre && typeof cuenta.cuenta_padre === 'object'
          ? cuentaMap.get(cuenta.cuenta_padre.id)
          : null
        if (padre) {
          padre.children.push(cuentaConHijos)
        }
      } else {
        raices.push(cuentaConHijos)
      }
    })

    return raices
  }, [cuentasFiltradas])

  const toggleExpand = (cuentaId: string) => {
    const newExpanded = new Set(expandedNodes)
    if (newExpanded.has(cuentaId)) {
      newExpanded.delete(cuentaId)
    } else {
      newExpanded.add(cuentaId)
    }
    setExpandedNodes(newExpanded)
  }

  const isExpanded = (cuentaId: string) => {
    return expandedNodes.has(cuentaId)
  }

  const hasChildren = (cuenta: PlanCuentasConHijos) => {
    return cuenta.children && cuenta.children.length > 0
  }

  const getNaturalezaColor = (naturaleza: string) => {
    switch (naturaleza) {
      case 'DEUDORA':
        return 'text-blue-600 bg-blue-50'
      case 'ACREEDORA':
        return 'text-red-600 bg-red-50'
      case 'MIXTA':
        return 'text-purple-600 bg-purple-50'
      default:
        return 'text-gray-600 bg-gray-50'
    }
  }


  const renderCuenta = (
    cuenta: PlanCuentasConHijos,
    nivel: number = 1
  ) => {
    const isExpandedNode = isExpanded(cuenta.id)
    const isSelected = selectedCuenta === cuenta.id
    const tieneHijos = hasChildren(cuenta)
    const puedeExpandirse = expandable && tieneHijos && nivel < nivelMaximo

    return (
      <div key={cuenta.id}>
        <div
          className={cn(
            'flex items-center py-2 px-3 hover:bg-gray-50 cursor-pointer border-b border-gray-100',
            isSelected && 'bg-blue-50 border-l-4 border-l-blue-500'
          )}
          style={{ paddingLeft: `${16 + (nivel - 1) * 24}px` }}
          onClick={() => {
            setSelectedCuenta(cuenta.id)
            onCuentaClick?.(cuenta)
            
            if (puedeExpandirse) {
              toggleExpand(cuenta.id)
            }
          }}
        >
          {/* Indicador de expansión */}
          {puedeExpandirse && (
            <div className="mr-2">
              {isExpandedNode ? (
                <ChevronDown className="h-4 w-4 text-gray-500" />
              ) : (
                <ChevronRight className="h-4 w-4 text-gray-500" />
              )}
            </div>
          )}

          {/* Código y nombre */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center space-x-3">
              <span className="font-mono text-sm font-medium text-gray-900">
                {cuenta.codigo_completo}
              </span>
              <span className="text-sm text-gray-700 truncate">
                {cuenta.nombre_cuenta}
              </span>
            </div>
            
            {/* Descripción si existe */}
            {cuenta.descripcion && (
              <div className="text-xs text-gray-500 mt-1 truncate">
                {cuenta.descripcion}
              </div>
            )}
          </div>

          {/* Badges de información */}
          <div className="flex items-center space-x-2 ml-4">
            <Badge 
              variant="outline" 
              className={cn('text-xs', getNaturalezaColor(cuenta.naturaleza))}
            >
              {cuenta.naturaleza}
            </Badge>
            
            <Badge variant="secondary" className="text-xs">
              Nivel {cuenta.nivel}
            </Badge>
            
            {!cuenta.permite_movimientos && (
              <Badge variant="outline" className="text-xs text-gray-500">
                No movible
              </Badge>
            )}
            
            {!cuenta.activo && (
              <Badge variant="destructive" className="text-xs">
                Inactiva
              </Badge>
            )}
          </div>

          {/* Acciones */}
          {showActions && (
            <div className="flex items-center space-x-1 ml-4">
              <Button
                variant="ghost"
                size="sm"
                onClick={(e) => {
                  e.stopPropagation()
                  onCuentaView?.(cuenta)
                }}
                className="h-8 w-8 p-0"
              >
                <Eye className="h-4 w-4" />
              </Button>
              
              <Button
                variant="ghost"
                size="sm"
                onClick={(e) => {
                  e.stopPropagation()
                  onCuentaEdit?.(cuenta)
                }}
                className="h-8 w-8 p-0"
              >
                <Edit className="h-4 w-4" />
              </Button>
            </div>
          )}
        </div>

        {/* Renderizar hijos si está expandido */}
        {puedeExpandirse && isExpandedNode && (
          <div>
            {cuenta.children && cuenta.children.map((hijo: PlanCuentasConHijos) => renderCuenta(hijo, nivel + 1))}
          </div>
        )}
      </div>
    )
  }

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center space-x-2">
            <span>Plan de Cuentas</span>
            <Badge variant="secondary">
              {cuentasFiltradas.length} cuentas
            </Badge>
          </CardTitle>
          
          <div className="flex items-center space-x-2">
            {/* Búsqueda */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                placeholder="Buscar por código o nombre..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10 w-64"
              />
            </div>
            
            {/* Acciones */}
            {onFilter && (
              <Button variant="outline" size="sm" onClick={onFilter}>
                <Filter className="h-4 w-4 mr-2" />
                Filtros
              </Button>
            )}
            
            {onExport && (
              <Button variant="outline" size="sm" onClick={onExport}>
                <Download className="h-4 w-4 mr-2" />
                Exportar
              </Button>
            )}
            
            {onNuevaCuenta && (
              <Button size="sm" onClick={onNuevaCuenta}>
                <Plus className="h-4 w-4 mr-2" />
                Nueva Cuenta
              </Button>
            )}
          </div>
        </div>
      </CardHeader>
      
      <CardContent className="p-0">
        {loading ? (
          <div className="flex items-center justify-center py-8">
            <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-gray-900"></div>
            <span className="ml-2 text-gray-600">Cargando cuentas...</span>
          </div>
        ) : cuentasJerarquia.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            {searchTerm 
              ? 'No se encontraron cuentas que coincidan con la búsqueda'
              : 'No hay cuentas disponibles'
            }
          </div>
        ) : (
          <div className="max-h-96 overflow-y-auto">
            {cuentasJerarquia.map(cuenta => renderCuenta(cuenta))}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default PlanCuentasList