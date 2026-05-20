import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Progress } from '@/components/ui/progress'
import { Loader2, AlertTriangle, CheckCircle2, Scale } from 'lucide-react'
import { useValidarLimites } from '../hooks/useReservas'
import type { LimiteReservaDetalle } from '../types/reserva.types'
import { cn } from '@/lib/theme'

interface Props {
  vigenciaOrigen?: number
}

function formatCurrency(value: number): string {
  return value.toLocaleString('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 2 })
}

function LimiteBar({ label, detalle }: { label: string; detalle: LimiteReservaDetalle }) {
  if (!detalle.aplica_limite) return null

  const porcentaje = Math.min(detalle.porcentaje_utilizado, 100)
  const excede = detalle.excede_limite
  const cercaAlLimite = detalle.porcentaje_utilizado >= 80 && !excede

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-sm">
        <span className="font-medium text-pres-text">{label}</span>
        <span className={cn(
          'text-xs font-semibold',
          excede ? 'text-red-600 dark:text-red-400' :
          cercaAlLimite ? 'text-amber-600 dark:text-amber-400' :
          'text-emerald-600 dark:text-emerald-400'
        )}>
          {detalle.porcentaje_utilizado.toFixed(1)}% utilizado
        </span>
      </div>

      <Progress
        value={porcentaje}
        className={cn(
          'h-3',
          excede ? '[&>div]:bg-red-500' :
          cercaAlLimite ? '[&>div]:bg-amber-500' :
          '[&>div]:bg-emerald-500'
        )}
      />

      <div className="grid grid-cols-2 gap-x-4 text-xs text-pres-text-secondary">
        <div>
          <span className="block">Reservas actuales</span>
          <span className="font-medium text-pres-text">{formatCurrency(detalle.reservas_actuales)}</span>
        </div>
        <div className="text-right">
          <span className="block">Límite ({detalle.porcentaje_limite}%)</span>
          <span className="font-medium text-pres-text">{formatCurrency(detalle.valor_limite)}</span>
        </div>
      </div>

      <div className="flex justify-between text-xs text-pres-text-secondary">
        <span>Apropiación {detalle.anio_anterior}: {formatCurrency(detalle.apropiacion_anterior)}</span>
        <span>Disponible: {formatCurrency(detalle.disponible)}</span>
      </div>

      {excede && (
        <p className="text-xs text-red-600 dark:text-red-400 font-medium flex items-center gap-1">
          <AlertTriangle className="h-3 w-3" />
          Excede el límite del Art. 78 D.111/96
        </p>
      )}
    </div>
  )
}

export function LimitesReservasInfo({ vigenciaOrigen }: Props) {
  const { data: limites, isLoading, isError } = useValidarLimites(vigenciaOrigen)

  if (!vigenciaOrigen) return null

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 text-sm text-pres-text-secondary py-2">
        <Loader2 className="h-4 w-4 animate-spin" />
        Consultando límites del Art. 78...
      </div>
    )
  }

  if (isError || !limites) return null

  const excedeLimites = !limites.cumple_limites
  const funcInfo = limites.funcionamiento
  const invInfo = limites.inversion

  return (
    <Alert className={cn(
      'border',
      excedeLimites
        ? 'border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20'
        : 'border-emerald-200 dark:border-emerald-800 bg-emerald-50 dark:bg-emerald-900/20'
    )}>
      {excedeLimites ? (
        <AlertTriangle className="h-4 w-4 text-red-600" />
      ) : (
        <CheckCircle2 className="h-4 w-4 text-emerald-600" />
      )}

      <AlertTitle className={cn(
        'flex items-center gap-2 text-sm font-semibold',
        excedeLimites ? 'text-red-800 dark:text-red-200' : 'text-emerald-800 dark:text-emerald-200'
      )}>
        <Scale className="h-4 w-4" />
        Límites de Reservas — Art. 78 D.111/96
      </AlertTitle>

      <AlertDescription className="mt-3 space-y-4">
        {funcInfo?.aplica_limite && (
          <LimiteBar label="Funcionamiento (máx. 2%)" detalle={funcInfo} />
        )}

        {invInfo?.aplica_limite && (
          <LimiteBar label="Inversión (máx. 15%)" detalle={invInfo} />
        )}

        {limites.servicio_deuda > 0 && (
          <div className="text-xs text-pres-text-secondary border-t border-pres-border pt-2">
            Servicio de deuda: {formatCurrency(limites.servicio_deuda)} (sin límite legal específico)
          </div>
        )}
      </AlertDescription>
    </Alert>
  )
}
