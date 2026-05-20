import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { DollarSign, TrendingUp, FileCheck, CreditCard } from 'lucide-react'
import type { ResumenGastos } from '../../services/dashboard.service'

const COP = new Intl.NumberFormat('es-CO', {
  style: 'currency',
  currency: 'COP',
  minimumFractionDigits: 2,
})

type CardConfig = {
  title: string
  valueKey: keyof Pick<ResumenGastos, 'presupuesto_definitivo' | 'rps_expedidos' | 'obligaciones_causadas' | 'pagos_realizados'>
  pctKey: keyof Pick<ResumenGastos, 'porcentaje_ejecucion_compromisos' | 'porcentaje_ejecucion_obligaciones' | 'porcentaje_ejecucion_pagos'>
  icon: React.ElementType
  color: string
}

const CARDS: CardConfig[] = [
  { title: 'Presupuesto Definitivo', valueKey: 'presupuesto_definitivo', pctKey: 'porcentaje_ejecucion_compromisos', icon: DollarSign, color: 'text-blue-600' },
  { title: 'Comprometido (RPs)', valueKey: 'rps_expedidos', pctKey: 'porcentaje_ejecucion_compromisos', icon: TrendingUp, color: 'text-amber-600' },
  { title: 'Obligado (OPs)', valueKey: 'obligaciones_causadas', pctKey: 'porcentaje_ejecucion_obligaciones', icon: FileCheck, color: 'text-emerald-600' },
  { title: 'Pagado (PPs)', valueKey: 'pagos_realizados', pctKey: 'porcentaje_ejecucion_pagos', icon: CreditCard, color: 'text-purple-600' },
]

const PROGRESS_COLORS: Record<string, string> = {
  'text-blue-600': '[&>div]:bg-blue-600',
  'text-amber-600': '[&>div]:bg-amber-500',
  'text-emerald-600': '[&>div]:bg-emerald-500',
  'text-purple-600': '[&>div]:bg-purple-500',
}

export function ResumenPresupuestalCards({ data }: { data: ResumenGastos }) {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {CARDS.map((cfg) => {
        const Icon = cfg.icon
        const value = cfg.valueKey === 'presupuesto_definitivo'
          ? data[cfg.valueKey]
          : data[cfg.valueKey]
        const pct = cfg.valueKey === 'presupuesto_definitivo'
          ? 100
          : data[cfg.pctKey]

        return (
          <Card key={cfg.title} className="relative overflow-hidden">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {cfg.title}
              </CardTitle>
              <Icon className={`h-4 w-4 ${cfg.color}`} />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{COP.format(value)}</div>
              <div className="mt-3 space-y-1">
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span>{pct}% del presupuesto</span>
                </div>
                <Progress value={pct} className={`h-2 ${PROGRESS_COLORS[cfg.color] ?? ''}`} />
              </div>
            </CardContent>
          </Card>
        )
      })}
    </div>
  )
}
