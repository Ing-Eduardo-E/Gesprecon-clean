import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Archive, Receipt, CheckCircle, Clock } from 'lucide-react'
import type { ResumenReservas } from '../../services/dashboard.service'

const COP = new Intl.NumberFormat('es-CO', {
  style: 'currency', currency: 'COP', minimumFractionDigits: 2,
})

export function ResumenReservasCard({ data }: { data: ResumenReservas }) {
  const total = data.total_reservas + data.total_cuentas_por_pagar
  const pctEjecutado = total > 0 ? Math.round((data.ejecutadas / total) * 100) : 0

  const items = [
    { label: 'Reservas Presupuestales', value: data.total_reservas, icon: Archive, color: 'text-blue-600' },
    { label: 'Cuentas por Pagar', value: data.total_cuentas_por_pagar, icon: Receipt, color: 'text-amber-600' },
    { label: 'Ejecutadas', value: data.ejecutadas, icon: CheckCircle, color: 'text-emerald-600' },
    { label: 'Pendientes', value: data.pendientes, icon: Clock, color: 'text-red-600' },
  ]

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Reservas y Cuentas por Pagar</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="space-y-1.5">
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground">Ejecución de rezagos</span>
            <span className="font-semibold">{pctEjecutado}%</span>
          </div>
          <Progress value={pctEjecutado} className="h-2.5 [&>div]:bg-emerald-500" />
        </div>

        <div className="grid grid-cols-2 gap-3">
          {items.map((item) => {
            const Icon = item.icon
            return (
              <div key={item.label} className="rounded-md border p-2.5 space-y-1">
                <div className="flex items-center gap-1.5">
                  <Icon className={`h-3.5 w-3.5 ${item.color}`} />
                  <span className="text-[11px] text-muted-foreground">{item.label}</span>
                </div>
                <p className="text-sm font-semibold">{COP.format(item.value)}</p>
              </div>
            )
          })}
        </div>
      </CardContent>
    </Card>
  )
}
