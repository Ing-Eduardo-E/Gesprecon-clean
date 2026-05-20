/**
 * BeneficiariosTrendChart
 * Gráfico de tendencia mensual de registros de beneficiarios
 */

import { memo } from 'react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  Tooltip,
  XAxis,
  YAxis,
  ResponsiveContainer,
} from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { getModuleColors } from '@/lib/module-colors'
import { getBeneficiariosChartColor } from '../../styles/beneficiarios-classes'

export interface DatosTendencia {
  mes: string
  value: number
}

// Tipo compatible con la estructura del hook useBeneficiariosCharts
export interface TendenciaPorTipo {
  mes: string
  year?: string
  fecha?: Date
  total?: number
  empleados: number
  contratistas: number
  proveedores: number
  entidades: number
  pensionados: number
  otros: number
}

export interface BeneficiariosTrendChartProps {
  datos?: TendenciaPorTipo[]
  title?: string
  showTotal?: boolean
  height?: number
}

/**
 * Tooltip personalizado para el gráfico
 */
const CustomTooltip = memo(({ active, payload }: { active?: boolean; payload?: Array<Record<string, unknown>> }) => {
  if (active && payload && payload.length) {
    const data = payload[0]
    return (
      <div className="bg-popover text-popover-foreground border rounded-lg shadow-lg p-3">
        <p className="text-sm font-medium mb-1">{data.mes}</p>
        {Object.entries(data).map(([key, value]) => (
          key !== 'mes' && (
            <p key={key} className="text-xs text-muted-foreground">
              {key}: {String(value)}
            </p>
          )
        ))}
      </div>
    )
  }
  return null
})

CustomTooltip.displayName = 'CustomTooltip'

/**
 * Componente de gráfico de tendencia
 */
export const BeneficiariosTrendChart = memo(function BeneficiariosTrendChart({
  datos = [],
  title = 'Tendencia de Registros',
  showTotal = true,
  height = 300,
}: BeneficiariosTrendChartProps) {
  const isDark = document.documentElement.classList.contains('dark')
  const moduleColors = getModuleColors('beneficiarios')

  // Preparar datos para el gráfico
  const datosGrafico = datos.map((d) => ({
    name: d.mes,
    total: d.empleados + d.contratistas + d.proveedores + d.entidades + d.pensionados + d.otros,
    empleados: d.empleados,
    contratistas: d.contratistas,
    proveedores: d.proveedores,
    entidades: d.entidades,
    pensionados: d.pensionados,
    otros: d.otros,
  }))

  const coloresPorTipo = {
    empleados: getBeneficiariosChartColor('empleados', isDark),
    contratistas: getBeneficiariosChartColor('contratistas', isDark),
    proveedores: getBeneficiariosChartColor('proveedores', isDark),
    entidades: getBeneficiariosChartColor('entidades', isDark),
    pensionados: getBeneficiariosChartColor('pensionados', isDark),
    otros: getBeneficiariosChartColor('otros', isDark),
  }

  return (
    <Card className="benef-card">
      <CardHeader className="flex flex-row items-center justify-between pb-4">
        <CardTitle className="text-xl font-bold tracking-tight text-benef-text">{title}</CardTitle>
        {showTotal && datos.length > 0 && (
          <div className="text-right">
            <p className="text-xs text-benef-text-muted">Total último mes</p>
            <p className="pres-value-lg text-benef-text">
              {datosGrafico[datosGrafico.length - 1]?.total || 0}
            </p>
          </div>
        )}
      </CardHeader>
      <CardContent className="p-4">
        {datos.length === 0 ? (
          <div className="h-[300px] flex items-center justify-center text-benef-text-muted">
            <p>No hay datos para mostrar</p>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={height} minWidth={0} minHeight={0}>
            <AreaChart data={datosGrafico}>
              <defs>
                <linearGradient id="colorGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={moduleColors.icon} stopOpacity={0.1} />
                  <stop offset="95%" stopColor={moduleColors.icon} stopOpacity={0.6} />
                </linearGradient>
                {showTotal && (
                  <linearGradient id="gradientTotal" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={coloresPorTipo.empleados} stopOpacity={0.1} />
                    <stop offset="95%" stopColor={coloresPorTipo.empleados} stopOpacity={0.9} />
                  </linearGradient>
                )}
              </defs>
              <XAxis
                dataKey="mes"
                tick={{ fontSize: 11 }}
                stroke="currentColor"
                strokeOpacity={0.1}
                className="text-xs"
              />
              <YAxis
                tick={{ fontSize: 11 }}
                stroke="currentColor"
                strokeOpacity={0.1}
                className="text-xs"
              />
              <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.1} />
              <Tooltip content={<CustomTooltip />} />

              {/* Área total */}
              <Area
                type="monotone"
                dataKey="total"
                stroke={moduleColors.icon}
                strokeWidth={2}
                fill="url(#colorGradient)"
              />

              {/* Áreas por tipo */}
              {!showTotal && (
                <>
                  <Area
                    type="monotone"
                    dataKey="empleados"
                    stroke={coloresPorTipo.empleados}
                    strokeWidth={2}
                    fill="none"
                    strokeDasharray="4 4"
                    strokeOpacity={0.8}
                  />
                  <Area
                    type="monotone"
                    dataKey="contratistas"
                    stroke={coloresPorTipo.contratistas}
                    strokeWidth={2}
                    fill="none"
                    strokeDasharray="6 2"
                    strokeOpacity={0.8}
                  />
                  <Area
                    type="monotone"
                    dataKey="proveedores"
                    stroke={coloresPorTipo.proveedores}
                    strokeWidth={2}
                    fill="none"
                    strokeDasharray="2 4"
                    strokeOpacity={0.8}
                  />
                  <Area
                    type="monotone"
                    dataKey="entidades"
                    stroke={coloresPorTipo.entidades}
                    strokeWidth={2}
                    fill="none"
                    strokeDasharray="8 2"
                    strokeOpacity={0.8}
                  />
                  <Area
                    type="monotone"
                    dataKey="pensionados"
                    stroke={coloresPorTipo.pensionados}
                    strokeWidth={2}
                    fill="none"
                    strokeDasharray="3 3"
                    strokeOpacity={0.8}
                  />
                </>
              )}
            </AreaChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  )
})

BeneficiariosTrendChart.displayName = 'BeneficiariosTrendChart'
