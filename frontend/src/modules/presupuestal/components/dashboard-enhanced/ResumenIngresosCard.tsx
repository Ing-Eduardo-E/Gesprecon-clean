import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { ArrowDownToLine, TrendingUp, Wallet } from 'lucide-react'
import type { ResumenIngresos } from '../../services/dashboard.service'

const COP = new Intl.NumberFormat('es-CO', {
  style: 'currency', currency: 'COP', minimumFractionDigits: 2,
})

export function ResumenIngresosCard({ data }: { data: ResumenIngresos }) {
  const items = [
    {
      label: 'Proyectado (Definitivo)',
      value: data.presupuesto_definitivo,
      pct: 100,
      icon: TrendingUp,
      color: 'text-blue-600',
      progressColor: '[&>div]:bg-blue-500',
    },
    {
      label: 'Reconocido',
      value: data.reconocidos,
      pct: data.porcentaje_reconocimiento,
      icon: ArrowDownToLine,
      color: 'text-emerald-600',
      progressColor: '[&>div]:bg-emerald-500',
    },
    {
      label: 'Recaudado',
      value: data.recaudados,
      pct: data.porcentaje_recaudo,
      icon: Wallet,
      color: 'text-amber-600',
      progressColor: '[&>div]:bg-amber-500',
    },
  ]

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Resumen de Ingresos</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {items.map((item) => {
          const Icon = item.icon
          return (
            <div key={item.label} className="space-y-1.5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Icon className={`h-4 w-4 ${item.color}`} />
                  <span className="text-sm font-medium">{item.label}</span>
                </div>
                <span className="text-sm font-semibold">{COP.format(item.value)}</span>
              </div>
              <div className="flex items-center gap-2">
                <Progress value={item.pct} className={`h-2 flex-1 ${item.progressColor}`} />
                <span className="text-xs text-muted-foreground w-12 text-right">{item.pct}%</span>
              </div>
            </div>
          )
        })}
        {data.modificaciones !== 0 && (
          <div className="rounded-md bg-muted/50 p-2 text-xs text-muted-foreground">
            Modificaciones: {COP.format(data.modificaciones)}
            {' '}({data.modificaciones > 0 ? '+' : ''}{((data.modificaciones / (data.presupuesto_inicial || 1)) * 100).toFixed(1)}%)
          </div>
        )}
      </CardContent>
    </Card>
  )
}
