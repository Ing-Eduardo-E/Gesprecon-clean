/**
 * Gráfico de Aging de Cartera
 * Visualiza la distribución de cartera por buckets de días vencidos
 */
import React, { memo } from 'react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
  Legend,
} from 'recharts'
import type { CarteraAging } from '../../types/ingreso-reconocido.types'
import type { ChartTooltipProps, AgingTooltipData } from '@/types/charts.types'

interface GraficoAgingProps {
  aging: CarteraAging
  loading?: boolean
}

export const GraficoAging: React.FC<GraficoAgingProps> = memo(({ aging, loading = false }) => {
  // Preparar datos para el gráfico
  const chartData = React.useMemo(() => {
    if (!aging) return []

    return [
      {
        name: '0-30 días',
        valor: parseFloat(aging.menor_30_dias || '0'),
        bucket: '0-30',
      },
      {
        name: '31-60 días',
        valor: parseFloat(aging.entre_30_60_dias || '0'),
        bucket: '31-60',
      },
      {
        name: '61-90 días',
        valor: parseFloat(aging.entre_60_90_dias || '0'),
        bucket: '61-90',
      },
      {
        name: '+90 días',
        valor: parseFloat(aging.mayor_90_dias || '0'),
        bucket: '>90',
      },
    ]
  }, [aging])

  // Colores por criticidad
  const getBarColor = (bucket: string) => {
    switch (bucket) {
      case '0-30':
        return '#fbbf24' // yellow-400
      case '31-60':
        return '#fb923c' // orange-400
      case '61-90':
        return '#f87171' // red-400
      case '>90':
        return '#dc2626' // red-600
      default:
        return '#9ca3af' // gray-400
    }
  }

  // Formatear moneda
  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(value)
  }

  // Tooltip personalizado
  const CustomTooltip = ({ active, payload }: ChartTooltipProps) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload as AgingTooltipData
      const totalCartera = parseFloat(aging.total_cartera || '0')
      const porcentaje = totalCartera > 0 ? (data.valor / totalCartera) * 100 : 0

      return (
        <div className="bg-pres-bg-card p-3 border border-pres-border rounded-lg shadow-lg">
          <p className="font-semibold text-sm text-pres-text">{data.name}</p>
          <p className="text-sm text-pres-text-secondary mt-1">
            Valor: <span className="font-semibold">{formatCurrency(data.valor)}</span>
          </p>
          <p className="text-sm text-pres-text-secondary">
            Porcentaje: <span className="font-semibold">{porcentaje.toFixed(1)}%</span>
          </p>
        </div>
      )
    }
    return null
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[300px]">
        <div className="text-muted-foreground">Cargando gráfico...</div>
      </div>
    )
  }

  if (!aging || chartData.every((item) => item.valor === 0)) {
    return (
      <div className="flex flex-col items-center justify-center h-[300px] text-center">
        <p className="text-muted-foreground mb-2">No hay cartera vencida</p>
        <p className="text-xs text-muted-foreground">
          Todos los reconocimientos están al día o han sido recaudados
        </p>
      </div>
    )
  }

  return (
    <div className="w-full">
      <div className="mb-4">
        <h3 className="text-lg font-semibold text-pres-text">Distribución de Cartera Vencida</h3>
        <p className="text-sm text-pres-text-secondary">
          Total vencido: <span className="font-semibold">{formatCurrency(parseFloat(aging.total_vencido || '0'))}</span>
          {' '}- Documentos vencidos: <span className="font-semibold">{aging.cantidad_vencidos}</span>
        </p>
      </div>

      <ResponsiveContainer width="100%" height={300} minWidth={0} minHeight={0}>
        <BarChart
          data={chartData}
          layout="vertical"
          margin={{ top: 5, right: 30, left: 100, bottom: 5 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
          <XAxis
            type="number"
            tickFormatter={(value) => formatCurrency(value)}
            stroke="#6b7280"
          />
          <YAxis
            dataKey="name"
            type="category"
            stroke="#6b7280"
            width={90}
          />
          <Tooltip content={<CustomTooltip />} />
          <Bar dataKey="valor" radius={[0, 8, 8, 0]}>
            {chartData.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={getBarColor(entry.bucket)} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>

      {/* Leyenda personalizada */}
      <div className="mt-4 flex items-center justify-center gap-6">
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded bg-[#fbbf24]"></div>
          <span className="text-xs text-pres-text-secondary">Bajo riesgo</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded bg-[#fb923c]"></div>
          <span className="text-xs text-pres-text-secondary">Riesgo medio</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded bg-[#f87171]"></div>
          <span className="text-xs text-pres-text-secondary">Riesgo alto</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded bg-[#dc2626]"></div>
          <span className="text-xs text-pres-text-secondary">Riesgo crítico</span>
        </div>
      </div>
    </div>
  )
})

GraficoAging.displayName = 'GraficoAging'

export default GraficoAging
