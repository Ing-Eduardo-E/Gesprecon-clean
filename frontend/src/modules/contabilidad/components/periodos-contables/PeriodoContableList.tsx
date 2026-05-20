/**
 * Listado de períodos contables
 */

import React, { useState, useMemo } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { formatISODate } from '@/utils/dateUtils'
import {
  Search,
  Plus,
  Edit,
  Eye,
  Download,
  Filter,
  Calendar,
  CheckCircle,
  Lock,
  Unlock
} from 'lucide-react'
import { cn } from '@/lib/utils'
import ContabilidadTable from '../ContabilidadTable'

// Definición temporal del tipo hasta crear los archivos de tipos
interface PeriodoContable extends Record<string, unknown> {
  id: string
  nombre: string
  fecha_inicio: string
  fecha_fin: string
  estado: 'ABIERTO' | 'CERRADO' | 'BLOQUEADO'
  descripcion: string
  creado_por?: string
  fecha_creacion?: string
  total_asientos: number
  total_debitos: number
  total_creditos: number
}

interface PeriodoContableListProps {
  periodos: PeriodoContable[]
  loading?: boolean
  onPeriodoEdit?: (periodo: PeriodoContable) => void
  onPeriodoView?: (periodo: PeriodoContable) => void
  onPeriodoClose?: (periodo: PeriodoContable) => void
  onPeriodoOpen?: (periodo: PeriodoContable) => void
  onNuevoPeriodo?: () => void
  onExport?: () => void
  onFilter?: () => void
  className?: string
}

