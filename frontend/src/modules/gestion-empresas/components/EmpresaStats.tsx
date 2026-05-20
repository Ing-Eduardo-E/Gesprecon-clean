/**
 * EmpresaStats.tsx
 * Sistema GESPRECON - Clean Architecture
 *
 * Componente para visualizar estadísticas de empresa
 *
 * Principios aplicados:
 * - Single Responsibility: Solo muestra estadísticas
 * - Composition: Usa useEmpresaStats hook
 * - Separation of Concerns: UI separada de lógica
 *
 * Responsabilidades:
 * - Mostrar métricas de la empresa
 * - Visualizar estadísticas en cards
 * - Manejar estados de carga y error
 */

import {
  Users,
  AlertCircle
} from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { useEmpresaStats } from '../hooks/useEmpresaStats'

// ============================================================================
// TYPES
// ============================================================================

interface EmpresaStatsProps {
  /**
   * Mostrar versión compacta (opcional)
   */
  compact?: boolean
}

interface StatCardProps {
  /**
   * Icono a mostrar
   */
  icon: React.ReactNode

  /**
   * Título de la métrica
   */
  title: string

  /**
   * Valor de la métrica
   */
  value: string | number

  /**
   * Descripción adicional (opcional)
   */
  description?: string

  /**
   * Color del icono
   */
  iconColor?: string
}

// ============================================================================
// SUB-COMPONENTES
// ============================================================================

/**
 * Card individual de estadística
 */
function StatCard({
  icon,
  title,
  value,
  description,
  iconColor = 'text-gesprecon-primary-500'
}: StatCardProps) {
  return (
    <div className="bg-white border border-gesprecon-neutral-200 rounded-lg p-4 hover:shadow-md transition-shadow">
      <div className="flex items-start gap-3">
        <div className={`p-2 bg-gesprecon-neutral-100 rounded-lg ${iconColor}`}>
          {icon}
        </div>
        <div className="flex-1">
          <p className="text-xs text-gesprecon-neutral-500 uppercase tracking-wide">
            {title}
          </p>
          <p className="text-2xl font-bold text-gesprecon-neutral-900 mt-1">
            {value}
          </p>
          {description && (
            <p className="text-sm text-gesprecon-neutral-600 mt-1">{description}</p>
          )}
        </div>
      </div>
    </div>
  )
}

// ============================================================================
// COMPONENTE PRINCIPAL
// ============================================================================

export function EmpresaStats({ compact = false }: EmpresaStatsProps) {
  const { stats, loading, error, refetch } = useEmpresaStats()

  // ---------------------------------------------------------------------------
  // Estados de carga y error
  // ---------------------------------------------------------------------------

  if (loading) {
    return (
      <div className="space-y-3">
        {[1, 2, 3, 4].map(i => (
          <div
            key={i}
            className="h-24 bg-gesprecon-neutral-100 rounded-lg animate-pulse"
          />
        ))}
      </div>
    )
  }

  if (error) {
    return (
      <Alert className="bg-red-50 border-red-200">
        <AlertCircle className="w-4 h-4 text-red-600" />
        <AlertDescription className="text-red-800">
          {error}
          <Button
            variant="link"
            size="sm"
            onClick={() => void refetch()}
            className="ml-2 text-red-800 underline"
          >
            Reintentar
          </Button>
        </AlertDescription>
      </Alert>
    )
  }

  if (!stats) {
    return (
      <Alert className="bg-yellow-50 border-yellow-200">
        <AlertCircle className="w-4 h-4 text-yellow-600" />
        <AlertDescription className="text-yellow-800">
          No hay estadísticas disponibles
        </AlertDescription>
      </Alert>
    )
  }

  // ---------------------------------------------------------------------------
  // Render estadísticas
  // ---------------------------------------------------------------------------

  const statsData = [
    {
      icon: <Users className="w-5 h-5" />,
      title: 'Usuarios Totales',
      value: stats.total_usuarios || 0,
      description: 'Usuarios registrados',
      iconColor: 'text-blue-500'
    },
    {
      icon: <Users className="w-5 h-5" />,
      title: 'Usuarios Activos',
      value: stats.usuarios_activos || 0,
      description: 'Usuarios activos en el sistema',
      iconColor: 'text-green-500'
    },
    {
      icon: <Users className="w-5 h-5" />,
      title: 'Usuarios Inactivos',
      value: stats.usuarios_inactivos || 0,
      description: 'Usuarios inactivos',
      iconColor: 'text-gray-500'
    },
    {
      icon: <AlertCircle className="w-5 h-5" />,
      title: 'Usuarios Pendientes',
      value: stats.usuarios_pendientes || 0,
      description: 'Pendientes de aprobación',
      iconColor: 'text-yellow-500'
    }
  ]

  // Versión compacta: solo primeros 2 stats
  const displayStats = compact ? statsData.slice(0, 2) : statsData

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-gesprecon-neutral-900">
          Estadísticas de la Empresa
        </h3>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => void refetch()}
          className="text-gesprecon-primary-600 hover:text-gesprecon-primary-700"
        >
          Actualizar
        </Button>
      </div>

      {/* Stats Grid */}
      <div className={`grid gap-4 ${compact ? 'grid-cols-1' : 'grid-cols-1 md:grid-cols-2 lg:grid-cols-3'}`}>
        {displayStats.map((stat, index) => (
          <StatCard key={index} {...stat} />
        ))}
      </div>

      {/* Footer info */}
      {stats.ultimo_acceso && (
        <p className="text-xs text-gesprecon-neutral-500 text-center">
          Último acceso:{' '}
          {new Date(stats.ultimo_acceso).toLocaleString('es-CO')}
        </p>
      )}
      {stats.fecha_registro && !stats.ultimo_acceso && (
        <p className="text-xs text-gesprecon-neutral-500 text-center">
          Registro:{' '}
          {new Date(stats.fecha_registro).toLocaleString('es-CO')}
        </p>
      )}
    </div>
  )
}
