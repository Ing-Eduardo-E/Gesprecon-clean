/**
 * SkeletonBeneficiarios
 * Componentes de loading para el dashboard de Beneficiarios
 */

import { Skeleton } from '@/components/ui/skeleton'
import { Card, CardContent } from '@/components/ui/card'
import { cn } from '@/lib/utils'
import { beneficiariosColors } from '../../styles/beneficiarios-classes'

/**
 * Skeleton de tarjeta de métrica
 */
export function SkeletonMetricCard({ className }: { className?: string }) {
  return (
    <Card className={cn('benef-card', className)}>
      <CardContent className="p-6">
        <div className="flex flex-col gap-3">
          <Skeleton className="h-4 w-16" />
          <Skeleton className="h-12 w-24" />
          <div className="flex items-center gap-2">
            <Skeleton className="h-4 w-20" />
            <div className="flex-1">
              <div className="h-2 w-full max-w-[100px] bg-muted/20 rounded-full" />
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

/**
 * Skeleton de tarjeta de estadísticas por tipo
 */
export function SkeletonStatsCard({ className }: { className?: string }) {
  return (
    <Card className={cn('benef-card', className)}>
      <CardContent className="p-4">
        <div className="flex items-center gap-3">
          <Skeleton className="h-10 w-10 rounded-lg" />
          <div className="flex-1">
            <Skeleton className="h-4 w-20 mb-2" />
            <Skeleton className="h-8 w-16" />
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

/**
 * Skeleton de pipeline
 */
export function SkeletonPipeline({ steps = 5 }: { steps?: number }) {
  return (
    <Card className="benef-card">
      <CardContent className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          {Array.from({ length: steps }).map((_, i) => (
            <div key={i} className="flex flex-col items-center gap-2 min-w-[100px] flex-1">
              <Skeleton className="h-8 w-8 mx-auto rounded-lg" />
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-4 w-full" />
              {i < steps - 1 && <Skeleton className="hidden lg:block h-6 w-6 mx-auto" />}
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}

/**
 * Skeleton de panel de alertas
 */
export function SkeletonAlertsPanel({ className }: { className?: string }) {
  return (
    <Card className={cn('benef-card', className)}>
      <CardContent className="p-4">
        <div className="flex flex-col gap-4">
          <div className="flex items-center justify-between">
            <Skeleton className="h-5 w-24" />
            <Skeleton className="h-5 w-20" />
          </div>
          <div className="flex flex-col gap-3">
            {Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="flex items-center gap-3 p-3 rounded-lg bg-muted/30">
                <Skeleton className="h-8 w-8 rounded-full" />
                <div className="flex-1">
                  <Skeleton className="h-4 w-full mb-1" />
                  <Skeleton className="h-3 w-32" />
                </div>
                <Skeleton className="h-8 w-8 ml-auto" />
              </div>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

/**
 * Skeleton de gráfico de tendencia
 */
export function SkeletonTrendChart({ className }: { className?: string }) {
  return (
    <Card className={cn('benef-card', className)}>
      <CardContent className="p-6">
        <div className="flex items-center justify-between mb-6">
          <Skeleton className="h-5 w-32" />
          <Skeleton className="h-8 w-24" />
        </div>
        <div className="h-[200px] flex items-end gap-2">
          {Array.from({ length: 12 }).map((_, i) => (
            <div key={i} className="flex-1 flex flex-col gap-1">
              <Skeleton className="h-full w-full" style={{ animationDelay: `${i * 50}ms` }} />
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}

/**
 * Skeleton de gráfico de distribución
 */
export function SkeletonTypeDistribution({ className }: { className?: string }) {
  return (
    <Card className={cn('benef-card', className)}>
      <CardContent className="p-6">
        <Skeleton className="h-5 w-40 mb-6" />
        <div className="flex items-center gap-6">
          <div className="flex-1 h-[200px] flex items-center justify-center">
            <Skeleton className="h-32 w-32 rounded-full" />
          </div>
          <div className="flex-1 space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="flex items-center gap-3">
                <Skeleton className="h-3 w-3 rounded-full" />
                <Skeleton className="h-4 w-20 flex-1" />
                <Skeleton className="h-4 w-16" />
              </div>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

/**
 * Skeleton de lista de beneficiarios
 */
export function SkeletonBeneficiariosList({ count = 5 }: { count?: number }) {
  return (
    <Card className="benef-card">
      <CardContent className="p-4">
        <div className="flex flex-col gap-3">
          {Array.from({ length: count }).map((_, i) => (
            <div key={i} className="flex items-center gap-4 p-3 rounded-lg border bg-muted/30">
              <Skeleton className="h-10 w-10 rounded-full" />
              <div className="flex-1 space-y-2">
                <Skeleton className="h-5 w-32" />
                <Skeleton className="h-4 w-48" />
              </div>
              <Skeleton className="h-8 w-20" />
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