const PeriodoContableList: React.FC<PeriodoContableListProps> = ({
  periodos,
  loading = false,
  onPeriodoEdit,
  onPeriodoView,
  onPeriodoClose,
  onPeriodoOpen,
  onNuevoPeriodo,
  onExport,
  onFilter,
  className
}) => {
  const [searchTerm, setSearchTerm] = useState('')

  // Filtrar períodos por término de búsqueda
  const periodosFiltrados = useMemo(() => {
    if (!searchTerm) return periodos

    const term = searchTerm.toLowerCase()
    return periodos.filter(periodo => 
      periodo.nombre.toLowerCase().includes(term) ||
      periodo.descripcion.toLowerCase().includes(term) ||
      periodo.creado_por?.toLowerCase().includes(term)
    )
  }, [periodos, searchTerm])

  // Definir columnas para la tabla
  const columns = [
    {
      key: 'nombre',
      title: 'Nombre',
      sortable: true,
      className: 'text-sm',
      render: (value: unknown) => (
        <div className="flex items-center space-x-2">
          <Calendar className="h-4 w-4 text-gray-500" />
          <span className="font-medium">{String(value)}</span>
        </div>
      )
    },
    {
      key: 'fecha_inicio',
      title: 'Fecha Inicio',
      sortable: true,
      className: 'text-sm',
      render: (value: unknown) => (
        <div className="flex items-center space-x-2">
          <Calendar className="h-4 w-4 text-gray-500" />
          <span>{formatISODate(String(value))}</span>
        </div>
      )
    },
    {
      key: 'fecha_fin',
      title: 'Fecha Fin',
      sortable: true,
      className: 'text-sm',
      render: (value: unknown) => (
        <div className="flex items-center space-x-2">
          <Calendar className="h-4 w-4 text-gray-500" />
          <span>{formatISODate(String(value))}</span>
        </div>
      )
    },
    {
      key: 'estado',
      title: 'Estado',
      sortable: true,
      render: (value: unknown) => {
        const getEstadoColor = (estado: string) => {
          switch (estado) {
            case 'ABIERTO':
              return 'bg-green-100 text-green-800'
            case 'CERRADO':
              return 'bg-blue-100 text-blue-800'
            case 'BLOQUEADO':
              return 'bg-red-100 text-red-800'
            default:
              return 'bg-gray-100 text-gray-800'
          }
        }
        
        const getEstadoIcon = (estado: string) => {
          switch (estado) {
            case 'ABIERTO':
              return <Unlock className="h-4 w-4" />
            case 'CERRADO':
              return <CheckCircle className="h-4 w-4" />
            case 'BLOQUEADO':
              return <Lock className="h-4 w-4" />
            default:
              return null
          }
        }
        
        return (
          <div className="flex items-center space-x-2">
            {getEstadoIcon(String(value))}
            <Badge className={cn('text-xs', getEstadoColor(String(value)))}>
              {String(value)}
            </Badge>
          </div>
        )
      }
    },
    {
      key: 'total_asientos',
      title: 'Total Asientos',
      sortable: true,
      className: 'text-center',
      render: (value: unknown) => (
        <Badge variant="secondary" className="text-xs">
          {Number(value).toLocaleString('es-CO')}
        </Badge>
      )
    },
    {
      key: 'total_debitos',
      title: 'Total Débitos',
      sortable: true,
      className: 'text-right font-mono text-sm',
      render: (value: unknown) => (
        <span className="font-medium">
          ${Number(value).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
        </span>
      )
    },
    {
      key: 'total_creditos',
      title: 'Total Créditos',
      sortable: true,
      className: 'text-right font-mono text-sm',
      render: (value: unknown) => (
        <span className="font-medium">
          ${Number(value).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
        </span>
      )
    },
    {
      key: 'creado_por',
      title: 'Creado por',
      sortable: true,
      render: (value: unknown) => (
        <div className="flex items-center space-x-2">
          <Calendar className="h-4 w-4 text-gray-500" />
          <span className="text-sm">{String(value)}</span>
        </div>
      )
    },
    {
      key: 'acciones',
      title: 'Acciones',
      className: 'text-center',
      render: (_: unknown, row: PeriodoContable) => (
        <div className="flex items-center justify-center space-x-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onPeriodoView?.(row)}
            className="h-8 w-8 p-0"
          >
            <Eye className="h-4 w-4" />
          </Button>
          
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onPeriodoEdit?.(row)}
            className="h-8 w-8 p-0"
            disabled={row.estado === 'CERRADO' || row.estado === 'BLOQUEADO'}
          >
            <Edit className="h-4 w-4" />
          </Button>
          
          {row.estado === 'ABIERTO' && onPeriodoClose && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onPeriodoClose?.(row)}
              className="h-8 w-8 p-0 text-red-600 hover:text-red-800"
            >
              <Lock className="h-4 w-4" />
            </Button>
          )}
          
          {row.estado === 'CERRADO' && onPeriodoOpen && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onPeriodoOpen?.(row)}
              className="h-8 w-8 p-0 text-green-600 hover:text-green-800"
            >
              <Unlock className="h-4 w-4" />
            </Button>
          )}
        </div>
      )
    }
  ]

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center space-x-2">
            <span>Períodos Contables</span>
            <Badge variant="secondary">
              {periodosFiltrados.length} períodos
            </Badge>
          </CardTitle>
          
          <div className="flex items-center space-x-2">
            {/* Búsqueda */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                placeholder="Buscar por nombre, descripción..."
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
            
            {onNuevoPeriodo && (
              <Button size="sm" onClick={onNuevoPeriodo}>
                <Plus className="h-4 w-4 mr-2" />
                Nuevo Período
              </Button>
            )}
          </div>
        </div>
      </CardHeader>
      
      <CardContent className="p-0">
        <ContabilidadTable
          data={periodosFiltrados}
          columns={columns}
          loading={loading}
          emptyMessage="No hay períodos contables disponibles"
          filters={{
            search: searchTerm,
            onSearchChange: setSearchTerm,
            placeholder: 'Buscar períodos...'
          }}
          actions={{
            onRefresh: () => {},
            onExport: onExport,
            onFilter: onFilter
          }}
        />
      </CardContent>
    </Card>
  )
}

export default PeriodoContableList