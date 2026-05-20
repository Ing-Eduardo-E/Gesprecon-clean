/**
 * Componente ProgressBar reutilizable
 * Solución completamente sin estilos inline usando CSS módulos
 */
import { useEffect, useRef } from 'react'
import styles from './ProgressBar.module.css'

interface ProgressBarProps {
  percentage: number
  color?: 'blue' | 'green' | 'yellow' | 'red' | 'gray'
  height?: 'xs' | 'sm' | 'md' | 'lg'
  showPercentage?: boolean
  className?: string
  compact?: boolean
}

const colorClasses = {
  blue: 'bg-blue-600',
  green: 'bg-green-500', 
  yellow: 'bg-yellow-500',
  red: 'bg-red-500',
  gray: 'bg-gray-500'
}

const heightClasses = {
  xs: 'h-1',
  sm: 'h-1.5',
  md: 'h-2',
  lg: 'h-3'
}

export function ProgressBar({ 
  percentage, 
  color = 'blue', 
  height = 'md', 
  showPercentage = false,
  className = '',
  compact = false
}: ProgressBarProps) {
  const fillRef = useRef<HTMLDivElement>(null)
  const clampedPercentage = Math.max(0, Math.min(100, percentage))
  
  useEffect(() => {
    if (fillRef.current) {
      // Usar CSS custom property sin style inline
      fillRef.current.style.setProperty('--progress-percentage', `${clampedPercentage}%`)
    }
  }, [clampedPercentage])
  
  if (compact) {
    return (
      <div className={`flex items-center gap-2 ${className}`}>
        <div className={`flex-1 bg-gray-200 dark:bg-gray-700 rounded-full ${heightClasses[height]} overflow-hidden`}>
          <div 
            ref={fillRef}
            className={`${colorClasses[color]} ${heightClasses[height]} rounded-full ${styles['progress-bar-fill']}`}
          ></div>
        </div>
        <span className="text-xs text-pres-text-secondary font-medium min-w-[3rem] text-right">
          {clampedPercentage.toFixed(1)}%
        </span>
      </div>
    )
  }
  
  return (
    <div className={`w-full ${className}`}>
      <div className={`w-full bg-gray-200 dark:bg-gray-700 rounded-full ${heightClasses[height]} overflow-hidden`}>
        <div 
          ref={fillRef}
          className={`${colorClasses[color]} ${heightClasses[height]} rounded-full ${styles['progress-bar-fill']}`}
        ></div>
      </div>
      {showPercentage && (
        <span className="text-xs text-pres-text-secondary ml-2">
          {clampedPercentage.toFixed(1)}%
        </span>
      )}
    </div>
  )
}
