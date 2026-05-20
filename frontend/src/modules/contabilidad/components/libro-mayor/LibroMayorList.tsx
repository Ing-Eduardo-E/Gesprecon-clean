/**
 * Listado de movimientos del libro mayor
 */

import React, { useState, useMemo } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { formatISODate } from '@/utils/dateUtils'
import {
  Search,
  Eye,
  Download,
  Filter,
  FileText,
  Calendar,
  User,
  DollarSign,
  TrendingUp,
  TrendingDown
} from 'lucide-react'
import { cn } from '@/lib/utils'
import ContabilidadTable from '../ContabilidadTable'

// Definición temporal del tipo hasta crear los archivos de tipos
interface MovimientoLibroMayor extends Record<string, unknown> {
  id: string
  fecha_movimiento: string
  numero_asiento: string
  tipo_asiento: string
  cuenta_contable: string
  nombre_cuenta: string
  descripcion: string
  valor_debito: number
  valor_credito: number
  saldo: number
  nit?: string
  centro_costo?: string
  documento_referencia?: string
  creado_por: string
}

interface LibroMayorListProps {
  movimientos: MovimientoLibroMayor[]
  loading?: boolean
  onMovimientoView?: (movimiento: MovimientoLibroMayor) => void
  onExport?: () => void
  onFilter?: () => void
  className?: string
}

const LibroMayorList: React.FC<LibroMayorListProps> = ({
  movimientos,
  loading = false,
  onMovimientoView,
  onExport,
  onFilter,
  className
}) => {
  const [searchTerm, setSearchTerm] = useState('')

  // Filtrar movimientos por término de búsqueda
  const movimientosFiltrados = useMemo(() => {
    if (!searchTerm) return movimientos

    const term = searchTerm.toLowerCase()
    return movimientos.filter(movimiento => 
      movimiento.numero_asiento.toLowerCase().includes(term) ||
      movimiento.descripcion.toLowerCase().includes(term) ||
      movimiento.cuenta_contable.toLowerCase().includes(term) ||
      movimiento.nombre_cuenta.toLowerCase().includes(term) ||
      movimiento.creado_por?.toLowerCase().includes(term)
    )
  }, [movimientos, searchTerm])

  // Calcular totales
  const totalDebitos = movimientosFiltrados.reduce((sum, movimiento) => sum + movimiento.valor_debito, 0)
  const totalCreditos = movimientosFiltrados.reduce((sum, movimiento) => sum + movimiento.valor_credito, 0)
  const saldoFinal = movimientosFiltrados.length > 0 
    ? movimientosFiltrados[movimientosFiltrados.length - 1].saldo 
    : 0

  // Definir columnas para la tabla
  const columns = [
    {
      key: 'fecha_movimiento',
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
      key: 'numero_asiento',
      title: 'Asiento',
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
      key: 'cuenta_contable',
      title: 'Cuenta',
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
      key: 'nombre_cuenta',
      title: 'Nombre Cuenta',
      sortable: true,
      render: (value: unknown) => (
        <span className="text-sm">{String(value)}</span>
      )
    },
    {
      key: 'descripcion',
      title: 'Descripción',
      sortable: true,
      render: (value: unknown) => (
        <span className="text-sm max-w-xs truncate" title={String(value)}>
          {String(value)}
        </span>
      )
    },
    {
      key: 'valor_debito',
      title: 'Débito',
      sortable: true,
      className: 'text-right font-mono text-sm',
      render: (value: unknown) => (
        <div className="flex items-center justify-end space-x-2">
          <DollarSign className="h-4 w-4 text-blue-600" />
          <span className="font-medium text-blue-600">
            ${Number(value).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </span>
        </div>
      )
    },
    {
      key: 'valor_credito',
      title: 'Crédito',
      sortable: true,
      className: 'text-right font-mono text-sm',
      render: (value: unknown) => (
        <div className="flex items-center justify-end space-x-2">
          <DollarSign className="h-4 w-4 text-red-600" />
          <span className="font-medium text-red-600">
            ${Number(value).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </span>
        </div>
      )
    },
    {
      key: 'saldo',
      title: 'Saldo',
      sortable: true,
      className: 'text-right font-mono text-sm',
      render: (value: unknown) => {
        const saldo = Number(value)
        return (
          <div className="flex items-center justify-end space-x-2">
            {saldo >= 0 ? (
              <TrendingUp className="h-4 w-4 text-green-600" />
            ) : (
              <TrendingDown className="h-4 w-4 text-red-600" />
            )}
            <span className={cn(
              'font-medium',
              saldo >= 0 ? 'text-green-600' : 'text-red-600'
            )}>
              ${Math.abs(saldo).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
            </span>
          </div>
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
      render: (_: unknown, row: MovimientoLibroMayor) => (
        <div className="flex items-center justify-center space-x-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onMovimientoView?.(row)}
            className="h-8 w-8 p-0"
          >
            <Eye className="h-4 w-4" />
          </Button>
        </div>
      )
    }
  ]

  return (
    <div className={cn('space-y-6', className)}>
      {/* Tarjetas de resumen */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-6">
        <Card>
          <CardContent className="p-4">
            <div className="text-center">
              <div className="text-sm text-gray-600 mb-2">Total Movimientos</div>
              <div className="text-2xl font-bold text-gray-900">
                {movimientosFiltrados.length}
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="text-center">
              <div className="text-sm text-gray-600 mb-2">Total Débitos</div>
              <div className="flex items-center justify-center space-x-2">
                <DollarSign className="h-5 w-5 text-blue-600" />
                <div className="text-2xl font-bold text-blue-600">
                  ${totalDebitos.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="text-center">
              <div className="text-sm text-gray-600 mb-2">Total Créditos</div>
              <div className="flex items-center justify-center space-x-2">
                <DollarSign className="h-5 w-5 text-red-600" />
                <div className="text-2xl font-bold text-red-600">
                  ${totalCreditos.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="text-center">
              <div className="text-sm text-gray-600 mb-2">Saldo Final</div>
              <div className="flex items-center justify-center space-x-2">
                {saldoFinal >= 0 ? (
                  <TrendingUp className="h-5 w-5 text-green-600" />
                ) : (
                  <TrendingDown className="h-5 w-5 text-red-600" />
                )}
                <div className={cn(
                  'text-2xl font-bold',
                  saldoFinal >= 0 ? 'text-green-600' : 'text-red-600'
                )}>
                  ${Math.abs(saldoFinal).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Tabla de movimientos */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center space-x-2">
              <span>Libro Mayor</span>
              <Badge variant="secondary">
                {movimientosFiltrados.length} movimientos
              </Badge>
            </CardTitle>
            
            <div className="flex items-center space-x-2">
              {/* Búsqueda */}
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                <Input
                  placeholder="Buscar por asiento, cuenta, descripción..."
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
            </div>
          </div>
        </CardHeader>
        
        <CardContent className="p-0">
          <ContabilidadTable
            data={movimientosFiltrados}
            columns={columns}
            loading={loading}
            emptyMessage="No hay movimientos en el libro mayor"
            filters={{
              search: searchTerm,
              onSearchChange: setSearchTerm,
              placeholder: 'Buscar movimientos...'
            }}
            actions={{
              onRefresh: () => {},
              onExport: onExport,
              onFilter: onFilter
            }}
          />
        </CardContent>
      </Card>
    </div>
  )
}

export default LibroMayorList