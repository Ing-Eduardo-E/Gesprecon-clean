/**
 * Badge visual para mostrar estado de aprobación presupuestal
 *
 * Variantes:
 * - BORRADOR: Gris con icono de reloj
 * - APROBADO: Verde con icono de check
 *
 * Tamaños: sm (pequeño), md (mediano)
 */

import { Badge } from '@/components/ui/badge'
import { CheckCircle2, Clock } from 'lucide-react'
import type { EstadoAprobacion } from '../../../shared/types/aprobaciones.types'
import { ESTADOS_APROBACION } from '../../../shared/types/aprobaciones.types'

interface EstadoAprobacionBadgeProps {
  /** Estado actual de la aprobación */
  estado: EstadoAprobacion
  /** Tamaño del badge */
  size?: 'sm' | 'md'
  /** Clase CSS adicional */
  className?: string
}

export function EstadoAprobacionBadge({
  estado,
  size = 'md',
  className = ''
}: EstadoAprobacionBadgeProps) {
  // Configuración por estado
  const config = {
    [ESTADOS_APROBACION.BORRADOR]: {
      label: 'Borrador',
      className: 'bg-gray-100 text-gray-700 border-gray-300 hover:bg-gray-200',
      icon: Clock,
      iconColor: 'text-gray-600'
    },
    [ESTADOS_APROBACION.APROBADO]: {
      label: 'Aprobado',
      className: 'bg-green-100 text-green-700 border-green-300 hover:bg-green-200',
      icon: CheckCircle2,
      iconColor: 'text-green-600'
    }
  }[estado]

  const Icon = config.icon

  // Clases por tamaño
  const sizeClasses = {
    sm: 'text-xs px-2 py-0.5',
    md: 'text-sm px-3 py-1'
  }[size]

  // Clases de icono por tamaño
  const iconSizeClasses = {
    sm: 'h-3 w-3',
    md: 'h-4 w-4'
  }[size]

  return (
    <Badge
      variant="outline"
      className={`
        ${config.className}
        ${sizeClasses}
        ${className}
        inline-flex items-center gap-1.5 font-medium transition-colors
      `}
    >
      <Icon className={`${iconSizeClasses} ${config.iconColor}`} />
      <span>{config.label}</span>
    </Badge>
  )
}
