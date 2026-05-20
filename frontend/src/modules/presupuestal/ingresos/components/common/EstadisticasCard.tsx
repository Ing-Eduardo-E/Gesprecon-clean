/**
 * Componente de tarjeta para mostrar estadísticas de ingresos
 */

import React, { memo } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { TrendingUp, TrendingDown, Minus } from 'lucide-react'

interface EstadisticasCardProps {
  titulo: string
  valor: string | number
  subtitulo?: string
  tendencia?: {
    valor: number
    direccion: 'up' | 'down' | 'stable'
  }
  icono?: React.ReactNode
  badge?: {
    texto: string
    variant?: 'default' | 'secondary' | 'destructive' | 'outline'
  }
  className?: string
  colorScheme?: 'green' | 'blue' | 'purple' | 'orange' | 'default'
}

export const EstadisticasCard: React.FC<EstadisticasCardProps> = memo(({
  titulo,
  valor,
  subtitulo,
  tendencia,
  icono,
  badge,
  className = '',
  colorScheme = 'default',
}) => {
  const getTendenciaIcon = () => {
    if (!tendencia) return null

    const iconClass = 'h-4 w-4'
    switch (tendencia.direccion) {
      case 'up':
        return <TrendingUp className={`${iconClass} text-green-600 dark:text-green-400`} />
      case 'down':
        return <TrendingDown className={`${iconClass} text-red-600 dark:text-red-400`} />
      case 'stable':
        return <Minus className={`${iconClass} text-gray-600 dark:text-gray-400`} />
    }
  }

  const getTendenciaColor = () => {
    if (!tendencia) return ''
    switch (tendencia.direccion) {
      case 'up':
        return 'text-green-600 dark:text-green-400'
      case 'down':
        return 'text-red-600 dark:text-red-400'
      case 'stable':
        return 'text-gray-600 dark:text-gray-400'
    }
  }

  const getColorClasses = () => {
    switch (colorScheme) {
      case 'green':
        return 'bg-gradient-to-br from-green-50 to-emerald-100 dark:from-green-950/30 dark:to-emerald-950/20 border-2 border-green-300 dark:border-green-700/40'
      case 'blue':
        return 'bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-blue-950/30 dark:to-indigo-950/20 border-2 border-blue-300 dark:border-blue-700/40'
      case 'purple':
        return 'bg-gradient-to-br from-purple-50 to-violet-100 dark:from-purple-950/30 dark:to-violet-950/20 border-2 border-purple-300 dark:border-purple-700/40'
      case 'orange':
        return 'bg-gradient-to-br from-orange-50 to-amber-100 dark:from-orange-950/30 dark:to-amber-950/20 border-2 border-orange-300 dark:border-orange-700/40'
      default:
        return 'bg-pres-bg-card border border-pres-border'
    }
  }

  const getTitleColorClasses = () => {
    switch (colorScheme) {
      case 'green':
        return 'text-green-700 dark:text-green-300'
      case 'blue':
        return 'text-blue-700 dark:text-blue-300'
      case 'purple':
        return 'text-purple-700 dark:text-purple-300'
      case 'orange':
        return 'text-orange-700 dark:text-orange-300'
      default:
        return 'text-pres-text'
    }
  }

  const getValueColorClasses = () => {
    switch (colorScheme) {
      case 'green':
        return 'text-green-700 dark:text-green-300'
      case 'blue':
        return 'text-blue-700 dark:text-blue-300'
      case 'purple':
        return 'text-purple-700 dark:text-purple-300'
      case 'orange':
        return 'text-orange-700 dark:text-orange-300'
      default:
        return 'text-pres-text'
    }
  }

  return (
    <Card className={`${getColorClasses()} transition-all shadow-sm hover:shadow-md ${className}`}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className={`text-sm font-semibold ${getTitleColorClasses()} transition-colors`}>{titulo}</CardTitle>
        {icono && <div className={`${getTitleColorClasses()} transition-colors`}>{icono}</div>}
        {badge && (
          <Badge variant={badge.variant || 'secondary'}>{badge.texto}</Badge>
        )}
      </CardHeader>
      <CardContent>
        <div className={`text-2xl font-bold ${getValueColorClasses()} transition-colors`}>{valor}</div>
        
        {(subtitulo || tendencia) && (
          <div className="flex items-center space-x-2 mt-1">
            {tendencia && (
              <div className="flex items-center space-x-1">
                {getTendenciaIcon()}
                <span className={`text-xs ${getTendenciaColor()}`}>
                  {Math.abs(tendencia.valor)}%
                </span>
              </div>
            )}
            {subtitulo && (
              <p className={`text-xs ${getTitleColorClasses()} opacity-70 transition-colors`}>{subtitulo}</p>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
})

EstadisticasCard.displayName = 'EstadisticasCard'
