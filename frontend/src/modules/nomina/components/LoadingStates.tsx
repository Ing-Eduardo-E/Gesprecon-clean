import React from 'react'
import { Loader2, RefreshCw, AlertCircle, CheckCircle } from 'lucide-react'
import { cn } from '@/lib/utils'

interface LoadingSpinnerProps {
  size?: 'sm' | 'md' | 'lg'
  className?: string
  text?: string
}

/**
 * Componente de spinner de carga con diferentes tamaños y texto opcional
 */
export const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  size = 'md',
  className = '',
  text
}) => {
  const sizeClasses = {
    sm: 'h-4 w-4',
    md: 'h-6 w-6',
    lg: 'h-8 w-8'
  }

  return (
    <div className={cn('flex items-center space-x-2', className)}>
      <Loader2 className={cn('animate-spin text-primary', sizeClasses[size])} />
      {text && <span className="text-sm text-muted-foreground">{text}</span>}
    </div>
  )
}

interface LoadingCardProps {
  title?: string
  description?: string
  className?: string
}

/**
 * Componente de tarjeta de carga para secciones completas
 */
export const LoadingCard: React.FC<LoadingCardProps> = ({
  title = 'Cargando...',
  description = 'Por favor espere un momento',
  className = ''
}) => {
  return (
    <div className={cn('flex flex-col items-center justify-center p-8 space-y-4', className)}>
      <LoadingSpinner size="lg" />
      <div className="text-center space-y-2">
        <h3 className="text-lg font-semibold">{title}</h3>
        <p className="text-sm text-muted-foreground">{description}</p>
      </div>
    </div>
  )
}

interface SkeletonTableProps {
  rows?: number
  columns?: number
  className?: string
}

/**
 * Componente de esqueleto para tablas durante la carga
 */
export const SkeletonTable: React.FC<SkeletonTableProps> = ({
  rows = 5,
  columns = 4,
  className = ''
}) => {
  return (
    <div className={cn('space-y-3', className)}>
      {/* Cabecera de la tabla */}
      <div className="flex space-x-4 p-4 border-b">
        {Array.from({ length: columns }).map((_, index) => (
          <div key={index} className="h-4 bg-muted rounded w-24" />
        ))}
      </div>
      
      {/* Filas de la tabla */}
      {Array.from({ length: rows }).map((_, rowIndex) => (
        <div key={rowIndex} className="flex space-x-4 p-4 border-b">
          {Array.from({ length: columns }).map((_, colIndex) => (
            <div
              key={colIndex}
              className={cn(
                'h-4 bg-muted rounded animate-pulse',
                colIndex === 0 ? 'w-16' : colIndex === columns - 1 ? 'w-20' : 'w-32'
              )}
            />
          ))}
        </div>
      ))}
    </div>
  )
}

interface SkeletonCardProps {
  className?: string
  lines?: number
}

/**
 * Componente de esqueleto para tarjetas durante la carga
 */
export const SkeletonCard: React.FC<SkeletonCardProps> = ({
  className = '',
  lines = 3
}) => {
  return (
    <div className={cn('p-4 space-y-3', className)}>
      <div className="h-6 bg-muted rounded w-3/4 animate-pulse" />
      {Array.from({ length: lines - 1 }).map((_, index) => (
        <div key={index} className="h-4 bg-muted rounded animate-pulse" />
      ))}
    </div>
  )
}

interface LoadingButtonProps {
  loading?: boolean
  children: React.ReactNode
  className?: string
  disabled?: boolean
  loadingText?: string
}

/**
 * Componente de botón con estado de carga
 */
export const LoadingButton: React.FC<LoadingButtonProps> = ({
  loading = false,
  children,
  className = '',
  disabled = false,
  loadingText = 'Cargando...'
}) => {
  return (
    <button
      className={cn(
        'inline-flex items-center justify-center rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 bg-primary text-primary-foreground hover:bg-primary/90 h-10 px-4 py-2',
        className
      )}
      disabled={disabled || loading}
    >
      {loading ? (
        <>
          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          {loadingText}
        </>
      ) : (
        children
      )}
    </button>
  )
}

interface ProgressIndicatorProps {
  value: number
  max?: number
  className?: string
  showLabel?: boolean
  label?: string
  color?: 'primary' | 'success' | 'warning' | 'error'
}

/**
 * Componente de indicador de progreso
 */
