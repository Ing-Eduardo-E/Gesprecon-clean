/**
 * Vista detallada de movimientos del libro mayor
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { 
  ArrowLeft,
  Download,
  Printer,
  FileText,
  Calendar,
  User,
  DollarSign,
  TrendingUp,
  TrendingDown,
  Filter
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { formatISODate } from '@/utils/dateUtils'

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

interface LibroMayorViewProps {
  movimientos: MovimientoLibroMayor[]
  loading?: boolean
  onClose?: () => void
  onPrint?: () => void
  onExport?: () => void
  onFilter?: () => void
  soloLectura?: boolean
  className?: string
}

const LibroMayorView: React.FC<LibroMayorViewProps> = ({
  movimientos,
  loading = false,
  onClose,
  onPrint,
  onExport,
  onFilter,
  className
}) => {
  // Calcular totales
  const totalDebitos = movimientos.reduce((sum, movimiento) => sum + movimiento.valor_debito, 0)
  const totalCreditos = movimientos.reduce((sum, movimiento) => sum + movimiento.valor_credito, 0)
  const saldoFinal = movimientos.length > 0 
    ? movimientos[movimientos.length - 1].saldo 
    : 0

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
    <div className={cn('space-y-6', className)}>
      {/* Header con acciones */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <Button
                variant="outline"
                size="sm"
                onClick={onClose}
              >
                <ArrowLeft className="h-4 w-4 mr-2" />
                Volver
              </Button>
              
              <div>
                <CardTitle className="text-xl">
                  Libro Mayor
                </CardTitle>
                <p className="text-sm text-gray-600 mt-1">
                  {movimientos.length} movimientos
                </p>
              </div>
            </div>
            
            <div className="flex items-center space-x-2">
              {onFilter && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={onFilter}
                >
                  <Filter className="h-4 w-4 mr-2" />
                  Filtros
                </Button>
              )}
              
              {onPrint && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={onPrint}
                >
                  <Printer className="h-4 w-4 mr-2" />
                  Imprimir
                </Button>
              )}
              
              {onExport && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={onExport}
                >
                  <Download className="h-4 w-4 mr-2" />
                  Exportar
                </Button>
              )}
            </div>
          </div>
        </CardHeader>
      </Card>

      {/* Resumen de totales */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardContent className="p-4">
            <div className="text-center">
              <div className="text-sm text-gray-600 mb-2">Total Movimientos</div>
              <div className="text-2xl font-bold text-gray-900">
                {movimientos.length}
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
          <CardTitle className="flex items-center space-x-2">
            <FileText className="h-5 w-5" />
            <span>Movimientos del Libro Mayor</span>
            <Badge variant="secondary" className="text-xs">
              {movimientos.length} registros
            </Badge>
          </CardTitle>
        </CardHeader>
        
        <CardContent>
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-gray-300"></div>
              <span className="ml-2 text-gray-600">Cargando movimientos...</span>
            </div>
          ) : movimientos.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              No hay movimientos en el libro mayor
            </div>
          ) : (
            <div className="border rounded-lg overflow-hidden">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-3 text-left text-sm font-medium">Fecha</th>
                    <th className="px-4 py-3 text-left text-sm font-medium">Asiento</th>
                    <th className="px-4 py-3 text-left text-sm font-medium">Tipo</th>
                    <th className="px-4 py-3 text-left text-sm font-medium">Cuenta</th>
                    <th className="px-4 py-3 text-left text-sm font-medium">Descripción</th>
                    <th className="px-4 py-3 text-right text-sm font-medium">Débito</th>
                    <th className="px-4 py-3 text-right text-sm font-medium">Crédito</th>
                    <th className="px-4 py-3 text-right text-sm font-medium">Saldo</th>
                    <th className="px-4 py-3 text-left text-sm font-medium">Creado por</th>
                  </tr>
                </thead>
                <tbody>
                  {movimientos.map((movimiento, index) => (
                    <tr key={movimiento.id} className={cn(
                      'border-t hover:bg-gray-50 transition-colors',
                      index % 2 === 0 ? 'bg-white' : 'bg-gray-50/50'
                    )}>
                      <td className="px-4 py-3 text-sm">
                        <div className="flex items-center space-x-2">
                          <Calendar className="h-4 w-4 text-gray-500" />
                          <span>{formatISODate(movimiento.fecha_movimiento)}</span>
                        </div>
                      </td>
                      
                      <td className="px-4 py-3 text-sm">
                        <div className="flex items-center space-x-2">
                          <FileText className="h-4 w-4 text-gray-500" />
                          <span className="font-mono">{movimiento.numero_asiento}</span>
                        </div>
                      </td>
                      
                      <td className="px-4 py-3 text-sm">
                        <Badge className={cn('text-xs', getTipoColor(movimiento.tipo_asiento))}>
                          {movimiento.tipo_asiento}
                        </Badge>
                      </td>
                      
                      <td className="px-4 py-3 text-sm">
                        <div className="flex items-center space-x-2">
                          <FileText className="h-4 w-4 text-gray-500" />
                          <span className="font-mono">{movimiento.cuenta_contable}</span>
                        </div>
                      </td>
                      
                      <td className="px-4 py-3 text-sm">
                        <span className="text-gray-700">{movimiento.nombre_cuenta}</span>
                      </td>
                      
                      <td className="px-4 py-3 text-sm">
                        <span className="text-gray-700 max-w-xs truncate" title={movimiento.descripcion}>
                          {movimiento.descripcion || '-'}
                        </span>
                      </td>
                      
                      <td className="px-4 py-3 text-right text-sm">
                        {movimiento.valor_debito > 0 ? (
                          <div className="flex items-center justify-end space-x-2">
                            <DollarSign className="h-4 w-4 text-blue-600" />
                            <span className="font-mono text-blue-600">
                              {movimiento.valor_debito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                            </span>
                          </div>
                        ) : (
                          <span className="text-gray-400">-</span>
                        )}
                      </td>
                      
                      <td className="px-4 py-3 text-right text-sm">
                        {movimiento.valor_credito > 0 ? (
                          <div className="flex items-center justify-end space-x-2">
                            <DollarSign className="h-4 w-4 text-red-600" />
                            <span className="font-mono text-red-600">
                              {movimiento.valor_credito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                            </span>
                          </div>
                        ) : (
                          <span className="text-gray-400">-</span>
                        )}
                      </td>
                      
                      <td className="px-4 py-3 text-right text-sm">
                        <div className="flex items-center justify-end space-x-2">
                          {movimiento.saldo >= 0 ? (
                            <TrendingUp className="h-4 w-4 text-green-600" />
                          ) : (
                            <TrendingDown className="h-4 w-4 text-red-600" />
                          )}
                          <span className={cn(
                            'font-mono',
                            movimiento.saldo >= 0 ? 'text-green-600' : 'text-red-600'
                          )}>
                            ${Math.abs(movimiento.saldo).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                          </span>
                        </div>
                      </td>
                      
                      <td className="px-4 py-3 text-sm">
                        <div className="flex items-center space-x-2">
                          <User className="h-4 w-4 text-gray-500" />
                          <span>{movimiento.creado_por}</span>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

export default LibroMayorView