/**
 * LicenciaBadge.tsx
 * Sistema GESPRECON - SuperAdmin
 *
 * Badge para mostrar estado de licencia de empresa
 *
 * Responsabilidades:
 * - Mostrar estado visual color-coded
 * - Mostrar días restantes o estado
 * - Colores semánticos por estado
 */

import { Badge } from '@/components/ui/badge'
import { Shield, AlertTriangle, XCircle, Clock } from 'lucide-react'

// ============================================================================
// TYPES
// ============================================================================

type EstadoLicencia = 'VIGENTE' | 'POR_VENCER' | 'CRITICA' | 'VENCIDA'

interface LicenciaBadgeProps {
  /**
   * Estado de la licencia
   */
  estado: EstadoLicencia

  /**
   * Días restantes de licencia
   */
  diasRestantes: number

  /**
   * Si la licencia está vigente
   */
  vigente: boolean

  /**
   * Tamaño del badge (opcional)
   */
  size?: 'sm' | 'md' | 'lg'

  /**
   * Mostrar ícono (opcional, default: true)
   */
  showIcon?: boolean
}

// ============================================================================
// CONFIGURACIÓN DE ESTILOS POR ESTADO
// ============================================================================

const estadoConfig = {
  VIGENTE: {
    icon: Shield,
    bgColor: 'bg-green-100',
    textColor: 'text-green-800',
    borderColor: 'border-green-300',
    iconColor: 'text-green-600'
  },
  POR_VENCER: {
    icon: Clock,
    bgColor: 'bg-yellow-100',
    textColor: 'text-yellow-800',
    borderColor: 'border-yellow-300',
    iconColor: 'text-yellow-600'
  },
  CRITICA: {
    icon: AlertTriangle,
    bgColor: 'bg-orange-100',
    textColor: 'text-orange-800',
    borderColor: 'border-orange-300',
    iconColor: 'text-orange-600'
  },
  VENCIDA: {
    icon: XCircle,
    bgColor: 'bg-red-100',
    textColor: 'text-red-800',
    borderColor: 'border-red-300',
    iconColor: 'text-red-600'
  }
} as const

const sizeConfig = {
  sm: {
    badge: 'px-2 py-0.5 text-xs',
    icon: 'h-3 w-3'
  },
  md: {
    badge: 'px-2.5 py-1 text-sm',
    icon: 'h-4 w-4'
  },
  lg: {
    badge: 'px-3 py-1.5 text-base',
    icon: 'h-5 w-5'
  }
} as const

// ============================================================================
// COMPONENTE
// ============================================================================

export function LicenciaBadge({
  estado,
  diasRestantes,
  vigente,
  size = 'md',
  showIcon = true
}: LicenciaBadgeProps) {
  const config = estadoConfig[estado]
  const sizeStyle = sizeConfig[size]
  const Icon = config.icon

  // Determinar texto a mostrar
  const getText = (): string => {
    if (!vigente) {
      return 'Vencida'
    }

    if (estado === 'VIGENTE') {
      return `Vigente (${diasRestantes}d)`
    }

    if (estado === 'POR_VENCER') {
      return `Vence en ${diasRestantes}d`
    }

    if (estado === 'CRITICA') {
      return `¡${diasRestantes}d restantes!`
    }

    return 'Vencida'
  }

  return (
    <Badge
      className={`
        inline-flex items-center gap-1.5 font-medium border
        ${config.bgColor}
        ${config.textColor}
        ${config.borderColor}
        ${sizeStyle.badge}
      `}
    >
      {showIcon && <Icon className={`${sizeStyle.icon} ${config.iconColor}`} />}
      <span>{getText()}</span>
    </Badge>
  )
}

/**
 * Componente simplificado para solo mostrar estado
 */
export function LicenciaEstadoBadge({ estado }: { estado: EstadoLicencia }) {
  const config = estadoConfig[estado]

  const estadoLabels = {
    VIGENTE: 'Vigente',
    POR_VENCER: 'Por Vencer',
    CRITICA: 'Crítica',
    VENCIDA: 'Vencida'
  }

  return (
    <Badge
      className={`
        inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium border
        ${config.bgColor}
        ${config.textColor}
        ${config.borderColor}
      `}
    >
      {estadoLabels[estado]}
    </Badge>
  )
}
