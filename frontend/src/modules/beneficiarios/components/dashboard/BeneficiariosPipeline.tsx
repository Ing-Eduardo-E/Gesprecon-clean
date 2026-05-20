/**
 * BeneficiariosPipeline
 * Componente de pipeline visualizando el flujo por tipo de beneficiario
 */

import { memo } from 'react'
import type { ElementType } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { cn } from '@/lib/utils'
import { getBeneficiarioMetricCardClasses } from '../../styles/beneficiarios-classes'
// ⚠️ IMPORTANTE: TipoBeneficiario debe importarse como VALOR (no como tipo)
// porque se usa en constantes de runtime (PASOS_DEFAULT)
import { TipoBeneficiario } from '../../types/beneficiarios.types'

// Iconos por tipo
import {
  UserCheck,
  Briefcase,
  ShoppingBag,
  Building,
  Heart,
} from 'lucide-react'

export interface PipelineStep {
  tipo: TipoBeneficiario | 'empleados' | 'contratistas' | 'proveedores' | 'entidades' | 'pensionados' | 'otros'
  icon: ElementType
  label: string
  value: number
  colorClass: string
}

export interface BeneficiariosPipelineProps {
  pasos?: PipelineStep[]
  title?: string
  onClickTipo?: (tipo: string) => void
}

const PASOS_DEFAULT: PipelineStep[] = [
  {
    tipo: TipoBeneficiario.EMPLEADO,
    icon: UserCheck,
    label: 'Empleados',
    value: 0,
    colorClass: 'text-blue-600 dark:text-blue-400',
  },
  {
    tipo: TipoBeneficiario.CONTRATISTA,
    icon: Briefcase,
    label: 'Contratistas',
    value: 0,
    colorClass: 'text-amber-600 dark:text-amber-400',
  },
  {
    tipo: TipoBeneficiario.PROVEEDOR,
    icon: ShoppingBag,
    label: 'Proveedores',
    value: 0,
    colorClass: 'text-emerald-600 dark:text-emerald-400',
  },
  {
    tipo: TipoBeneficiario.ENTIDAD_PUBLICA,
    icon: Building,
    label: 'Entidades',
    value: 0,
    colorClass: 'text-violet-600 dark:text-violet-400',
  },
  {
    tipo: TipoBeneficiario.PENSIONADO,
    icon: Heart,
    label: 'Pensionados',
    value: 0,
    colorClass: 'text-rose-600 dark:text-rose-400',
  },
]

/**
 * Componente de pipeline de tipos de beneficiarios
 */
export const BeneficiariosPipeline = memo(function BeneficiariosPipeline({
  pasos = PASOS_DEFAULT,
  title = 'Distribución por Tipo',
  onClickTipo,
}: BeneficiariosPipelineProps) {
  return (
    <Card className="benef-card">
      <CardContent className="p-6">
        {/* Header */}
        <div className="flex items-center justify-between mb-6 border-b border-benef-border-subtle/50 pb-4">
          <div className="flex items-center gap-3">
            <h3 className="text-xl font-bold tracking-tight text-benef-text">{title}</h3>
          </div>
          <span className="text-sm font-semibold px-3 py-1 bg-benef-accent-orange/10 text-benef-accent-orange rounded-full">
            {pasos.reduce((sum, p) => sum + p.value, 0)} Total
          </span>
        </div>

        {/* Pipeline Horizontal - Desktop */}
        <div className="hidden lg:flex flex-wrap items-center justify-between gap-2">
          {pasos.map((paso) => {
            const tipoClasses = getBeneficiarioMetricCardClasses(
              paso.tipo as keyof typeof getBeneficiarioMetricCardClasses
            )

            return (
              <button
                key={paso.tipo}
                onClick={() => onClickTipo?.(paso.tipo)}
                className={cn(
                  'flex-1 min-w-[140px] flex flex-col items-center gap-3 p-4 rounded-lg border-2 transition-all duration-200',
                  tipoClasses.card,
                  'hover:scale-105 hover:shadow-md'
                )}
              >
                {/* Icono en círculo */}
                <div className={cn('p-2 rounded-full', tipoClasses.bgIcon)}>
                  <paso.icon className={cn('h-5 w-5', tipoClasses.icon)} />
                </div>

                {/* Valor */}
                <span className={cn('pres-value-md', tipoClasses.text)}>
                  {paso.value}
                </span>

                {/* Etiqueta */}
                <span className="pres-subtitle text-benef-text-secondary">
                  {paso.label}
                </span>
              </button>
            )
          })}
        </div>

        {/* Pipeline Vertical - Mobile */}
        <div className="lg:hidden flex flex-col gap-2">
          {pasos.map((paso) => {
            const tipoClasses = getBeneficiarioMetricCardClasses(
              paso.tipo as keyof typeof getBeneficiarioMetricCardClasses
            )

            return (
              <button
                key={paso.tipo}
                onClick={() => onClickTipo?.(paso.tipo)}
                className={cn(
                  'flex items-center gap-3 p-3 rounded-lg border-2 transition-all duration-200',
                  tipoClasses.card,
                  'hover:scale-105 hover:shadow-md'
                )}
              >
                <div className={cn('p-2 rounded-full', tipoClasses.bgIcon)}>
                  <paso.icon className={cn('h-5 w-5', tipoClasses.icon)} />
                </div>
                <div className="flex-1">
                  <span className={cn('pres-value-md', tipoClasses.text)}>
                    {paso.value}
                  </span>
                  <span className="pres-subtitle text-benef-text-secondary block">
                    {paso.label}
                  </span>
                </div>
              </button>
            )
          })}
        </div>
      </CardContent>
    </Card>
  )
})

BeneficiariosPipeline.displayName = 'BeneficiariosPipeline'
