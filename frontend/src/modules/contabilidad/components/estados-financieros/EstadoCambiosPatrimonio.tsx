/**
 * Componente para el Estado de Cambios en el Patrimonio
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
  TrendingUp,
  TrendingDown,
  DollarSign,
  Filter,
  ArrowUpRight,
  ArrowDownRight,
  Users,
  Target
} from 'lucide-react'
import { cn } from '@/lib/utils'

// Definición temporal del tipo hasta crear los archivos de tipos
interface CuentaPatrimonio extends Record<string, unknown> {
  codigo: string
  nombre: string
  saldo_inicial: number
  adiciones: number
  deducciones: number
  saldo_final: number
  variacion: number
  variacion_porcentaje: number
  nivel?: number
}

interface MovimientoPatrimonio extends Record<string, unknown> {
  concepto: string
  valor: number
  tipo: 'ADICION' | 'DEDUCCION'
  descripcion?: string
}

interface EstadoCambiosPatrimonioData {
  periodo_actual: string
  periodo_anterior: string
  fecha_corte: string
  cuentas_patrimonio: CuentaPatrimonio[]
  movimientos_periodo: MovimientoPatrimonio[]
  total_patrimonio_inicial: number
  total_adiciones: number
  total_deducciones: number
  total_patrimonio_final: number
  utilidad_ejercicio_actual: number
  utilidad_ejercicios_anteriores: number
  dividendos_declarados: number
  nuevas_aportaciones: number
  retiros_aportaciones: number
  revalorizaciones_patrimonio: number
  ajustes_patrimonio: number
}

interface EstadoCambiosPatrimonioProps {
  data: EstadoCambiosPatrimonioData
  loading?: boolean
  onExport?: () => void
  onPrint?: () => void
  onFilter?: () => void
  className?: string
}

const EstadoCambiosPatrimonio: React.FC<EstadoCambiosPatrimonioProps> = ({
  data,
  onExport,
  onPrint,
  onFilter,
  className
}) => {
  const [vistaDetallada, setVistaDetallada] = useState(false)
  const [mostrarVariaciones, setMostrarVariaciones] = useState(true)

  // Análisis de cambios en el patrimonio
  const analisis = useMemo(() => {
    const calcularVariacionPorcentual = (final: number, inicial: number) => {
      if (inicial === 0) return final > 0 ? 100 : 0
      return ((final - inicial) / inicial) * 100
    }

    return {
      variacion_total: calcularVariacionPorcentual(data.total_patrimonio_final, data.total_patrimonio_inicial),
      crecimiento_patrimonial: data.total_adiciones - data.total_deducciones,
      rentabilidad_patrimonio: data.total_patrimonio_inicial > 0 
        ? (data.utilidad_ejercicio_actual / data.total_patrimonio_inicial) * 100 
        : 0,
      proporcion_utilidad_retenida: data.utilidad_ejercicio_actual > 0
        ? ((data.utilidad_ejercicio_actual - data.dividendos_declarados) / data.utilidad_ejercicio_actual) * 100
        : 0
    }
  }, [data])

  const renderCuentaPatrimonio = (cuenta: CuentaPatrimonio) => {
    const variacionPositiva = cuenta.variacion > 0
    const tieneVariacion = cuenta.variacion !== 0

    return (
      <tr key={cuenta.codigo} className="border-t hover:bg-gray-50">
        <td className="px-4 py-2">
          <div className="flex items-center space-x-2">
            <span className="font-mono text-sm text-gray-500">{cuenta.codigo}</span>
            <span className="text-sm">{cuenta.nombre}</span>
          </div>
        </td>
        <td className="px-4 py-2 text-right font-mono text-sm">
          ${cuenta.saldo_inicial.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
        </td>
        <td className="px-4 py-2 text-right font-mono text-sm text-green-600">
          ${cuenta.adiciones.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
        </td>
        <td className="px-4 py-2 text-right font-mono text-sm text-red-600">
          ${cuenta.deducciones.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
        </td>
        <td className="px-4 py-2 text-right font-mono text-sm font-semibold">
          ${cuenta.saldo_final.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
        </td>
        {mostrarVariaciones && (
          <>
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

  const renderMovimiento = (movimiento: MovimientoPatrimonio, index: number) => {
    const esAdicion = movimiento.tipo === 'ADICION'
    
    return (
      <tr key={index} className="border-t hover:bg-gray-50">
        <td className="px-4 py-2">
          <div className="flex items-center space-x-2">
            {esAdicion ? (
              <ArrowUpRight className="h-4 w-4 text-green-600" />
            ) : (
              <ArrowDownRight className="h-4 w-4 text-red-600" />
            )}
            <span className="text-sm">{movimiento.concepto}</span>
          </div>
          {movimiento.descripcion && (
            <p className="text-xs text-gray-600 mt-1">{movimiento.descripcion}</p>
          )}
        </td>
        <td className="px-4 py-2 text-right font-mono text-sm">
          <span className={cn(
            esAdicion ? 'text-green-600' : 'text-red-600'
          )}>
            {esAdicion ? '+' : '-'}${Math.abs(movimiento.valor as number).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </span>
        </td>
      </tr>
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
                <Users className="h-6 w-6" />
                <span>Estado de Cambios en el Patrimonio</span>
              </CardTitle>
              <p className="text-sm text-gray-600 mt-1">
                Período: {data.periodo_actual}
                {data.periodo_anterior && ` vs ${data.periodo_anterior}`}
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
                <Label htmlFor="variaciones">Variaciones</Label>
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

      {/* Resumen de Indicadores */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Variación Total</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              {analisis.variacion_total >= 0 ? (
                <ArrowUpRight className="h-5 w-5 text-green-600" />
              ) : (
                <ArrowDownRight className="h-5 w-5 text-red-600" />
              )}
              <span className={cn(
                'text-xl font-bold',
                analisis.variacion_total >= 0 ? 'text-green-600' : 'text-red-600'
              )}>
                {analisis.variacion_total >= 0 ? '+' : ''}{analisis.variacion_total.toFixed(2)}%
              </span>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Crecimiento Patrimonial</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              <DollarSign className="h-5 w-5 text-blue-600" />
              <span className={cn(
                'text-xl font-bold',
                analisis.crecimiento_patrimonial >= 0 ? 'text-blue-600' : 'text-red-600'
              )}>
                ${Math.abs(analisis.crecimiento_patrimonial).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Rentabilidad Patrimonio</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              <Target className="h-5 w-5 text-purple-600" />
              <span className="text-xl font-bold text-purple-600">
                {analisis.rentabilidad_patrimonio.toFixed(2)}%
              </span>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Patrimonio Final</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              <DollarSign className="h-5 w-5 text-green-600" />
              <span className="text-xl font-bold text-green-600">
                ${data.total_patrimonio_final.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Tabla de Cambios en el Patrimonio */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Análisis por Cuentas de Patrimonio</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="border rounded-lg overflow-hidden">
            <table className="w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-sm font-medium">Cuenta</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">Saldo Inicial</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">Adiciones</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">Deducciones</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">Saldo Final</th>
                  {mostrarVariaciones && (
                    <>
                      <th className="px-4 py-3 text-right text-sm font-medium">Variación</th>
                      <th className="px-4 py-3 text-right text-sm font-medium">% Variación</th>
                    </>
                  )}
                </tr>
              </thead>
              <tbody>
                {vistaDetallada
                  ? data.cuentas_patrimonio.map(cuenta => renderCuentaPatrimonio(cuenta))
                  : data.cuentas_patrimonio.filter(c => (c.nivel ?? 0) <= 2).map(cuenta => renderCuentaPatrimonio(cuenta))
                }
                <tr className="bg-gray-100 font-bold">
                  <td className="px-4 py-3">TOTALES</td>
                  <td className="px-4 py-3 text-right font-mono">
                    ${data.total_patrimonio_inicial.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-green-600">
                    ${data.total_adiciones.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-red-600">
                    ${data.total_deducciones.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">
                    ${data.total_patrimonio_final.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                  </td>
                  {mostrarVariaciones && (
                    <>
                      <td className="px-4 py-3 text-right font-mono">
                        <span className={cn(
                          analisis.crecimiento_patrimonial >= 0 ? 'text-green-600' : 'text-red-600'
                        )}>
                          ${Math.abs(analisis.crecimiento_patrimonial).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right font-mono">
                        <div className={cn(
                          'inline-flex items-center px-2 py-1 rounded-full text-xs font-medium',
                          analisis.variacion_total >= 0 ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                        )}>
                          {analisis.variacion_total >= 0 ? '+' : ''}{analisis.variacion_total.toFixed(2)}%
                        </div>
                      </td>
                    </>
                  )}
                </tr>
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Detalle de Movimientos del Período */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center space-x-2">
              <ArrowUpRight className="h-5 w-5 text-green-600" />
              <span>Adiciones al Patrimonio</span>
              <Badge variant="secondary" className="text-xs">
                ${data.total_adiciones.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <div className="flex justify-between items-center p-3 bg-green-50 rounded-lg">
                <span className="text-sm font-medium">Utilidad del Ejercicio</span>
                <span className="text-sm font-bold text-green-700">
                  ${data.utilidad_ejercicio_actual.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
              
              <div className="flex justify-between items-center p-3 bg-green-50 rounded-lg">
                <span className="text-sm font-medium">Nuevas Aportaciones</span>
                <span className="text-sm font-bold text-green-700">
                  ${data.nuevas_aportaciones.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
              
              <div className="flex justify-between items-center p-3 bg-green-50 rounded-lg">
                <span className="text-sm font-medium">Revalorizaciones</span>
                <span className="text-sm font-bold text-green-700">
                  ${data.revalorizaciones_patrimonio.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
              
              {vistaDetallada && data.movimientos_periodo
                .filter(m => m.tipo === 'ADICION')
                .map((movimiento, index) => renderMovimiento(movimiento, index))
              }
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center space-x-2">
              <ArrowDownRight className="h-5 w-5 text-red-600" />
              <span>Deducciones del Patrimonio</span>
              <Badge variant="secondary" className="text-xs">
                ${data.total_deducciones.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <div className="flex justify-between items-center p-3 bg-red-50 rounded-lg">
                <span className="text-sm font-medium">Dividendos Declarados</span>
                <span className="text-sm font-bold text-red-700">
                  ${data.dividendos_declarados.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
              
              <div className="flex justify-between items-center p-3 bg-red-50 rounded-lg">
                <span className="text-sm font-medium">Retiros de Aportaciones</span>
                <span className="text-sm font-bold text-red-700">
                  ${data.retiros_aportaciones.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
              
              <div className="flex justify-between items-center p-3 bg-red-50 rounded-lg">
                <span className="text-sm font-medium">Ajustes Patrimonio</span>
                <span className="text-sm font-bold text-red-700">
                  ${data.ajustes_patrimonio.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
              
              {vistaDetallada && data.movimientos_periodo
                .filter(m => m.tipo === 'DEDUCCION')
                .map((movimiento, index) => renderMovimiento(movimiento, index))
              }
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

export default EstadoCambiosPatrimonio