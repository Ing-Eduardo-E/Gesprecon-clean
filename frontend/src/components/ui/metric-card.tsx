import React from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { LucideIcon } from 'lucide-react'

interface MetricCardProps {
  title: string
  value: string | number
  description?: string
  icon: LucideIcon
  trend?: {
    value: number
    label: string
    type: 'increase' | 'decrease' | 'neutral'
  }
  status?: 'success' | 'warning' | 'error' | 'info'
  className?: string
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  description,
  icon: Icon,
  trend,
  status,
  className
}) => {
  const getStatusColor = (status?: string) => {
    switch (status) {
      case 'success': return 'text-green-600 dark:text-green-400 bg-green-100 dark:bg-green-900/40'
      case 'warning': return 'text-amber-600 dark:text-amber-400 bg-amber-100 dark:bg-amber-900/40'
      case 'error': return 'text-red-600 dark:text-red-400 bg-red-100 dark:bg-red-900/40'
      case 'info': return 'text-blue-600 dark:text-blue-400 bg-blue-100 dark:bg-blue-900/40'
      default: return 'text-slate-600 dark:text-slate-400 bg-slate-100 dark:bg-slate-700/60'
    }
  }

  const getTrendColor = (type: string) => {
    switch (type) {
      case 'increase': return 'text-green-600 dark:text-green-400 bg-green-100 dark:bg-green-900/40'
      case 'decrease': return 'text-red-600 dark:text-red-400 bg-red-100 dark:bg-red-900/40'
      default: return 'text-slate-600 dark:text-slate-400 bg-slate-100 dark:bg-slate-700/60'
    }
  }

  return (
    <Card className={cn("gesprecon-stats-card group", className)}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium text-slate-500 dark:text-slate-400">
          {title}
        </CardTitle>
        <div className={cn("p-2 rounded-full transition-transform duration-300 group-hover:scale-110", getStatusColor(status))}>
          <Icon className="h-4 w-4" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold text-slate-900 dark:text-white mb-1">
          {typeof value === 'number' ? value.toLocaleString('es-CO') : value}
        </div>
        {description && (
          <CardDescription className="text-xs text-slate-500 dark:text-slate-400 mb-2">
            {description}
          </CardDescription>
        )}
        {trend && (
          <div className="flex items-center text-xs">
            <Badge 
              variant="secondary" 
              className={cn("px-2 py-1", getTrendColor(trend.type))}
            >
              {trend.type === 'increase' ? '+' : trend.type === 'decrease' ? '-' : ''}
              {trend.value}%
            </Badge>
            <span className="ml-2 text-slate-500 dark:text-slate-400">{trend.label}</span>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

interface MetricGridProps {
  children: React.ReactNode
  className?: string
}

export const MetricGrid: React.FC<MetricGridProps> = ({ children, className }) => {
  return (
    <div className={cn(
      "grid gap-4 md:gap-6",
      "grid-cols-1 sm:grid-cols-2 lg:grid-cols-4",
      className
    )}>
      {children}
    </div>
  )
}
