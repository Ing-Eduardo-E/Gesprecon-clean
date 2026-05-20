/**
 * Tarjeta reutilizable para el módulo de contabilidad
 */

import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import {
  TrendingUp,
  TrendingDown,
  Minus,
  MoreHorizontal
} from 'lucide-react'
import { useContabilidadTheme } from '../contexts/ContabilidadThemeContext'

interface ContabilidadCardProps {
  title: string
  value: string | number
  description?: string
  trend?: {
    value: number
    direction: 'up' | 'down' | 'stable'
  }
  badge?: {
    text: string
    variant: 'default' | 'secondary' | 'destructive' | 'outline'
  }
  actions?: Array<{
    label: string
    icon: React.ReactNode
    onClick: () => void
    variant?: 'default' | 'outline' | 'destructive' | 'ghost'
  }>
  className?: string
  children?: React.ReactNode
  onClick?: () => void
  hoverable?: boolean
}

const ContabilidadCard: React.FC<ContabilidadCardProps> = ({
  title,
  value,
  description,
  trend,
  badge,
  actions,
  className,
  children,
  onClick,
  hoverable = false
}) => {
  const { theme } = useContabilidadTheme()

  const getTrendIcon = () => {
    switch (trend?.direction) {
      case 'up':
        return <TrendingUp className="h-4 w-4 text-[var(--cont-success)]" />
      case 'down':
        return <TrendingDown className="h-4 w-4 text-[var(--cont-danger)]" />
      case 'stable':
        return <Minus className="h-4 w-4 text-[var(--cont-text-muted)]" />
      default:
        return null
    }
  }

  const getTrendColor = () => {
    switch (trend?.direction) {
      case 'up':
        return 'text-[var(--cont-success)]'
      case 'down':
        return 'text-[var(--cont-danger)]'
      case 'stable':
        return 'text-[var(--cont-text-muted)]'
      default:
        return 'text-[var(--cont-text-muted)]'
    }
  }

  return (
    <Card 
      className={cn(
        'transition-all duration-200',
        hoverable && 'cursor-pointer hover:shadow-md hover:scale-[1.02]',
        className
      )}
      onClick={onClick}
    >
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium text-[var(--cont-text)]">
          {title}
        </CardTitle>
        
        <div className="flex items-center space-x-2">
          {badge && (
            <Badge variant={badge.variant} className="text-xs">
              {badge.text}
            </Badge>
          )}
          
          {trend && (
            <div className="flex items-center space-x-1">
              {getTrendIcon()}
              <span className={cn('text-xs font-medium', getTrendColor())}>
                {trend.value > 0 ? '+' : ''}{trend.value}%
              </span>
            </div>
          )}
          
          {actions && actions.length > 0 && (
            <div className="relative group">
              <Button
                variant="ghost"
                size="sm"
                className="h-8 w-8 p-0 text-[var(--cont-text)]"
                onClick={(e) => e.stopPropagation()}
              >
                <MoreHorizontal className="h-4 w-4" />
              </Button>
              
              {/* Dropdown de acciones */}
              <div className="absolute right-0 top-full mt-1 w-48 bg-[var(--cont-background)] border-[var(--cont-border)] rounded-md shadow-lg opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 z-10">
                <div className="py-1">
                  {actions.map((action, index) => (
                    <button
                      key={index}
                      onClick={(e) => {
                        e.stopPropagation()
                        action.onClick()
                      }}
                      className={cn(
                        'w-full px-3 py-2 text-left text-sm flex items-center space-x-2 hover:bg-[var(--cont-border-light)]',
                        action.variant === 'destructive' && 'text-[var(--cont-danger)] hover:bg-[var(--cont-danger)]/10'
                      )}
                    >
                      {action.icon}
                      <span>{action.label}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </CardHeader>
      
      <CardContent>
        <div className="text-2xl font-bold text-[var(--cont-text)]">
          {typeof value === 'number' ? value.toLocaleString('es-CO') : value}
        </div>
        
        {description && (
          <p className="text-xs text-muted-foreground mt-1">
            {description}
          </p>
        )}
        
        {children}
      </CardContent>
    </Card>
  )
}

export default ContabilidadCard