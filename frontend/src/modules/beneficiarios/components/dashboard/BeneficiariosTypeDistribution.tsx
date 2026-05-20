/**
 * BeneficiariosTypeDistribution
 * Gráfico de distribución por tipo de beneficiario
 */

import { memo } from 'react'
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'

export interface TipoDistribucion {
  [key: string]: string | number
  nombre: string
  valor: number
  porcentaje: number
  color: string
}

export interface BeneficiariosTypeDistributionProps {
  datos?: TipoDistribucion[]
  title?: string
  height?: number
  showLegend?: boolean
  showPercentage?: boolean
}

/**
 * Componente de gráfico de distribución por tipo
 */
export const BeneficiariosTypeDistribution = memo(function BeneficiariosTypeDistribution({
  datos = [],
  title = 'Distribución por Tipo',
  height = 300,
  showLegend = true,
  showPercentage = false,
}: BeneficiariosTypeDistributionProps) {
  const total = datos.reduce((sum, d) => sum + d.valor, 0)

  return (
    <Card className="benef-card">
      <CardHeader>
        <CardTitle className="text-xl font-bold tracking-tight text-benef-text">{title}</CardTitle>
        {total > 0 && (
          <Badge variant="secondary" className="text-xs">
            {total} total
          </Badge>
        )}
      </CardHeader>
      <CardContent className="p-6">
        {datos.length === 0 ? (
          <div className="flex items-center justify-center text-benef-text-muted" style={{ height: `${height}px` }}>
            <p className="text-sm">No hay datos para mostrar</p>
          </div>
        ) : (
          <div className="flex items-center gap-6">
            {/* Gráfico */}
            <div className="flex-1">
              <ResponsiveContainer width="100%" height={height} minWidth={0} minHeight={0}>
                <PieChart>
                  <Pie
                    data={datos}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="valor"
                    nameKey="nombre"
                    label={(entry: { porcentaje: number; valor: number }) => showPercentage ? `${entry.porcentaje}%` : `${entry.valor}`}
                  >
                    {datos.map((entry, index) => (
                      <Cell
                        key={`cell-${index}`}
                        fill={entry.color}
                        className="transition-opacity hover:opacity-80"
                      />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgba(255, 255, 255, 0.95)',
                      border: '1px solid #e5e7eb',
                      borderRadius: '8px',
                      fontSize: '12px',
                    }}
                    formatter={(value: number, name: string, props: { payload: { porcentaje: number } }) => [
                      `${value} (${props.payload.porcentaje}%)`,
                      name
                    ]}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>

            {/* Leyenda */}
            {showLegend && (
              <div className="space-y-3">
                {datos.map((d) => {
                  return (
                    <div
                      key={d.nombre}
                      className="flex items-center gap-2 cursor-pointer group hover:opacity-80"
                    >
                      {/* Punto de color */}
                      <div
                        className="w-3 h-3 rounded-full"
                        style={{ backgroundColor: d.color }}
                      />
                      <span className="pres-subtitle text-benef-text text-sm group-hover:text-benef-text">
                        {d.nombre}
                      </span>
                      <Badge variant="outline" className="text-xs">
                        {d.porcentaje}%
                      </Badge>
                    </div>
                  )
                })}
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
})

BeneficiariosTypeDistribution.displayName = 'BeneficiariosTypeDistribution'
