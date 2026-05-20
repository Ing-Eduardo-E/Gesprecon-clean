/**
 * Tabla para mostrar detalles de asientos contables
 */

import React from 'react'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { 
  Edit,
  Trash2,
  FileText,
  DollarSign
} from 'lucide-react'
import { cn } from '@/lib/utils'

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

interface DetalleAsientoTableProps {
  detalles: DetalleAsiento[]
  loading?: boolean
  onEdit?: (detalle: DetalleAsiento, index: number) => void
  onDelete?: (detalle: DetalleAsiento, index: number) => void
  soloLectura?: boolean
  showActions?: boolean
  className?: string
}

const DetalleAsientoTable: React.FC<DetalleAsientoTableProps> = ({
  detalles,
  loading = false,
  onEdit,
  onDelete,
  soloLectura = false,
  showActions = true,
  className
}) => {
  const totalDebito = detalles.reduce((sum, detalle) => sum + detalle.valor_debito, 0)
  const totalCredito = detalles.reduce((sum, detalle) => sum + detalle.valor_credito, 0)
  const estaBalanceado = Math.abs(totalDebito - totalCredito) < 0.01

  return (
    <div className={cn('w-full', className)}>
      {/* Tabla de detalles */}
      <div className="border dark:border-slate-700 rounded-lg overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-24 px-4 py-3 text-left text-sm font-medium">
                Cuenta
              </TableHead>
              <TableHead className="px-4 py-3 text-left text-sm font-medium">
                Nombre Cuenta
              </TableHead>
              <TableHead className="px-4 py-3 text-left text-sm font-medium">
                Descripción
              </TableHead>
              <TableHead className="w-32 px-4 py-3 text-right text-sm font-medium">
                Débito
              </TableHead>
              <TableHead className="w-32 px-4 py-3 text-right text-sm font-medium">
                Crédito
              </TableHead>
              <TableHead className="w-32 px-4 py-3 text-left text-sm font-medium">
                NIT
              </TableHead>
              <TableHead className="w-32 px-4 py-3 text-left text-sm font-medium">
                Centro Costo
              </TableHead>
              {showActions && (
                <TableHead className="w-24 px-4 py-3 text-center text-sm font-medium">
                  Acciones
                </TableHead>
              )}
            </TableRow>
          </TableHeader>
          
          <TableBody>
            {loading ? (
              <TableRow>
                <TableCell colSpan={showActions ? 8 : 7} className="text-center py-8">
                  <div className="flex items-center justify-center">
                    <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-gray-300"></div>
                    <span className="ml-2 text-gray-600">Cargando detalles...</span>
                  </div>
                </TableCell>
              </TableRow>
            ) : detalles.length === 0 ? (
              <TableRow>
                <TableCell colSpan={showActions ? 8 : 7} className="text-center py-8 text-gray-500">
                  No hay detalles para mostrar
                </TableCell>
              </TableRow>
            ) : (
              detalles.map((detalle, index) => (
                <TableRow 
                  key={detalle.id} 
                  className={cn(
                    'hover:bg-gray-50 transition-colors',
                    index % 2 === 0 ? 'bg-white' : 'bg-gray-50/50'
                  )}
                >
                  <TableCell className="px-4 py-3">
                    <div className="flex items-center space-x-2">
                      <FileText className="h-4 w-4 text-gray-500" />
                      <span className="font-mono text-sm font-medium">
                        {detalle.cuenta_contable}
                      </span>
                    </div>
                  </TableCell>
                  
                  <TableCell className="px-4 py-3">
                    <span className="text-sm">{detalle.nombre_cuenta}</span>
                  </TableCell>
                  
                  <TableCell className="px-4 py-3">
                    <span className="text-sm text-gray-700">
                      {detalle.descripcion || '-'}
                    </span>
                  </TableCell>
                  
                  <TableCell className="px-4 py-3 text-right">
                    {detalle.valor_debito > 0 ? (
                      <div className="flex items-center justify-end space-x-2">
                        <DollarSign className="h-4 w-4 text-blue-600" />
                        <span className="font-mono text-sm font-medium text-blue-600">
                          {detalle.valor_debito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                        </span>
                      </div>
                    ) : (
                      <span className="text-gray-400">-</span>
                    )}
                  </TableCell>
                  
                  <TableCell className="px-4 py-3 text-right">
                    {detalle.valor_credito > 0 ? (
                      <div className="flex items-center justify-end space-x-2">
                        <DollarSign className="h-4 w-4 text-red-600" />
                        <span className="font-mono text-sm font-medium text-red-600">
                          {detalle.valor_credito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                        </span>
                      </div>
                    ) : (
                      <span className="text-gray-400">-</span>
                    )}
                  </TableCell>
                  
                  <TableCell className="px-4 py-3">
                    <span className="text-sm text-gray-600">
                      {detalle.nit || '-'}
                    </span>
                  </TableCell>
                  
                  <TableCell className="px-4 py-3">
                    <span className="text-sm text-gray-600">
                      {detalle.centro_costo || '-'}
                    </span>
                  </TableCell>
                  
                  {showActions && (
                    <TableCell className="px-4 py-3">
                      <div className="flex items-center justify-center space-x-1">
                        {onEdit && !soloLectura && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => onEdit(detalle, index)}
                            className="h-8 w-8 p-0"
                          >
                            <Edit className="h-4 w-4" />
                          </Button>
                        )}
                        
                        {onDelete && !soloLectura && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => onDelete(detalle, index)}
                            className="h-8 w-8 p-0 text-red-600 hover:text-red-800"
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        )}
                      </div>
                    </TableCell>
                  )}
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Resumen de totales */}
      <div className="mt-6 border-t pt-6">
        <div className="grid grid-cols-3 gap-4">
          <div className="text-center p-4 bg-blue-50 rounded-lg">
            <div className="text-sm text-gray-600 mb-2">Total Débito</div>
            <div className="flex items-center justify-center space-x-2">
              <DollarSign className="h-5 w-5 text-blue-600" />
              <span className="text-xl font-bold text-blue-600">
                ${totalDebito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </div>
          
          <div className="text-center p-4 bg-red-50 rounded-lg">
            <div className="text-sm text-gray-600 mb-2">Total Crédito</div>
            <div className="flex items-center justify-center space-x-2">
              <DollarSign className="h-5 w-5 text-red-600" />
              <span className="text-xl font-bold text-red-600">
                ${totalCredito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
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
                Diferencia: ${Math.abs(totalDebito - totalCredito).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </p>
            )}
          </div>
        </div>
        
        {/* Información adicional */}
        <div className="mt-4 text-center">
          <Badge variant="secondary" className="text-xs">
            {detalles.length} movimiento{detalles.length !== 1 ? 's' : ''} en el asiento
          </Badge>
        </div>
      </div>
    </div>
  )
}

export default DetalleAsientoTable