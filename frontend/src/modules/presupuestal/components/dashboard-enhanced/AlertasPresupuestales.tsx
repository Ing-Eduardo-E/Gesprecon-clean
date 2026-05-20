import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { AlertCircle, AlertTriangle, Info, CheckCircle } from 'lucide-react'
import type { AlertaPresupuestal } from '../../services/dashboard.service'

const ICON_MAP: Record<string, React.ElementType> = {
  critico: AlertCircle,
  advertencia: AlertTriangle,
  info: Info,
}

const BADGE_VARIANT: Record<string, 'destructive' | 'secondary' | 'outline'> = {
  critico: 'destructive',
  advertencia: 'secondary',
  info: 'outline',
}

const BORDER_COLOR: Record<string, string> = {
  critico: 'border-l-red-500',
  advertencia: 'border-l-amber-500',
  info: 'border-l-blue-500',
}

const ICON_COLOR: Record<string, string> = {
  critico: 'text-red-500',
  advertencia: 'text-amber-500',
  info: 'text-blue-500',
}

export function AlertasPresupuestales({ data }: { data: AlertaPresupuestal[] }) {
  const sinAlertas = data.length === 1 && data[0].tipo === 'SIN_ALERTAS'

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center justify-between text-base">
          <span>Alertas Presupuestales</span>
          {!sinAlertas && (
            <Badge variant="secondary" className="text-xs">
              {data.length}
            </Badge>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-2 max-h-[340px] overflow-y-auto">
        {sinAlertas ? (
          <div className="flex items-center gap-3 rounded-md border border-emerald-200 bg-emerald-50 p-3 dark:border-emerald-800 dark:bg-emerald-950">
            <CheckCircle className="h-5 w-5 text-emerald-600 shrink-0" />
            <p className="text-sm text-emerald-700 dark:text-emerald-300">
              No hay alertas presupuestales pendientes
            </p>
          </div>
        ) : (
          data.map((alerta, i) => {
            const Icon = ICON_MAP[alerta.nivel] ?? Info
            return (
              <div
                key={`${alerta.tipo}-${i}`}
                className={`flex items-start gap-3 rounded-md border-l-4 bg-muted/50 p-3 ${BORDER_COLOR[alerta.nivel] ?? ''}`}
              >
                <Icon className={`h-4 w-4 mt-0.5 shrink-0 ${ICON_COLOR[alerta.nivel] ?? ''}`} />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <p className="text-sm font-medium">{alerta.mensaje}</p>
                  </div>
                  {alerta.cantidad != null && (
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {alerta.cantidad} elemento(s) afectado(s)
                    </p>
                  )}
                </div>
                <Badge variant={BADGE_VARIANT[alerta.nivel] ?? 'outline'} className="text-[10px] shrink-0">
                  {alerta.nivel.toUpperCase()}
                </Badge>
              </div>
            )
          })
        )}
      </CardContent>
    </Card>
  )
}
