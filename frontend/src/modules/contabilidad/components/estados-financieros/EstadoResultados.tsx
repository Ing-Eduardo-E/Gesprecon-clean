/**
 * Componente para el Estado de Resultados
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
  Filter,
  Target,
  ArrowUpRight,
  ArrowDownRight
} from 'lucide-react'
import { cn } from '@/lib/utils'

// Definición temporal del tipo hasta crear los archivos de tipos
interface CuentaResultado extends Record<string, unknown> {
  codigo: string
  nombre: string
  valor_actual: number
  valor_anterior: number
  variacion: number
  variacion_porcentaje: number
  nivel: number
  naturaleza: 'DEUDORA' | 'ACREEDORA'
  porcentaje_ventas?: number
}

interface EstadoResultadosData {
  periodo_actual: string
  periodo_anterior: string
  fecha_corte: string
  ingresos_operacionales: CuentaResultado[]
  costos_ventas: CuentaResultado[]
  gastos_operacionales: CuentaResultado[]
  otros_ingresos: CuentaResultado[]
  otros_gastos: CuentaResultado[]
  total_ingresos_operacionales: number
  total_costos_ventas: number
  utilidad_bruta: number
  total_gastos_operacionales: number
  utilidad_operacional: number
  total_otras_rentas: number
  total_gastos_no_operacionales: number
  utilidad_antes_impuestos: number
  impuestos: number
  utilidad_neta: number
  ventas_netas: number
}

interface EstadoResultadosProps {
  data: EstadoResultadosData
  loading?: boolean
  onExport?: () => void
  onPrint?: () => void
  onFilter?: () => void
  className?: string
}

const EstadoResultados: React.FC<EstadoResultadosProps> = ({
  data,
  onExport,
  onPrint,
  onFilter,
  className
}) => {
  const [vistaDetallada, setVistaDetallada] = useState(false)
  const [mostrarVariaciones, setMostrarVariaciones] = useState(true)
  const [mostrarPorcentajes, setMostrarPorcentajes] = useState(true)

  // Calcular márgenes y ratios
  const analisis = useMemo(() => {
    const calcularMargen = (valor: number, base: number) => {
      if (base === 0) return 0
      return (valor / base) * 100
    }

    return {
      margen_bruto: calcularMargen(data.utilidad_bruta, data.ventas_netas),
      margen_operacional: calcularMargen(data.utilidad_operacional, data.ventas_netas),
      margen_neto: calcularMargen(data.utilidad_neta, data.ventas_netas),
      rentabilidad_patrimonio: 0, // Se necesitaría datos adicionales
      rentabilidad_activos: 0 // Se necesitaría datos adicionales
    }
  }, [data])

  const renderCuenta = (cuenta: CuentaResultado, nivel: number = 0, esNegativo = false) => {
    const variacionPositiva = cuenta.variacion > 0
    const tieneVariacion = cuenta.variacion !== 0
    const valorMostrar = esNegativo ? -Math.abs(cuenta.valor_actual) : cuenta.valor_actual

    return (
      <tr key={cuenta.codigo} className="border-t hover:bg-gray-50">
        <td className={cn('px-4 py-2', `pl-${4 + nivel * 4}`)}>
          <div className="flex items-center space-x-2">
            <span className="font-mono text-sm text-gray-500">{cuenta.codigo}</span>
            <span className="text-sm">{cuenta.nombre}</span>
          </div>
        </td>
        <td className="px-4 py-2 text-right font-mono text-sm">
          <span className={cn(esNegativo && 'text-red-600')}>
            ${Math.abs(valorMostrar).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </span>
        </td>
        {mostrarPorcentajes && cuenta.porcentaje_ventas && (
          <td className="px-4 py-2 text-right font-mono text-sm">
            <Badge variant="outline" className="text-xs">
              {cuenta.porcentaje_ventas.toFixed(2)}%
            </Badge>
          </td>
        )}
        {mostrarVariaciones && (
          <>
            <td className="px-4 py-2 text-right font-mono text-sm text-gray-600">
              ${Math.abs(cuenta.valor_anterior).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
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

  const renderTotal = (concepto: string, valor: number, esNegativo = false, nivel: number = 0) => {
    return (
      <tr className={cn('font-semibold', nivel === 0 ? 'bg-gray-100' : 'bg-gray-50')}>
        <td className={cn('px-4 py-3', `pl-${4 + nivel * 4}`)}>
          {concepto}
        </td>
        <td className="px-4 py-3 text-right font-mono">
          <span className={cn(esNegativo && 'text-red-600', 'font-bold')}>
            ${Math.abs(valor).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </span>
        </td>
        {mostrarPorcentajes && data.ventas_netas > 0 && (
          <td className="px-4 py-3 text-right font-mono text-sm">
            <Badge variant={esNegativo ? 'destructive' : 'secondary'} className="text-xs">
              {Math.abs((valor / data.ventas_netas) * 100).toFixed(2)}%
            </Badge>
          </td>
        )}
        {mostrarVariaciones && (
          <>
            <td className="px-4 py-3"></td>
            <td className="px-4 py-3"></td>
            <td className="px-4 py-3"></td>
          </>
        )}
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
                <FileText className="h-6 w-6" />
                <span>Estado de Resultados</span>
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
              
              <div className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  id="porcentajes"
                  checked={mostrarPorcentajes}
                  onChange={(e) => setMostrarPorcentajes(e.target.checked)}
                  className="rounded"
                  aria-label="Mostrar porcentaje de ventas"
                />
                <Label htmlFor="porcentajes">% Ventas</Label>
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
            <CardTitle className="text-base flex items-center space-x-2">
              <Target className="h-4 w-4" />
              <span>Margen Bruto</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              {analisis.margen_bruto >= 0 ? (
                <ArrowUpRight className="h-5 w-5 text-green-600" />
              ) : (
                <ArrowDownRight className="h-5 w-5 text-red-600" />
              )}
              <span className={cn(
                'text-xl font-bold',
                analisis.margen_bruto >= 0 ? 'text-green-600' : 'text-red-600'
              )}>
                {analisis.margen_bruto.toFixed(2)}%
              </span>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center space-x-2">
              <Target className="h-4 w-4" />
              <span>Margen Operacional</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              {analisis.margen_operacional >= 0 ? (
                <ArrowUpRight className="h-5 w-5 text-green-600" />
              ) : (
                <ArrowDownRight className="h-5 w-5 text-red-600" />
              )}
              <span className={cn(
                'text-xl font-bold',
                analisis.margen_operacional >= 0 ? 'text-green-600' : 'text-red-600'
              )}>
                {analisis.margen_operacional.toFixed(2)}%
              </span>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center space-x-2">
              <Target className="h-4 w-4" />
              <span>Margen Neto</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              {analisis.margen_neto >= 0 ? (
                <ArrowUpRight className="h-5 w-5 text-green-600" />
              ) : (
                <ArrowDownRight className="h-5 w-5 text-red-600" />
              )}
              <span className={cn(
                'text-xl font-bold',
                analisis.margen_neto >= 0 ? 'text-green-600' : 'text-red-600'
              )}>
                {analisis.margen_neto.toFixed(2)}%
              </span>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Utilidad Neta</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              <DollarSign className="h-5 w-5 text-blue-600" />
              <span className={cn(
                'text-xl font-bold',
                data.utilidad_neta >= 0 ? 'text-blue-600' : 'text-red-600'
              )}>
                ${Math.abs(data.utilidad_neta).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Estado de Resultados Detallado */}
      <Card>
        <CardContent className="p-0">
          <div className="border rounded-lg overflow-hidden">
            <table className="w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-sm font-medium">Concepto</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">Valor Actual</th>
                  {mostrarPorcentajes && (
                    <th className="px-4 py-3 text-right text-sm font-medium">% Ventas</th>
                  )}
                  {mostrarVariaciones && (
                    <>
                      <th className="px-4 py-3 text-right text-sm font-medium">Valor Anterior</th>
                      <th className="px-4 py-3 text-right text-sm font-medium">Variación</th>
                      <th className="px-4 py-3 text-right text-sm font-medium">% Variación</th>
                    </>
                  )}
                </tr>
              </thead>
              <tbody>
                {/* INGRESOS OPERACIONALES */}
                <tr className="bg-green-50">
                  <td colSpan={mostrarPorcentajes ? (mostrarVariaciones ? 6 : 3) : (mostrarVariaciones ? 5 : 2)} className="px-4 py-3 font-semibold text-green-900">
                    INGRESOS OPERACIONALES
                  </td>
                </tr>
                {vistaDetallada 
                  ? data.ingresos_operacionales.map(cuenta => renderCuenta(cuenta))
                  : data.ingresos_operacionales.filter(c => c.nivel <= 2).map(cuenta => renderCuenta(cuenta))
                }
                {renderTotal('TOTAL INGRESOS OPERACIONALES', data.total_ingresos_operacionales)}
                
                {/* COSTOS DE VENTAS */}
                <tr className="bg-red-50">
                  <td colSpan={mostrarPorcentajes ? (mostrarVariaciones ? 6 : 3) : (mostrarVariaciones ? 5 : 2)} className="px-4 py-3 font-semibold text-red-900">
                    COSTOS DE VENTAS
                  </td>
                </tr>
                {vistaDetallada 
                  ? data.costos_ventas.map(cuenta => renderCuenta(cuenta, 0, true))
                  : data.costos_ventas.filter(c => c.nivel <= 2).map(cuenta => renderCuenta(cuenta, 0, true))
                }
                {renderTotal('TOTAL COSTOS DE VENTAS', data.total_costos_ventas, true)}
                {renderTotal('UTILIDAD BRUTA', data.utilidad_bruta, false, 1)}
                
                {/* GASTOS OPERACIONALES */}
                <tr className="bg-orange-50">
                  <td colSpan={mostrarPorcentajes ? (mostrarVariaciones ? 6 : 3) : (mostrarVariaciones ? 5 : 2)} className="px-4 py-3 font-semibold text-orange-900">
                    GASTOS OPERACIONALES
                  </td>
                </tr>
                {vistaDetallada 
                  ? data.gastos_operacionales.map(cuenta => renderCuenta(cuenta, 0, true))
                  : data.gastos_operacionales.filter(c => c.nivel <= 2).map(cuenta => renderCuenta(cuenta, 0, true))
                }
                {renderTotal('TOTAL GASTOS OPERACIONALES', data.total_gastos_operacionales, true)}
                {renderTotal('UTILIDAD OPERACIONAL', data.utilidad_operacional, false, 1)}
                
                {/* OTROS INGRESOS Y GASTOS */}
                <tr className="bg-purple-50">
                  <td colSpan={mostrarPorcentajes ? (mostrarVariaciones ? 6 : 3) : (mostrarVariaciones ? 5 : 2)} className="px-4 py-3 font-semibold text-purple-900">
                    OTROS INGRESOS Y GASTOS
                  </td>
                </tr>
                {vistaDetallada && data.otros_ingresos.map(cuenta => renderCuenta(cuenta))}
                {vistaDetallada && data.otros_gastos.map(cuenta => renderCuenta(cuenta, 0, true))}
                {renderTotal('TOTAL OTRAS RENTAS', data.total_otras_rentas)}
                {renderTotal('TOTAL GASTOS NO OPERACIONALES', data.total_gastos_no_operacionales, true)}
                {renderTotal('UTILIDAD ANTES DE IMPUESTOS', data.utilidad_antes_impuestos, false, 1)}
                
                {/* IMPUESTOS */}
                {renderTotal('IMPUESTOS', data.impuestos, true)}
                
                {/* UTILIDAD NETA */}
                <tr className="bg-blue-100 font-bold text-lg">
                  <td className="px-4 py-4 pl-8">UTILIDAD NETA</td>
                  <td className="px-4 py-4 text-right font-mono">
                    <span className={cn(
                      data.utilidad_neta >= 0 ? 'text-green-700' : 'text-red-700'
                    )}>
                      ${Math.abs(data.utilidad_neta).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                    </span>
                  </td>
                  {mostrarPorcentajes && data.ventas_netas > 0 && (
                    <td className="px-4 py-4 text-right font-mono">
                      <Badge variant={data.utilidad_neta >= 0 ? 'default' : 'destructive'} className="text-sm">
                        {Math.abs((data.utilidad_neta / data.ventas_netas) * 100).toFixed(2)}%
                      </Badge>
                    </td>
                  )}
                  {mostrarVariaciones && (
                    <>
                      <td className="px-4 py-4"></td>
                      <td className="px-4 py-4"></td>
                      <td className="px-4 py-4"></td>
                    </>
                  )}
                </tr>
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

export default EstadoResultados