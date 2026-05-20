/**
 * Componente para el Estado de Flujos de Efectivo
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
  DollarSign,
  Filter,
  ArrowUpRight,
  ArrowDownRight,
  Activity,
  Zap,
  Building,
  PiggyBank
} from 'lucide-react'
import { cn } from '@/lib/utils'

// Definición temporal del tipo hasta crear los archivos de tipos
interface FlujoEfectivo extends Record<string, unknown> {
  concepto: string
  valor: number
  tipo: 'ENTRADA' | 'SALIDA'
  categoria: 'OPERACION' | 'INVERSION' | 'FINANCIACION'
  descripcion?: string
}

interface EstadoFlujosEfectivoData {
  periodo_actual: string
  periodo_anterior: string
  fecha_corte: string
  metodo: 'DIRECTO' | 'INDIRECTO'
  flujos_operacion: FlujoEfectivo[]
  flujos_inversion: FlujoEfectivo[]
  flujos_financiacion: FlujoEfectivo[]
  utilidad_neta: number
  depreciacion_amortizacion: number
  cambios_cuentas_operativas: number
  efectivo_generado_operacion: number
  efectivo_generado_inversion: number
  efectivo_generado_financiacion: number
  efectivo_inicial_periodo: number
  efectivo_final_periodo: number
  variacion_efectivo: number
  variacion_efectivo_porcentaje: number
}

interface EstadoFlujosEfectivoProps {
  data: EstadoFlujosEfectivoData
  loading?: boolean
  onExport?: () => void
  onPrint?: () => void
  onFilter?: () => void
  className?: string
}

const EstadoFlujosEfectivo: React.FC<EstadoFlujosEfectivoProps> = ({
  data,
  onExport,
  onPrint,
  onFilter,
  className
}) => {
  const [vistaDetallada, setVistaDetallada] = useState(false)
  const [mostrarVariaciones, setMostrarVariaciones] = useState(true)

  // Análisis de flujos de efectivo
  const analisis = useMemo(() => {
    const totalEntradas = data.flujos_operacion
      .concat(data.flujos_inversion)
      .concat(data.flujos_financiacion)
      .filter(f => f.tipo === 'ENTRADA')
      .reduce((sum, f) => sum + (f.valor as number), 0)

    const totalSalidas = data.flujos_operacion
      .concat(data.flujos_inversion)
      .concat(data.flujos_financiacion)
      .filter(f => f.tipo === 'SALIDA')
      .reduce((sum, f) => sum + (f.valor as number), 0)

    return {
      total_entradas: totalEntradas,
      total_salidas: totalSalidas,
      flujo_efectivo_liquido: totalEntradas - totalSalidas,
      proporcion_operacion: totalEntradas > 0 ? (data.efectivo_generado_operacion / totalEntradas) * 100 : 0,
      proporcion_inversion: totalEntradas > 0 ? (Math.abs(data.efectivo_generado_inversion) / totalEntradas) * 100 : 0,
      proporcion_financiacion: totalEntradas > 0 ? (data.efectivo_generado_financiacion / totalEntradas) * 100 : 0
    }
  }, [data])

  const renderFlujo = (flujo: FlujoEfectivo, nivel: number = 0) => {
    const esEntrada = flujo.tipo === 'ENTRADA'
    const getCategoriaIcon = (categoria: string) => {
      switch (categoria) {
        case 'OPERACION':
          return <Activity className="h-4 w-4 text-blue-600" />
        case 'INVERSION':
          return <Building className="h-4 w-4 text-purple-600" />
        case 'FINANCIACION':
          return <PiggyBank className="h-4 w-4 text-green-600" />
        default:
          return <DollarSign className="h-4 w-4 text-gray-600" />
      }
    }

    return (
      <tr key={flujo.concepto} className="border-t hover:bg-gray-50">
        <td className={cn('px-4 py-2', `pl-${4 + nivel * 4}`)}>
          <div className="flex items-center space-x-2">
            {getCategoriaIcon(flujo.categoria)}
            <span className="text-sm">{flujo.concepto}</span>
          </div>
          {flujo.descripcion && vistaDetallada && (
            <p className="text-xs text-gray-600 mt-1">{flujo.descripcion}</p>
          )}
        </td>
        <td className="px-4 py-2 text-right font-mono text-sm">
          <span className={cn(
            esEntrada ? 'text-green-600' : 'text-red-600'
          )}>
            {esEntrada ? '+' : '-'}${Math.abs(flujo.valor as number).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </span>
        </td>
        {mostrarVariaciones && (
          <td className="px-4 py-2 text-center">
            <Badge variant={esEntrada ? 'default' : 'destructive'} className="text-xs">
              {flujo.categoria}
            </Badge>
          </td>
        )}
      </tr>
    )
  }

  const renderTotal = (concepto: string, valor: number, esPositivo = true, nivel: number = 0) => {
    return (
      <tr className={cn('font-semibold', nivel === 0 ? 'bg-gray-100' : 'bg-gray-50')}>
        <td className={cn('px-4 py-3', `pl-${4 + nivel * 4}`)}>
          {concepto}
        </td>
        <td className="px-4 py-3 text-right font-mono">
          <span className={cn(
            esPositivo ? 'text-green-600' : 'text-red-600',
            'font-bold'
          )}>
            {esPositivo ? '+' : '-'}${Math.abs(valor).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
          </span>
        </td>
        {mostrarVariaciones && (
          <td className="px-4 py-3"></td>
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
                <Zap className="h-6 w-6" />
                <span>Estado de Flujos de Efectivo</span>
                <Badge variant="outline" className="text-xs">
                  Método {data.metodo}
                </Badge>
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
                  aria-label="Mostrar categorías"
                />
                <Label htmlFor="variaciones">Categorías</Label>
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
              <Activity className="h-4 w-4" />
              <span>Flujo Operación</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              {data.efectivo_generado_operacion >= 0 ? (
                <ArrowUpRight className="h-5 w-5 text-green-600" />
              ) : (
                <ArrowDownRight className="h-5 w-5 text-red-600" />
              )}
              <span className={cn(
                'text-xl font-bold',
                data.efectivo_generado_operacion >= 0 ? 'text-green-600' : 'text-red-600'
              )}>
                ${Math.abs(data.efectivo_generado_operacion).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center space-x-2">
              <Building className="h-4 w-4" />
              <span>Flujo Inversión</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              {data.efectivo_generado_inversion >= 0 ? (
                <ArrowUpRight className="h-5 w-5 text-green-600" />
              ) : (
                <ArrowDownRight className="h-5 w-5 text-red-600" />
              )}
              <span className={cn(
                'text-xl font-bold',
                data.efectivo_generado_inversion >= 0 ? 'text-green-600' : 'text-red-600'
              )}>
                ${Math.abs(data.efectivo_generado_inversion).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center space-x-2">
              <PiggyBank className="h-4 w-4" />
              <span>Flujo Financiación</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              {data.efectivo_generado_financiacion >= 0 ? (
                <ArrowUpRight className="h-5 w-5 text-green-600" />
              ) : (
                <ArrowDownRight className="h-5 w-5 text-red-600" />
              )}
              <span className={cn(
                'text-xl font-bold',
                data.efectivo_generado_financiacion >= 0 ? 'text-green-600' : 'text-red-600'
              )}>
                ${Math.abs(data.efectivo_generado_financiacion).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Variación Neta</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-2">
              <DollarSign className="h-5 w-5 text-blue-600" />
              <span className={cn(
                'text-xl font-bold',
                data.variacion_efectivo >= 0 ? 'text-blue-600' : 'text-red-600'
              )}>
                ${Math.abs(data.variacion_efectivo).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Estado de Flujos de Efectivo Detallado */}
      <Card>
        <CardContent className="p-0">
          <div className="border rounded-lg overflow-hidden">
            <table className="w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-sm font-medium">Concepto</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">Valor</th>
                  {mostrarVariaciones && (
                    <th className="px-4 py-3 text-center text-sm font-medium">Categoría</th>
                  )}
                </tr>
              </thead>
              <tbody>
                {/* FLUJOS DE EFECTIVO DE ACTIVIDADES DE OPERACIÓN */}
                <tr className="bg-blue-50">
                  <td colSpan={mostrarVariaciones ? 3 : 2} className="px-4 py-3 font-semibold text-blue-900">
                    FLUJOS DE EFECTIVO DE ACTIVIDADES DE OPERACIÓN
                  </td>
                </tr>
                
                {data.metodo === 'INDIRECTO' && (
                  <>
                    {renderTotal('Utilidad Neta', data.utilidad_neta, true)}
                    {renderTotal('Depreciación y Amortización', data.depreciacion_amortizacion, true)}
                    {renderTotal('Cambios en Cuentas Operativas', data.cambios_cuentas_operativas)}
                  </>
                )}
                
                {vistaDetallada 
                  ? data.flujos_operacion.map(flujo => renderFlujo(flujo))
                  : data.flujos_operacion.filter((_, index) => index < 5).map(flujo => renderFlujo(flujo))
                }
                {renderTotal('EFECTIVO GENERADO POR OPERACIÓN', data.efectivo_generado_operacion, true, 1)}
                
                {/* FLUJOS DE EFECTIVO DE ACTIVIDADES DE INVERSIÓN */}
                <tr className="bg-purple-50">
                  <td colSpan={mostrarVariaciones ? 3 : 2} className="px-4 py-3 font-semibold text-purple-900">
                    FLUJOS DE EFECTIVO DE ACTIVIDADES DE INVERSIÓN
                  </td>
                </tr>
                {vistaDetallada 
                  ? data.flujos_inversion.map(flujo => renderFlujo(flujo))
                  : data.flujos_inversion.filter((_, index) => index < 5).map(flujo => renderFlujo(flujo))
                }
                {renderTotal('EFECTIVO GENERADO POR INVERSIÓN', data.efectivo_generado_inversion, data.efectivo_generado_inversion >= 0, 1)}
                
                {/* FLUJOS DE EFECTIVO DE ACTIVIDADES DE FINANCIACIÓN */}
                <tr className="bg-green-50">
                  <td colSpan={mostrarVariaciones ? 3 : 2} className="px-4 py-3 font-semibold text-green-900">
                    FLUJOS DE EFECTIVO DE ACTIVIDADES DE FINANCIACIÓN
                  </td>
                </tr>
                {vistaDetallada 
                  ? data.flujos_financiacion.map(flujo => renderFlujo(flujo))
                  : data.flujos_financiacion.filter((_, index) => index < 5).map(flujo => renderFlujo(flujo))
                }
                {renderTotal('EFECTIVO GENERADO POR FINANCIACIÓN', data.efectivo_generado_financiacion, true, 1)}
                
                {/* RESUMEN FINAL */}
                <tr className="bg-gray-200 font-bold">
                  <td className="px-4 py-4 pl-8">AUMENTO/DISMINUCIÓN NETA DE EFECTIVO</td>
                  <td className="px-4 py-4 text-right font-mono">
                    <span className={cn(
                      data.variacion_efectivo >= 0 ? 'text-green-700' : 'text-red-700'
                    )}>
                      {data.variacion_efectivo >= 0 ? '+' : '-'}${Math.abs(data.variacion_efectivo).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                    </span>
                  </td>
                  {mostrarVariaciones && (
                    <td className="px-4 py-4"></td>
                  )}
                </tr>
                
                <tr className="bg-gray-100">
                  <td className="px-4 py-3 pl-8">Efectivo al Inicio del Período</td>
                  <td className="px-4 py-3 text-right font-mono">
                    ${data.efectivo_inicial_periodo.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                  </td>
                  {mostrarVariaciones && (
                    <td className="px-4 py-3"></td>
                  )}
                </tr>
                
                <tr className="bg-blue-100 font-bold text-lg">
                  <td className="px-4 py-4 pl-8">EFECTIVO AL FINAL DEL PERÍODO</td>
                  <td className="px-4 py-4 text-right font-mono">
                    <span className="text-blue-700">
                      ${data.efectivo_final_periodo.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                    </span>
                  </td>
                  {mostrarVariaciones && (
                    <td className="px-4 py-4"></td>
                  )}
                </tr>
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Análisis Adicional */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Distribución de Entradas</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium">Operación ({analisis.proporcion_operacion.toFixed(1)}%)</span>
                <div className="flex-1 mx-4 bg-gray-200 rounded-full h-2">
                  <div 
                    className="bg-blue-600 h-2 rounded-full" 
                    style={{ width: `${analisis.proporcion_operacion}%` }}
                  ></div>
                </div>
                <span className="text-sm font-bold text-blue-600">
                  ${data.efectivo_generado_operacion.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
              
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium">Inversión ({analisis.proporcion_inversion.toFixed(1)}%)</span>
                <div className="flex-1 mx-4 bg-gray-200 rounded-full h-2">
                  <div 
                    className="bg-purple-600 h-2 rounded-full" 
                    style={{ width: `${analisis.proporcion_inversion}%` }}
                  ></div>
                </div>
                <span className="text-sm font-bold text-purple-600">
                  ${Math.abs(data.efectivo_generado_inversion).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
              
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium">Financiación ({analisis.proporcion_financiacion.toFixed(1)}%)</span>
                <div className="flex-1 mx-4 bg-gray-200 rounded-full h-2">
                  <div 
                    className="bg-green-600 h-2 rounded-full" 
                    style={{ width: `${analisis.proporcion_financiacion}%` }}
                  ></div>
                </div>
                <span className="text-sm font-bold text-green-600">
                  ${data.efectivo_generado_financiacion.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Resumen de Flujo</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex justify-between items-center p-3 bg-green-50 rounded-lg">
                <span className="text-sm font-medium">Total Entradas</span>
                <span className="text-sm font-bold text-green-700">
                  ${analisis.total_entradas.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
              
              <div className="flex justify-between items-center p-3 bg-red-50 rounded-lg">
                <span className="text-sm font-medium">Total Salidas</span>
                <span className="text-sm font-bold text-red-700">
                  ${analisis.total_salidas.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
              
              <div className="flex justify-between items-center p-3 bg-blue-50 rounded-lg">
                <span className="text-sm font-medium">Flujo Efectivo Líquido</span>
                <span className="text-sm font-bold text-blue-700">
                  ${analisis.flujo_efectivo_liquido.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

export default EstadoFlujosEfectivo