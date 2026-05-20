/**
 * Componente: Reporte INPANUT (Indicador de PAC No Utilizado)
 *
 * Muestra por mes/vigencia la eficiencia de uso del PAC,
 * con alertas según umbrales normativos (5% personal, 10% inversión).
 */
import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Loader2, AlertTriangle, CheckCircle2 } from 'lucide-react'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Label } from '@/components/ui/label'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { useReporteINPANUT } from '../hooks/useINPANUT'
import type { ResultadoINPANUT } from '../services/inpanut.service'

const MESES = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
]

function formatCurrency(value: number): string {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value)
}

export default function ReporteINPANUT() {
  const { vigenciaActual } = useVigenciaContext()
  const mesActual = new Date().getMonth() + 1
  const [mes, setMes] = useState<number>(mesActual)

  const vigencia = vigenciaActual?.anio ?? new Date().getFullYear()
  const { data, isLoading, isError } = useReporteINPANUT(mes, vigencia)

  return (
    <div className="space-y-6">
      {/* Selector de mes */}
      <Card className="border-pres-border bg-pres-bg-card">
        <CardHeader className="pb-3">
          <CardTitle className="text-lg text-pres-text">Reporte INPANUT</CardTitle>
          <CardDescription className="text-pres-text-muted">
            Indicador de PAC No Utilizado — Vigencia {vigencia}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-end gap-4">
            <div className="w-48">
              <Label className="text-pres-text-muted text-xs mb-1 block">Mes</Label>
              <Select
                value={String(mes)}
                onValueChange={(v) => setMes(Number(v))}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {MESES.map((nombre, i) => (
                    <SelectItem key={i + 1} value={String(i + 1)}>
                      {nombre}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Estado de carga */}
      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="h-6 w-6 animate-spin text-pres-primary mr-2" />
          <span className="text-pres-text-muted">Cargando reporte INPANUT…</span>
        </div>
      )}

      {isError && (
        <Card className="border-destructive">
          <CardContent className="p-6 text-center text-destructive">
            Error al cargar el reporte. Intente nuevamente.
          </CardContent>
        </Card>
      )}

      {data && !isLoading && (
        <>
          {/* Resumen */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <SummaryCard
              label="Registros PAC"
              value={String(data.total_registros)}
            />
            <SummaryCard
              label="Con alerta"
              value={String(data.total_alertas)}
              variant={data.total_alertas > 0 ? 'danger' : 'success'}
            />
            <SummaryCard
              label="Promedio INPANUT"
              value={`${data.promedio_inpanut}%`}
            />
          </div>

          {/* Tabla de resultados */}
          {data.resultados.length === 0 ? (
            <Card className="border-pres-border bg-pres-bg-card">
              <CardContent className="p-8 text-center text-pres-text-muted">
                No hay registros PAC para {MESES[mes - 1]} {vigencia}.
              </CardContent>
            </Card>
          ) : (
            <Card className="border-pres-border bg-pres-bg-card overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-pres-border bg-pres-bg-muted/50">
                      <th className="px-4 py-3 text-left text-pres-text-muted font-medium">Fuente</th>
                      <th className="px-4 py-3 text-right text-pres-text-muted font-medium">Cupo Aprobado</th>
                      <th className="px-4 py-3 text-right text-pres-text-muted font-medium">Ejecutado</th>
                      <th className="px-4 py-3 text-right text-pres-text-muted font-medium">Disponible</th>
                      <th className="px-4 py-3 text-center text-pres-text-muted font-medium">INPANUT %</th>
                      <th className="px-4 py-3 text-center text-pres-text-muted font-medium">Umbral</th>
                      <th className="px-4 py-3 text-center text-pres-text-muted font-medium">Estado</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.resultados.map((r: ResultadoINPANUT, idx: number) => (
                      <tr
                        key={idx}
                        className="border-b border-pres-border last:border-b-0 hover:bg-pres-bg-muted/30"
                      >
                        <td className="px-4 py-3 text-pres-text">
                          <span className="font-mono text-xs mr-2">{r.fuente}</span>
                          {r.fuente_display}
                        </td>
                        <td className="px-4 py-3 text-right text-pres-text tabular-nums">
                          {formatCurrency(r.cupo_aprobado)}
                        </td>
                        <td className="px-4 py-3 text-right text-pres-text tabular-nums">
                          {formatCurrency(r.ejecutado)}
                        </td>
                        <td className="px-4 py-3 text-right text-pres-text tabular-nums">
                          {formatCurrency(r.disponible)}
                        </td>
                        <td className="px-4 py-3 text-center font-semibold tabular-nums">
                          <span className={r.alerta ? 'text-destructive' : 'text-pres-text'}>
                            {r.inpanut.toFixed(2)}%
                          </span>
                        </td>
                        <td className="px-4 py-3 text-center text-pres-text-muted tabular-nums">
                          {r.umbral}%
                        </td>
                        <td className="px-4 py-3 text-center">
                          {r.alerta ? (
                            <Badge variant="destructive" className="gap-1">
                              <AlertTriangle className="h-3 w-3" />
                              Alerta
                            </Badge>
                          ) : (
                            <Badge variant="outline" className="gap-1 text-green-600 border-green-300">
                              <CheckCircle2 className="h-3 w-3" />
                              OK
                            </Badge>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  )
}

function SummaryCard({
  label,
  value,
  variant = 'default',
}: {
  label: string
  value: string
  variant?: 'default' | 'success' | 'danger'
}) {
  const colors = {
    default: 'text-pres-text',
    success: 'text-green-600',
    danger: 'text-destructive',
  }
  return (
    <Card className="border-pres-border bg-pres-bg-card">
      <CardContent className="p-4">
        <p className="text-xs text-pres-text-muted">{label}</p>
        <p className={`text-2xl font-bold ${colors[variant]}`}>{value}</p>
      </CardContent>
    </Card>
  )
}
