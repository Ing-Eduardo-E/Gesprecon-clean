/**
 * BeneficiariosMetricCard
 * Tarjeta de métrica principal para el dashboard de Beneficiarios
 */

import { memo, useEffect, useRef } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import './BeneficiariosMetricCard.css'

export interface MetricCardProps {
  title: string
  value: string | number
  valueColor?: string
  progress?: {
    percent: number
    label: string
    color: string
  }
  indicator?: {
    label: string
    color: string
  }
  badge?: {
    label: string
    variant?: 'default' | 'secondary' | 'outline' | 'destructive'
  }
  borderColor?: string
  onClick?: () => void
  icon?: React.ElementType
  trend?: 'up' | 'down' | 'neutral'
}

/**
 * Tarjeta de métrica principal del dashboard
 */
export const BeneficiariosMetricCard = memo(function BeneficiariosMetricCard({
  title,
  value,
  valueColor = 'text-benef-text',
  progress,
  indicator,
  badge,
  borderColor,
  onClick,
  icon: Icon,
  trend,
}: MetricCardProps) {
  const cardRef = useRef<HTMLDivElement>(null)
  const progressRef = useRef<HTMLDivElement>(null)
  const indicatorDotRef = useRef<HTMLSpanElement>(null)
  const indicatorLabelRef = useRef<HTMLSpanElement>(null)

  useEffect(() => {
    if (cardRef.current && borderColor) {
      cardRef.current.style.setProperty('--metric-border-color', borderColor)
    }
  }, [borderColor])

  useEffect(() => {
    if (progressRef.current && progress) {
      progressRef.current.style.setProperty('--metric-progress-width', `${Math.min(progress.percent, 100)}%`)
      progressRef.current.style.setProperty('--metric-progress-color', progress.color)
    }
  }, [progress])

  useEffect(() => {
    if (indicator) {
      if (indicatorDotRef.current) {
        indicatorDotRef.current.style.setProperty('--metric-indicator-color', indicator.color)
      }
      if (indicatorLabelRef.current) {
        indicatorLabelRef.current.style.setProperty('--metric-indicator-color', indicator.color)
      }
    }
  }, [indicator])

  const valueDisplay = typeof value === 'number' ? value.toLocaleString('es-CO') : value

  return (
    <Card
      ref={cardRef}
      onClick={onClick}
      className={cn(
        'benef-card metric-card relative overflow-hidden group',
        onClick && 'cursor-pointer hover:shadow-xl hover:-translate-y-1 transition-all duration-300',
        borderColor && 'metric-card-border'
      )}
    >
      {/* Subtle background glow effect */}
      <div className="absolute -right-6 -top-6 w-24 h-24 bg-benef-accent-orange/10 dark:bg-benef-accent-orange/5 rounded-full blur-2xl group-hover:bg-benef-accent-orange/20 transition-all duration-500" />

      <CardContent className="p-6 relative z-10">
        {/* Header: Title and optional Badge/Icon */}
        <div className="flex items-start justify-between mb-2">
          <h3 className="text-sm font-medium text-benef-text-secondary">
            {title}
          </h3>
          <div className="flex items-center gap-2">
            {badge && (
              <Badge variant={badge.variant} className="text-xs font-semibold px-2 py-0.5 shadow-sm">
                {badge.label}
              </Badge>
            )}
            {Icon && (
              <div className="p-2 shadow-sm rounded-lg bg-white/50 dark:bg-slate-800/50 backdrop-blur-sm border border-black/5 dark:border-white/5">
                <Icon className="h-4 w-4 text-benef-accent-orange opacity-80" />
              </div>
            )}
          </div>
        </div>

        {/* Value container */}
        <div className="flex items-baseline gap-2 mb-4 mt-2">
          <span className={cn('text-4xl font-extrabold tracking-tight', valueColor)}>
            {valueDisplay}
          </span>

          {/* Trend indicator inside value row if present */}
          {trend && (
            <div className={cn(
              'flex items-center gap-1 text-sm font-medium px-1.5 py-0.5 rounded-md',
              trend === 'up' && 'text-emerald-700 bg-emerald-100 dark:text-emerald-400 dark:bg-emerald-950/50',
              trend === 'down' && 'text-rose-700 bg-rose-100 dark:text-rose-400 dark:bg-rose-950/50',
              trend === 'neutral' && 'text-slate-700 bg-slate-100 dark:text-slate-400 dark:bg-slate-900/50'
            )}>
              {trend === 'up' && <TrendingUp className="h-3.5 w-3.5" />}
              {trend === 'down' && <TrendingDown className="h-3.5 w-3.5" />}
              {trend === 'neutral' && <Minus className="h-3.5 w-3.5" />}
            </div>
          )}
        </div>

        {/* Footer: Progress bar OR Indicator */}
        <div className="mt-4 pt-4 border-t border-benef-border-subtle/50">
          {progress && (
            <div className="space-y-2">
              <div className="flex justify-between items-center text-xs text-benef-text-muted">
                <span className="font-medium">{progress.label}</span>
              </div>
              <div className="benef-progress-track bg-slate-100 dark:bg-slate-800/50 h-1.5 shadow-inner">
                <div
                  ref={progressRef}
                  className="metric-progress-bar shadow-[0_0_10px_rgba(234,88,12,0.5)]"
                />
              </div>
            </div>
          )}

          {indicator && !progress && (
            <div className="flex items-center gap-2">
              <span
                ref={indicatorDotRef}
                className="metric-indicator-dot shrink-0 shadow-sm"
              />
              <span
                ref={indicatorLabelRef}
                className="text-xs font-medium text-benef-text-muted metric-indicator-label"
              >
                {indicator.label}
              </span>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  )
})

BeneficiariosMetricCard.displayName = 'BeneficiariosMetricCard'

