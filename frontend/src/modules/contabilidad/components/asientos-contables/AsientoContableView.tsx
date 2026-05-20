/**
 * Vista detallada de un asiento contable
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  Edit,
  X,
  FileText,
  User,
  DollarSign,
  ArrowLeft,
  Download,
  Printer
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { formatISODate } from '@/utils/dateUtils'

// Definición temporal del tipo hasta crear los archivos de tipos
interface DetalleAsiento extends Record<string, unknown> {
  id: string
  cuenta_contable: string
  nombre_cuenta: string
  descripcion: string
  valor_debito: number
  valor_credito: number
  nit?: string
  centro_costo?: string
  documento_referencia?: string
}

interface AsientoContable extends Record<string, unknown> {
  id: string
  numero_asiento: string
  fecha_asiento: string
  tipo_asiento: 'APERTURA' | 'AJUSTE' | 'CIERRE' | 'DIARIO'
  descripcion: string
  total_debito: number
  total_credito: number
  estado: 'BORRADOR' | 'REGISTRADO' | 'APROBADO' | 'ANULADO'
  creado_por?: string
  fecha_creacion?: string
  detalles: DetalleAsiento[]
}

interface AsientoContableViewProps {
  asiento: AsientoContable
  onEdit?: (asiento: AsientoContable) => void
  onClose?: () => void
  onPrint?: () => void
  onExport?: () => void
  soloLectura?: boolean
  className?: string
}

const AsientoContableView: React.FC<AsientoContableViewProps> = ({
  asiento,
  onEdit,
  onClose,
  onPrint,
  onExport,
  soloLectura = false,
  className
}) => {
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

  const estaBalanceado = Math.abs(asiento.total_debito - asiento.total_credito) < 0.01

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
                  Asiento Contable #{asiento.numero_asiento}
                </CardTitle>
                <p className="text-sm text-gray-600 mt-1">
                  {formatISODate(asiento.fecha_asiento, {
                    weekday: 'long',
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric'
                  })}
                </p>
              </div>
            </div>
            
            <div className="flex items-center space-x-2">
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
              
              {onEdit && !soloLectura && asiento.estado !== 'APROBADO' && asiento.estado !== 'ANULADO' && (
                <Button
                  size="sm"
                  onClick={() => onEdit(asiento)}
                >
                  <Edit className="h-4 w-4 mr-2" />
                  Editar
                </Button>
              )}
              
              {onClose && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={onClose}
                >
                  <X className="h-4 w-4" />
                </Button>
              )}
            </div>
          </div>
        </CardHeader>
      </Card>

      {/* Información principal del asiento */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Información General</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-600">Tipo de Asiento:</span>
              <Badge className={cn('text-xs', getTipoColor(asiento.tipo_asiento))}>
                {asiento.tipo_asiento}
              </Badge>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-600">Estado:</span>
              <Badge className={cn('text-xs', getEstadoColor(asiento.estado))}>
                {asiento.estado}
              </Badge>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-600">Creado por:</span>
              <div className="flex items-center space-x-2">
                <User className="h-4 w-4 text-gray-500" />
                <span className="text-sm">{asiento.creado_por || 'N/A'}</span>
              </div>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-600">Fecha de Creación:</span>
              <span className="text-sm">
                {asiento.fecha_creacion 
                  ? formatISODate(asiento.fecha_creacion)
                  : 'N/A'
                }
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Descripción</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-gray-700">
              {asiento.descripcion || 'Sin descripción'}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Resumen de totales */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Resumen de Totales</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-3 gap-4">
            <div className="text-center p-4 bg-blue-50 rounded-lg">
              <div className="text-sm text-gray-600 mb-2">Total Débito</div>
              <div className="flex items-center justify-center space-x-2">
                <DollarSign className="h-5 w-5 text-blue-600" />
                <span className="text-xl font-bold text-blue-600">
                  ${asiento.total_debito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
            </div>
            
            <div className="text-center p-4 bg-red-50 rounded-lg">
              <div className="text-sm text-gray-600 mb-2">Total Crédito</div>
              <div className="flex items-center justify-center space-x-2">
                <DollarSign className="h-5 w-5 text-red-600" />
                <span className="text-xl font-bold text-red-600">
                  ${asiento.total_credito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
            </div>
            
            <div className={cn(
              'text-center p-4 rounded-lg',
              estaBalanceado ? 'bg-green-50' : 'bg-yellow-50'
            )}>
              <div className="text-sm text-gray-600 mb-2">Balance</div>
              <div className="flex items-center justify-center space-x-2">
                <DollarSign className={cn(
                  'h-5 w-5',
                  estaBalanceado ? 'text-green-600' : 'text-yellow-600'
                )} />
                <span className={cn(
                  'text-xl font-bold',
                  estaBalanceado ? 'text-green-600' : 'text-yellow-600'
                )}>
                  {estaBalanceado ? 'BALANCEADO' : 'DESBALANCEADO'}
                </span>
              </div>
              {!estaBalanceado && (
                <p className="text-xs text-yellow-700 mt-2">
                  Diferencia: ${Math.abs(asiento.total_debito - asiento.total_credito).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </p>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Detalles del asiento */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center space-x-2">
            <FileText className="h-5 w-5" />
            <span>Detalles del Asiento</span>
            <Badge variant="secondary" className="text-xs">
              {asiento.detalles.length} movimientos
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="border rounded-lg overflow-hidden">
            <table className="w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-sm font-medium">Cuenta</th>
                  <th className="px-4 py-3 text-left text-sm font-medium">Nombre Cuenta</th>
                  <th className="px-4 py-3 text-left text-sm font-medium">Descripción</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">Débito</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">Crédito</th>
                </tr>
              </thead>
              <tbody>
                {asiento.detalles.map((detalle, index) => (
                  <tr key={detalle.id} className={cn(
                    'border-t hover:bg-gray-50',
                    index % 2 === 0 ? 'bg-white' : 'bg-gray-50/50'
                  )}>
                    <td className="px-4 py-3 font-mono text-sm">
                      {detalle.cuenta_contable}
                    </td>
                    <td className="px-4 py-3 text-sm">
                      {detalle.nombre_cuenta}
                    </td>
                    <td className="px-4 py-3 text-sm">
                      {detalle.descripcion || '-'}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm">
                      {detalle.valor_debito > 0 ? (
                        <span className="text-blue-600">
                          ${detalle.valor_debito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                        </span>
                      ) : (
                        '-'
                      )}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-sm">
                      {detalle.valor_credito > 0 ? (
                        <span className="text-red-600">
                          ${detalle.valor_credito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                        </span>
                      ) : (
                        '-'
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            
            {asiento.detalles.length === 0 && (
              <div className="text-center py-8 text-gray-500">
                No hay movimientos en este asiento
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

export default AsientoContableView