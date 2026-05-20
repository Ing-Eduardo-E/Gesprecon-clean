import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import type { TopRubroData } from '../../services/dashboard.service'

const COP = new Intl.NumberFormat('es-CO', {
  style: 'currency', currency: 'COP', minimumFractionDigits: 2,
})

function progressColor(pct: number): string {
  if (pct >= 90) return '[&>div]:bg-red-500'
  if (pct >= 70) return '[&>div]:bg-amber-500'
  return '[&>div]:bg-emerald-500'
}

export function TablaTopRubros({ data }: { data: TopRubroData[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Top Rubros por Ejecución</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 max-h-[400px] overflow-y-auto">
        {data.length === 0 && (
          <p className="text-sm text-muted-foreground text-center py-4">
            No hay rubros con ejecución en esta vigencia
          </p>
        )}
        {data.map((rubro) => (
          <div key={rubro.codigo} className="space-y-1.5">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0 flex-1">
                <p className="text-xs font-mono text-muted-foreground">{rubro.codigo}</p>
                <p className="text-sm font-medium truncate" title={rubro.nombre}>
                  {rubro.nombre}
                </p>
              </div>
              <span className="text-sm font-semibold whitespace-nowrap">
                {rubro.porcentaje}%
              </span>
            </div>
            <Progress value={rubro.porcentaje} className={`h-2 ${progressColor(rubro.porcentaje)}`} />
            <div className="flex justify-between text-[11px] text-muted-foreground">
              <span>Ejecutado: {COP.format(rubro.ejecutado)}</span>
              <span>Apropiación: {COP.format(rubro.apropiacion)}</span>
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  )
}
