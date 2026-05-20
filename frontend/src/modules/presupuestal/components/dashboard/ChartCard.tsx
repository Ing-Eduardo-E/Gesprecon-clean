import React, { memo } from 'react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'

interface ChartDataPoint {
  month: string
  cdp: number
  rp: number
  op: number
}

interface ExecutionChartProps {
  data?: ChartDataPoint[]
}

const FALLBACK_DATA: ChartDataPoint[] = [
  { month: 'ENE', cdp: 0, rp: 0, op: 0 },
  { month: 'FEB', cdp: 0, rp: 0, op: 0 },
  { month: 'MAR', cdp: 0, rp: 0, op: 0 },
  { month: 'ABR', cdp: 0, rp: 0, op: 0 },
  { month: 'MAY', cdp: 0, rp: 0, op: 0 },
  { month: 'JUN', cdp: 0, rp: 0, op: 0 },
]

const LEGEND = [
  { label: 'CDP', bgClass: 'bg-[#FFD600]' },
  { label: 'RP', bgClass: 'bg-[#FF6B35]' },
  { label: 'OP', bgClass: 'bg-[#4ADE80]' },
]

export const ExecutionChart = memo(function ExecutionChart({ data }: ExecutionChartProps) {
  const chartData = data && data.length > 0 ? data : FALLBACK_DATA

  return (
    <div className="pres-panel">
      {/* Header */}
      <div className="pres-panel-header justify-between">
        <div className="flex items-center gap-4">
          <span className="pres-code">[CHART:001]</span>
          <span className="pres-title">EJECUCIÓN MENSUAL</span>
        </div>
        <div className="flex items-center gap-4">
          {LEGEND.map((l) => (
            <div key={l.label} className="flex items-center gap-1.5">
              <span className={`inline-block h-2 w-2 ${l.bgClass}`} />
              <span className="pres-code">{l.label}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Chart */}
      <div className="flex-1 p-6">
        <ResponsiveContainer width="100%" height={250} minWidth={0} minHeight={0}>
          <BarChart data={chartData} barGap={4}>
            <XAxis
              dataKey="month"
              tick={{ fill: 'var(--pres-text-secondary)', fontSize: 10, fontWeight: 700 }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis hide />
            <Tooltip
              contentStyle={{
                backgroundColor: 'var(--pres-bg-inset)',
                border: '1px solid var(--pres-border)',
                borderRadius: 4,
                fontSize: 11,
                color: 'var(--pres-text)',
              }}
              labelStyle={{ color: 'var(--pres-text)' }}
              formatter={(value: number) => {
                if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(1)}M`
                if (value >= 1_000) return `$${(value / 1_000).toFixed(0)}K`
                return `$${value}`
              }}
            />
            <Bar dataKey="cdp" fill="#FFD600" radius={[2, 2, 0, 0]} />
            <Bar dataKey="rp" fill="#FF6B35" radius={[2, 2, 0, 0]} />
            <Bar dataKey="op" fill="#4ADE80" radius={[2, 2, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
})
