/**
 * EstadisticasGlobales.tsx
 * Sistema GESPRECON - SuperAdmin
 *
 * Componente de estadísticas globales del sistema
 *
 * Responsabilidades:
 * - Mostrar métricas del sistema
 * - Cards con información clave
 * - Indicadores de crecimiento
 */

import { useEffect, useState } from 'react'
import { Building2, Users, Activity, TrendingUp } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { superAdminEmpresaService } from '../services/superadminEmpresa.service'
import type { EstadisticasGlobales as EstadisticasType } from '../types/superadmin.types'

// ============================================================================
// SUB-COMPONENTES
// ============================================================================

interface StatCardProps {
  icon: React.ReactNode
  title: string
  value: number
  subtitle?: string
  iconColor?: string
}

function StatCard({ icon, title, value, subtitle, iconColor = 'text-gesprecon-primary-500' }: StatCardProps) {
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
            {(value ?? 0).toLocaleString('es-CO')}
          </p>
          {subtitle && (
            <p className="text-sm text-gesprecon-neutral-600 mt-1">{subtitle}</p>
          )}
        </div>
      </div>
    </div>
  )
}

function StatsSkeleton() {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      {[1, 2, 3, 4].map((i) => (
        <div key={i} className="h-24 bg-gesprecon-neutral-200 rounded-lg animate-pulse" />
      ))}
    </div>
  )
}

// ============================================================================
// COMPONENTE PRINCIPAL
// ============================================================================

export function EstadisticasGlobales() {
  // ---------------------------------------------------------------------------
  // Estado
  // ---------------------------------------------------------------------------

  const [stats, setStats] = useState<EstadisticasType | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // ---------------------------------------------------------------------------
  // Effects
  // ---------------------------------------------------------------------------

  useEffect(() => {
    const loadStats = async () => {
      try {
        const data = await superAdminEmpresaService.getEstadisticasGlobales()
        setStats(data)
      } catch (err) {
        const errorMsg = err instanceof Error ? err.message : 'Error al cargar estadísticas'
        setError(errorMsg)
      } finally {
        setLoading(false)
      }
    }

    loadStats()
  }, [])

  // ---------------------------------------------------------------------------
  // Renders
  // ---------------------------------------------------------------------------

  if (loading) {
    return <StatsSkeleton />
  }

  if (error) {
    return (
      <Alert variant="destructive">
        <AlertDescription>{error}</AlertDescription>
      </Alert>
    )
  }

  if (!stats) return null

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      {/* Total Empresas */}
      <StatCard
        icon={<Building2 className="w-5 h-5" />}
        title="Total Empresas"
        value={stats.total_empresas}
        subtitle={`${stats.empresas_activas ?? 0} activas, ${stats.empresas_inactivas ?? 0} inactivas`}
        iconColor="text-blue-500"
      />

      {/* Total Usuarios */}
      <StatCard
        icon={<Users className="w-5 h-5" />}
        title="Total Usuarios"
        value={stats.total_usuarios}
        subtitle={`${stats.usuarios_activos ?? 0} activos`}
        iconColor="text-green-500"
      />

      {/* Vigencias Activas */}
      <StatCard
        icon={<Activity className="w-5 h-5" />}
        title="Vigencias Activas"
        value={stats.vigencias_activas}
        iconColor="text-purple-500"
      />

      {/* Nuevas Empresas (mes) */}
      <StatCard
        icon={<TrendingUp className="w-5 h-5" />}
        title="Nuevas Este Mes"
        value={stats.nuevas_empresas_mes}
        iconColor="text-orange-500"
      />
    </div>
  )
}
