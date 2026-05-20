/**
 * Listado de asientos contables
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
  FileText,
  Calendar,
  User,
  DollarSign
} from 'lucide-react'
import { cn } from '@/lib/utils'
import ContabilidadTable from '../ContabilidadTable'

// Definición temporal del tipo hasta crear los archivos de tipos
interface AsientoContable extends Record<string, unknown> {
  id: string
  numero_asiento: string
  fecha_asiento: string
  tipo_asiento: 'APERTURA' | 'AJUSTE' | 'CIERRE' | 'DIARIO'
  descripcion: string
  total_debito: number
  total_credito: number
  estado: 'BORRADOR' | 'REGISTRADO' | 'APROBADO' | 'ANULADO'
  creado_por: string
  fecha_creacion: string
}

interface AsientosContablesListProps {
  asientos: AsientoContable[]
  loading?: boolean
  onAsientoEdit?: (asiento: AsientoContable) => void
  onAsientoView?: (asiento: AsientoContable) => void
  onNuevoAsiento?: () => void
  onExport?: () => void
  onFilter?: () => void
  className?: string
}

const AsientosContablesList: React.FC<AsientosContablesListProps> = ({
  asientos,
  loading = false,
  onAsientoEdit,
  onAsientoView,
  onNuevoAsiento,
  onExport,
  onFilter,
  className
}) => {
  const [searchTerm, setSearchTerm] = useState('')

  // Filtrar asientos por término de búsqueda
  const asientosFiltrados = useMemo(() => {
    if (!searchTerm) return asientos

    const term = searchTerm.toLowerCase()
    return asientos.filter(asiento => 
      asiento.numero_asiento.toLowerCase().includes(term) ||
      asiento.descripcion.toLowerCase().includes(term) ||
      asiento.tipo_asiento.toLowerCase().includes(term) ||
      asiento.creado_por?.toLowerCase().includes(term)
    )
  }, [asientos, searchTerm])

  // Definir columnas para la tabla
  const columns = [
    {
      key: 'numero_asiento',
      title: 'N° Asiento',
      sortable: true,
      className: 'font-mono text-sm',
      render: (value: unknown) => (
        <div className="flex items-center space-x-2">
          <FileText className="h-4 w-4 text-gray-500" />
          <span className="font-medium">{String(value)}</span>
        </div>
      )
    },
    {
      key: 'fecha_asiento',
      title: 'Fecha',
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
      key: 'tipo_asiento',
      title: 'Tipo',
      sortable: true,
      render: (value: unknown) => {
        const getTipoColor = (tipo: string) => {
          switch (tipo) {
            case 'APERTURA':
              return 'bg-blue-100 text-blue-800'
            case 'AJUSTE':
              return 'bg-yellow-100 text-yellow-800'
            case 'CIERRE':
              return 'bg-red-100 text-red-800'
            case 'DIARIO':
              return 'bg-green-100 text-green-800'
            default:
              return 'bg-gray-100 text-gray-800'
          }
        }
        
        return (
          <Badge className={cn('text-xs', getTipoColor(String(value)))}>
            {String(value)}
          </Badge>
        )
      }
    },
    {
      key: 'descripcion',
      title: 'Descripción',
      sortable: true,
      render: (value: unknown) => (
        <span className="max-w-xs truncate" title={String(value)}>
          {String(value)}
        </span>
      )
    },
    {
      key: 'total_debito',
      title: 'Total Débito',
      sortable: true,
      className: 'text-right font-mono text-sm',
      render: (value: unknown) => (
        <div className="flex items-center justify-end space-x-2">
          <DollarSign className="h-4 w-4 text-gray-500" />
          <span className="font-medium">
            ${Number(value).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </span>
        </div>
      )
    },
    {
      key: 'total_credito',
      title: 'Total Crédito',
      sortable: true,
      className: 'text-right font-mono text-sm',
      render: (value: unknown) => (
        <div className="flex items-center justify-end space-x-2">
          <DollarSign className="h-4 w-4 text-gray-500" />
          <span className="font-medium">
            ${Number(value).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </span>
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
            case 'BORRADOR':
              return 'bg-gray-100 text-gray-800'
            case 'REGISTRADO':
              return 'bg-blue-100 text-blue-800'
            case 'APROBADO':
              return 'bg-green-100 text-green-800'
            case 'ANULADO':
              return 'bg-red-100 text-red-800'
            default:
              return 'bg-gray-100 text-gray-800'
          }
        }
        
        return (
          <Badge className={cn('text-xs', getEstadoColor(String(value)))}>
            {String(value)}
          </Badge>
        )
      }
    },
    {
      key: 'creado_por',
      title: 'Creado por',
      sortable: true,
      render: (value: unknown) => (
        <div className="flex items-center space-x-2">
          <User className="h-4 w-4 text-gray-500" />
          <span className="text-sm">{String(value)}</span>
        </div>
      )
    },
    {
      key: 'acciones',
      title: 'Acciones',
      className: 'text-center',
      render: (_: unknown, row: AsientoContable) => (
        <div className="flex items-center justify-center space-x-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onAsientoView?.(row)}
            className="h-8 w-8 p-0"
          >
            <Eye className="h-4 w-4" />
          </Button>
          
          {row.estado !== 'APROBADO' && row.estado !== 'ANULADO' && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onAsientoEdit?.(row)}
              className="h-8 w-8 p-0"
            >
              <Edit className="h-4 w-4" />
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
            <span>Asientos Contables</span>
            <Badge variant="secondary">
              {asientosFiltrados.length} asientos
            </Badge>
          </CardTitle>
          
          <div className="flex items-center space-x-2">
            {/* Búsqueda */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                placeholder="Buscar por número, descripción..."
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
            
            {onNuevoAsiento && (
              <Button size="sm" onClick={onNuevoAsiento}>
                <Plus className="h-4 w-4 mr-2" />
                Nuevo Asiento
              </Button>
            )}
          </div>
        </div>
      </CardHeader>
      
      <CardContent className="p-0">
        <ContabilidadTable
          data={asientosFiltrados}
          columns={columns}
          loading={loading}
          emptyMessage="No hay asientos contables disponibles"
          filters={{
            search: searchTerm,
            onSearchChange: setSearchTerm,
            placeholder: 'Buscar asientos...'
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

export default AsientosContablesList