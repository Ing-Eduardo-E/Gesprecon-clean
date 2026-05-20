/**
 * Componente para el Balance General
 */

import React, { useState, useMemo } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Label } from '@/components/ui/label'
import {
  Download,
  Printer,
  FileText,
  TrendingUp,
  TrendingDown,
  DollarSign,
  Filter
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { formatISODate } from '@/utils/dateUtils'

// Definición temporal del tipo hasta crear los archivos de tipos
interface CuentaBalance extends Record<string, unknown> {
  codigo: string
  nombre: string
  saldo_actual: number
  saldo_anterior: number
  variacion: number
  variacion_porcentaje: number
  nivel: number
  naturaleza: 'DEUDORA' | 'ACREEDORA'
}

interface BalanceGeneralData {
  periodo_actual: string
  periodo_anterior: string
  fecha_corte: string
  activo_corriente: CuentaBalance[]
  activo_no_corriente: CuentaBalance[]
  pasivo_corriente: CuentaBalance[]
  pasivo_no_corriente: CuentaBalance[]
  patrimonio: CuentaBalance[]
  total_activo_corriente: number
  total_activo_no_corriente: number
  total_activo: number
  total_pasivo_corriente: number
  total_pasivo_no_corriente: number
  total_pasivo: number
  total_patrimonio: number
  total_pasivo_patrimonio: number
}

interface BalanceGeneralProps {
  data: BalanceGeneralData
  loading?: boolean
  onExport?: () => void
  onPrint?: () => void
  onFilter?: () => void
  className?: string
}

const BalanceGeneral: React.FC<BalanceGeneralProps> = ({
  data,
  onExport,
  onPrint,
  onFilter,
  className
}) => {
  const [vistaDetallada, setVistaDetallada] = useState(false)
  const [mostrarVariaciones, setMostrarVariaciones] = useState(true)

  // Calcular totales y variaciones
  const resumen = useMemo(() => {
    const calcularTotal = (cuentas: CuentaBalance[]) => {
      return cuentas.reduce((sum, cuenta) => sum + cuenta.saldo_actual, 0)
    }

    return {
      total_activo_corriente: calcularTotal(data.activo_corriente),
      total_activo_no_corriente: calcularTotal(data.activo_no_corriente),
      total_activo: calcularTotal([...data.activo_corriente, ...data.activo_no_corriente]),
      total_pasivo_corriente: calcularTotal(data.pasivo_corriente),
      total_pasivo_no_corriente: calcularTotal(data.pasivo_no_corriente),
      total_pasivo: calcularTotal([...data.pasivo_corriente, ...data.pasivo_no_corriente]),
      total_patrimonio: calcularTotal(data.patrimonio),
      total_pasivo_patrimonio: calcularTotal([
        ...data.pasivo_corriente,
        ...data.pasivo_no_corriente,
        ...data.patrimonio
      ])
    }
  }, [data])

  const renderCuenta = (cuenta: CuentaBalance, nivel: number = 0) => {
    const variacionPositiva = cuenta.variacion > 0
    const tieneVariacion = cuenta.variacion !== 0

    return (
      <tr key={cuenta.codigo} className="border-t hover:bg-gray-50">
        <td className={cn('px-4 py-2', `pl-${4 + nivel * 4}`)}>
          <div className="flex items-center space-x-2">
            <span className="font-mono text-sm text-gray-500">{cuenta.codigo}</span>
            <span className="text-sm">{cuenta.nombre}</span>
          </div>
        </td>
        <td className="px-4 py-2 text-right font-mono text-sm">
          ${cuenta.saldo_actual.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
        </td>
        {mostrarVariaciones && (
          <>
            <td className="px-4 py-2 text-right font-mono text-sm text-gray-600">
              ${cuenta.saldo_anterior.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
            </td>
            <td className="px-4 py-2 text-right font-mono text-sm">
              {tieneVariacion && (
                <div className="flex items-center justify-end space-x-1">
                  {variacionPositiva ? (
                    <TrendingUp className="h-3 w-3 text-green-600" />
                  ) : (
                    <TrendingDown className="h-3 w-3 text-red-600" />
                  )}
                  <span className={cn(
                    'font-medium',
                    variacionPositiva ? 'text-green-600' : 'text-red-600'
                  )}>
                    ${Math.abs(cuenta.variacion).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                  </span>
                </div>
              )}
            </td>
            <td className="px-4 py-2 text-right font-mono text-sm">
              {tieneVariacion && (
                <div className={cn(
                  'inline-flex items-center px-2 py-1 rounded-full text-xs font-medium',
                  variacionPositiva ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                )}>
                  {variacionPositiva ? '+' : ''}{cuenta.variacion_porcentaje.toFixed(2)}%
                </div>
              )}
            </td>
          </>
        )}
      </tr>
    )
  }

  const renderSeccion = (titulo: string, cuentas: CuentaBalance[], total: number) => {
    return (
      <div className="space-y-2">
        <h4 className="font-semibold text-gray-900 flex items-center space-x-2">
          <DollarSign className="h-4 w-4" />
          <span>{titulo}</span>
          <Badge variant="secondary" className="text-xs">
            ${total.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </Badge>
        </h4>
        <div className="border rounded-lg overflow-hidden">
          <table className="w-full">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-sm font-medium">Cuenta</th>
                <th className="px-4 py-3 text-right text-sm font-medium">Saldo Actual</th>
                {mostrarVariaciones && (
                  <>
                    <th className="px-4 py-3 text-right text-sm font-medium">Saldo Anterior</th>
                    <th className="px-4 py-3 text-right text-sm font-medium">Variación</th>
                    <th className="px-4 py-3 text-right text-sm font-medium">% Variación</th>
                  </>
                )}
              </tr>
            </thead>
            <tbody>
              {cuentas.map(cuenta => renderCuenta(cuenta))}
              <tr className="bg-gray-100 font-semibold">
                <td className="px-4 py-3 text-right">Total {titulo}:</td>
                <td className="px-4 py-3 text-right font-mono">
                  ${total.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </td>
                {mostrarVariaciones && (
                  <>
                    <td className="px-4 py-3"></td>
                    <td className="px-4 py-3"></td>
                    <td className="px-4 py-3"></td>
                  </>
                )}
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    )
  }

  return (
    <div className={cn('space-y-6', className)}>
      {/* Header */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-xl flex items-center space-x-2">
                <FileText className="h-6 w-6" />
                <span>Balance General</span>
              </CardTitle>
              <p className="text-sm text-gray-600 mt-1">
                Al {formatISODate(data.fecha_corte, {
                  weekday: 'long',
                  year: 'numeric',
                  month: 'long',
                  day: 'numeric'
                })}
              </p>
            </div>
            
            <div className="flex items-center space-x-2">
              <div className="flex items-center space-x-2 mr-4">
                <Label htmlFor="vista">Vista:</Label>
                <Select value={vistaDetallada ? 'detallada' : 'resumida'} onValueChange={(value) => setVistaDetallada(value === 'detallada')}>
                  <SelectTrigger className="w-32">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="resumida">Resumida</SelectItem>
                    <SelectItem value="detallada">Detallada</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              
              <div className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  id="variaciones"
                  checked={mostrarVariaciones}
                  onChange={(e) => setMostrarVariaciones(e.target.checked)}
                  className="rounded"
                  aria-label="Mostrar variaciones"
                />
                <Label htmlFor="variaciones">Mostrar variaciones</Label>
              </div>
              
              {onFilter && (
                <Button variant="outline" size="sm" onClick={onFilter}>
                  <Filter className="h-4 w-4 mr-2" />
                  Filtros
                </Button>
              )}
              
              {onPrint && (
                <Button variant="outline" size="sm" onClick={onPrint}>
                  <Printer className="h-4 w-4 mr-2" />
                  Imprimir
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
      </Card>

      {/* Resumen General */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Total Activo</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              <DollarSign className="h-5 w-5 text-blue-600" />
              <span className="text-2xl font-bold text-blue-600">
                ${resumen.total_activo.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Total Pasivo</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              <DollarSign className="h-5 w-5 text-red-600" />
              <span className="text-2xl font-bold text-red-600">
                ${resumen.total_pasivo.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Total Patrimonio</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              <DollarSign className="h-5 w-5 text-green-600" />
              <span className="text-2xl font-bold text-green-600">
                ${resumen.total_patrimonio.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Balance General Detallado */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* ACTIVO */}
        <div className="space-y-6">
          <h3 className="text-lg font-semibold text-gray-900 border-b pb-2">ACTIVO</h3>
          
          {/* Activo Corriente */}
          {renderSeccion(
            'Activo Corriente',
            vistaDetallada ? data.activo_corriente : data.activo_corriente.filter(c => c.nivel <= 2),
            resumen.total_activo_corriente
          )}
          
          {/* Activo No Corriente */}
          {renderSeccion(
            'Activo No Corriente',
            vistaDetallada ? data.activo_no_corriente : data.activo_no_corriente.filter(c => c.nivel <= 2),
            resumen.total_activo_no_corriente
          )}
          
          {/* Total Activo */}
          <Card className="bg-blue-50 border-blue-200">
            <CardContent className="pt-6">
              <div className="flex justify-between items-center">
                <span className="text-lg font-semibold text-blue-900">TOTAL ACTIVO</span>
                <span className="text-xl font-bold text-blue-900">
                  ${resumen.total_activo.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* PASIVO Y PATRIMONIO */}
        <div className="space-y-6">
          <h3 className="text-lg font-semibold text-gray-900 border-b pb-2">PASIVO Y PATRIMONIO</h3>
          
          {/* Pasivo Corriente */}
          {renderSeccion(
            'Pasivo Corriente',
            vistaDetallada ? data.pasivo_corriente : data.pasivo_corriente.filter(c => c.nivel <= 2),
            resumen.total_pasivo_corriente
          )}
          
          {/* Pasivo No Corriente */}
          {renderSeccion(
            'Pasivo No Corriente',
            vistaDetallada ? data.pasivo_no_corriente : data.pasivo_no_corriente.filter(c => c.nivel <= 2),
            resumen.total_pasivo_no_corriente
          )}
          
          {/* Patrimonio */}
          {renderSeccion(
            'Patrimonio',
            vistaDetallada ? data.patrimonio : data.patrimonio.filter(c => c.nivel <= 2),
            resumen.total_patrimonio
          )}
          
          {/* Total Pasivo y Patrimonio */}
          <Card className="bg-green-50 border-green-200">
            <CardContent className="pt-6">
              <div className="flex justify-between items-center">
                <span className="text-lg font-semibold text-green-900">TOTAL PASIVO Y PATRIMONIO</span>
                <span className="text-xl font-bold text-green-900">
                  ${resumen.total_pasivo_patrimonio.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}

export default BalanceGeneral