export const ProgressIndicator: React.FC<ProgressIndicatorProps> = ({
  value,
  max = 100,
  className = '',
  showLabel = true,
  label,
  color = 'primary'
}) => {
  const percentage = Math.min((value / max) * 100, 100)
  
  const colorClasses = {
    primary: 'bg-primary',
    success: 'bg-green-500',
    warning: 'bg-yellow-500',
    error: 'bg-red-500'
  }

  return (
    <div className={cn('space-y-2', className)}>
      {showLabel && (
        <div className="flex justify-between text-sm">
          <span>{label || 'Progreso'}</span>
          <span>{percentage.toFixed(1)}%</span>
        </div>
      )}
      <div className="w-full bg-secondary rounded-full h-2">
        <div
          className={cn('h-2 rounded-full transition-all duration-300', colorClasses[color])}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  )
}

interface StatusMessageProps {
  type: 'loading' | 'success' | 'error' | 'warning' | 'info'
  title: string
  description?: string
  className?: string
  action?: {
    label: string
    onClick: () => void
  }
}

/**
 * Componente de mensaje de estado con diferentes tipos
 */
export const StatusMessage: React.FC<StatusMessageProps> = ({
  type,
  title,
  description,
  className = '',
  action
}) => {
  const icons = {
    loading: <Loader2 className="h-5 w-5 animate-spin" />,
    success: <CheckCircle className="h-5 w-5" />,
    error: <AlertCircle className="h-5 w-5" />,
    warning: <AlertCircle className="h-5 w-5" />,
    info: <AlertCircle className="h-5 w-5" />
  }

  const colorClasses = {
    loading: 'border-nomin-accent-copper/30 bg-nomin-accent-copper/10 text-blue-800',
    success: 'border-green-200 bg-green-50 text-green-800',
    error: 'border-red-200 bg-red-50 text-red-800',
    warning: 'border-yellow-200 bg-yellow-50 text-yellow-800',
    info: 'border-gray-200 bg-gray-50 text-gray-800'
  }

  const iconColors = {
    loading: 'text-nomin-accent-copper',
    success: 'text-green-500',
    error: 'text-red-500',
    warning: 'text-yellow-500',
    info: 'text-gray-500'
  }

  return (
    <div className={cn(
      'flex items-start space-x-3 p-4 rounded-lg border',
      colorClasses[type],
      className
    )}>
      <div className={cn('flex-shrink-0', iconColors[type])}>
        {icons[type]}
      </div>
      <div className="flex-1 min-w-0">
        <h3 className="text-sm font-medium">{title}</h3>
        {description && (
          <p className="text-sm mt-1 opacity-90">{description}</p>
        )}
        {action && (
          <button
            onClick={action.onClick}
            className="mt-2 text-sm font-medium underline hover:no-underline"
          >
            {action.label}
          </button>
        )}
      </div>
    </div>
  )
}

interface EmptyStateProps {
  title: string
  description?: string
  icon?: React.ReactNode
  action?: {
    label: string
    onClick: () => void
  }
  className?: string
}

/**
 * Componente para mostrar estados vacíos
 */
export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  icon,
  action,
  className = ''
}) => {
  return (
    <div className={cn('flex flex-col items-center justify-center p-8 text-center space-y-4', className)}>
      {icon && (
        <div className="text-muted-foreground">
          {icon}
        </div>
      )}
      <div className="space-y-2">
        <h3 className="text-lg font-semibold">{title}</h3>
        {description && (
          <p className="text-sm text-muted-foreground">{description}</p>
        )}
      </div>
      {action && (
        <button
          onClick={action.onClick}
          className="inline-flex items-center justify-center rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 bg-primary text-primary-foreground hover:bg-primary/90 h-10 px-4 py-2"
        >
          {action.label}
        </button>
      )}
    </div>
  )
}

interface RetryButtonProps {
  onRetry: () => void
  loading?: boolean
  className?: string
}

/**
 * Componente de botón de reintentar
 */
export const RetryButton: React.FC<RetryButtonProps> = ({
  onRetry,
  loading = false,
  className = ''
}) => {
  return (
    <button
      onClick={onRetry}
      disabled={loading}
      className={cn(
        'inline-flex items-center space-x-2 text-sm text-muted-foreground hover:text-foreground',
        className
      )}
    >
      <RefreshCw className={cn('h-4 w-4', loading && 'animate-spin')} />
      <span>{loading ? 'Reintentando...' : 'Reintentar'}</span>
    </button>
  )
}