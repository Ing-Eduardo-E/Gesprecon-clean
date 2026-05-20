import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend, Cell,
} from 'recharts'
import type { TipoGastoData } from '../../services/dashboard.service'

const COP = new Intl.NumberFormat('es-CO', {
  style: 'currency', currency: 'COP', minimumFractionDigits: 2,
})
const COP_SHORT = new Intl.NumberFormat('es-CO', {
  style: 'currency', currency: 'COP', minimumFractionDigits: 2, notation: 'compact',
})

const COLORS: Record<string, string> = {
  'FUNCIONAMIENTO': '#3b82f6',
  'INVERSIÓN': '#10b981',
  'SERVICIO DE LA DEUDA': '#f59e0b',
}

function CustomTooltip({ active, payload }: { active?: boolean; payload?: { payload: TipoGastoData }[] }) {
  if (!active || !payload?.length) return null
  const d = payload[0].payload
  return (
    <div className="rounded-lg border bg-background p-3 shadow-md text-xs space-y-1">
      <p className="font-semibold text-sm">{d.tipo}</p>
      <p>Apropiación: {COP.format(d.apropiacion)}</p>
      <p>Comprometido: {COP.format(d.comprometido)}</p>
      <p>Obligado: {COP.format(d.obligado)}</p>
      <p>Pagado: {COP.format(d.pagado)}</p>
      <p>Disponible: {COP.format(d.disponible)}</p>
      <p className="font-semibold">Ejecución: {d.porcentaje}%</p>
    </div>
  )
}

export function GraficoEjecucionPorTipo({ data }: { data: TipoGastoData[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Ejecución por Tipo de Gasto</CardTitle>
      </CardHeader>
      <CardContent>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart
            data={data}
            layout="vertical"
            margin={{ top: 5, right: 20, left: 10, bottom: 5 }}
          >
            <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
            <XAxis
              type="number"
              tickFormatter={(v: number) => COP_SHORT.format(v)}
              tick={{ fontSize: 10 }}
            />
            <YAxis
              type="category"
              dataKey="tipo"
              width={130}
              tick={{ fontSize: 11 }}
            />
            <Tooltip content={<CustomTooltip />} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Bar dataKey="apropiacion" name="Apropiación" fill="#94a3b8" radius={[0, 2, 2, 0]}>
              {data.map((entry) => (
                <Cell key={entry.tipo} fill="#e2e8f0" />
              ))}
            </Bar>
            <Bar dataKey="comprometido" name="Comprometido" radius={[0, 2, 2, 0]}>
              {data.map((entry) => (
                <Cell key={entry.tipo} fill={COLORS[entry.tipo] ?? '#6b7280'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  )
}
