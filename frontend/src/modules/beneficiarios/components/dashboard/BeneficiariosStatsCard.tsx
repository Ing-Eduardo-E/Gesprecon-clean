/**
 * BeneficiariosStatsCard
 * Tarjeta de estadísticas por tipo de beneficiario
 */

import { memo } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { cn } from '@/lib/utils'
import { getTipoBeneficiarioColors } from '../../styles/beneficiarios-classes'
import { TipoBeneficiario } from '../../types/beneficiarios.types'

// Iconos por tipo
import {
  UserCheck,
  Briefcase,
  ShoppingBag,
  Building,
  Heart,
  Users as UsersIcon,
} from 'lucide-react'

const ICONOS_POR_TIPO: Record<string, React.ElementType> = {
  [TipoBeneficiario.EMPLEADO]: UserCheck,
  empleados: UserCheck,
  [TipoBeneficiario.CONTRATISTA]: Briefcase,
  contratistas: Briefcase,
  [TipoBeneficiario.PROVEEDOR]: ShoppingBag,
  proveedores: ShoppingBag,
  [TipoBeneficiario.ENTIDAD_PUBLICA]: Building,
  entidades: Building,
  [TipoBeneficiario.PENSIONADO]: Heart,
  pensionados: Heart,
  otros: UsersIcon,
}

const ETIQUETAS_POR_TIPO: Record<string, string> = {
  [TipoBeneficiario.EMPLEADO]: 'Empleados',
  empleados: 'Empleados',
  [TipoBeneficiario.CONTRATISTA]: 'Contratistas',
  contratistas: 'Contratistas',
  [TipoBeneficiario.PROVEEDOR]: 'Proveedores',
  proveedores: 'Proveedores',
  [TipoBeneficiario.ENTIDAD_PUBLICA]: 'Entidades',
  entidades: 'Entidades',
  [TipoBeneficiario.PENSIONADO]: 'Pensionados',
  pensionados: 'Pensionados',
  otros: 'Otros',
}

export interface StatsCardProps {
  tipo: string
  /** Conteo total del tipo */
  conteo: number
  /** Total de todos los tipos (para calcular porcentaje) */
  total: number
  activos?: number
  inactivos?: number
  onClick?: () => void
  showIcon?: boolean
  showPercentage?: boolean
}

/**
 * Tarjeta de estadísticas por tipo de beneficiario
 */
export const BeneficiariosStatsCard = memo(function BeneficiariosStatsCard({
  tipo,
  conteo,
  total,
  activos,
  inactivos,
  onClick,
  showIcon = true,
  showPercentage = false,
}: StatsCardProps) {
  const colors = getTipoBeneficiarioColors(tipo)
  const percentage = total > 0 ? Math.round((conteo / total) * 100) : 0
  const Icono = ICONOS_POR_TIPO[tipo] || UsersIcon
  const etiqueta = ETIQUETAS_POR_TIPO[tipo] || tipo
  const efectivosActivos = activos ?? conteo
  const efectivosInactivos = inactivos ?? 0

  return (
    <Card
      onClick={onClick}
      className={cn(
        'benef-card',
        onClick && 'cursor-pointer hover:-translate-y-0.5 hover:shadow-md transition-all'
      )}
    >
      <CardContent className="p-4">
        <div className="flex items-center gap-3">
          {/* Icono */}
          {showIcon && (
            <div
              className="p-2 rounded-lg"
              style={{ backgroundColor: `${colors?.light ?? '#f3f4f6'}` }}
            >
              <Icono
                className="h-5 w-5"
                style={{ color: colors?.main ?? '#6b7280' }}
              />
            </div>
          )}

          {/* Información */}
          <div className="flex-1 min-w-0">
            <h3 className="text-sm font-semibold text-benef-text">
              {etiqueta}
            </h3>
            <div className="flex items-baseline gap-2">
              <p className="text-lg font-bold text-benef-text">{conteo}</p>
              {total > 0 && (
                <span className="text-xs text-benef-text-muted">
                  {percentage}%
                </span>
              )}
            </div>

            {showPercentage && conteo > 0 && (
              <div className="mt-2">
                <div className="h-1.5 bg-benef-border/30 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{
                      width: `${percentage}%`,
                      backgroundColor: colors?.main ?? '#6b7280'
                    }}
                  />
                </div>
                {efectivosInactivos > 0 && (
                  <p className="mt-1 text-xs text-benef-text-muted">
                    {efectivosInactivos} inactivos
                  </p>
                )}
              </div>
            )}
          </div>

          {/* Flecha */}
          {onClick && (
            <svg
              className="h-4 w-4 text-benef-text-muted"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth="2"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M9 5l7 7-7 7"
              />
            </svg>
          )}
        </div>
      </CardContent>
    </Card>
  )
})

BeneficiariosStatsCard.displayName = 'BeneficiariosStatsCard'
