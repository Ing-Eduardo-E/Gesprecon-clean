/**
 * BeneficiariosActivityTimeline
 * Timeline de actividad reciente del módulo de Beneficiarios
 */

import { memo } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

export interface Actividad {
  id: string
  tipo: 'creado' | 'modificado' | 'activado' | 'inactivado' | 'bloqueado'
  titulo: string
  descripcion: string
  timestamp: Date
  timestampRelativo: string
  beneficiario?: {
    primer_nombre?: string | null
    primer_apellido?: string | null
    nombre_completo?: string | null
    razon_social?: string | null
    tipo_beneficiario: string
    [key: string]: unknown
  }
}

export interface BeneficiariosActivityTimelineProps {
  actividades?: Actividad[]
  title?: string
  maxItems?: number
}

/**
 * Configuración de colores por tipo de actividad
 */
const ACTIVIDAD_COLORS = {
  creado: {
    bg: 'bg-emerald-100 dark:bg-emerald-950/30',
    text: 'text-emerald-700 dark:text-emerald-400',
    border: 'border-emerald-200 dark:border-emerald-800/50',
    icon: 'bg-emerald-500',
    iconText: 'text-white',
  },
  modificado: {
    bg: 'bg-blue-100 dark:bg-blue-950/30',
    text: 'text-blue-700 dark:text-blue-400',
    border: 'border-blue-200 dark:border-blue-800/50',
    icon: 'bg-blue-500',
    iconText: 'text-white',
  },
  activado: {
    bg: 'bg-green-100 dark:bg-green-950/30',
    text: 'text-green-700 dark:text-green-400',
    border: 'border-green-200 dark:border-green-800/50',
    icon: 'bg-green-500',
    iconText: 'text-white',
  },
  inactivado: {
    bg: 'bg-slate-100 dark:bg-slate-900/30',
    text: 'text-slate-700 dark:text-slate-300',
    border: 'border-slate-200 dark:border-slate-700/50',
    icon: 'bg-slate-500',
    iconText: 'text-white',
  },
  bloqueado: {
    bg: 'bg-red-100 dark:bg-red-950/30',
    text: 'text-red-700 dark:text-red-400',
    border: 'border-red-200 dark:border-red-700/50',
    icon: 'bg-red-500',
    iconText: 'text-white',
  },
} as const

/**
 * Iconos por tipo de actividad
 */
import {
  UserPlus,
  Edit2,
  CheckCircle,
  XCircle,
  ShieldAlert,
  Clock,
} from 'lucide-react'

const ICONOS_POR_TIPO: Record<Actividad['tipo'], React.ElementType> = {
  creado: UserPlus,
  modificado: Edit2,
  activado: CheckCircle,
  inactivado: XCircle,
  bloqueado: ShieldAlert,
}

/**
 * Componente de timeline de actividad
 */
export const BeneficiariosActivityTimeline = memo(function BeneficiariosActivityTimeline({
  actividades = [],
  title = 'Actividad Reciente',
  maxItems = 10,
}: BeneficiariosActivityTimelineProps) {
  const hayActividades = actividades.length > 0

  return (
    <Card className="benef-card">
      <CardContent className="p-6">
        {/* Header */}
        <div className="flex items-center justify-between mb-6 border-b border-benef-border-subtle/50 pb-4">
          <div className="flex items-center gap-3">
            <h3 className="text-xl font-bold tracking-tight text-benef-text flex items-center gap-2">
              <Clock className="h-5 w-5 text-benef-accent-orange" />
              {title}
            </h3>
          </div>
          {hayActividades && (
            <span className="text-sm font-semibold px-3 py-1 bg-benef-accent-orange/10 text-benef-accent-orange rounded-full">
              {actividades.length} eventos
            </span>
          )}
        </div>

        {/* Lista de actividades */}
        {!hayActividades ? (
          <div className="flex flex-col items-center justify-center py-12 text-benef-text-muted">
            <Clock className="h-8 w-8 mb-2 opacity-50" />
            <p className="text-sm">No hay actividad reciente</p>
          </div>
        ) : (
          <ScrollArea className="h-[400px]">
            <div className="relative">
              {/* Línea vertical */}
              <div className="absolute left-[19px] top-0 bottom-0 w-px bg-benef-border" />

              {/* Items */}
              <div className="space-y-4">
                {actividades.slice(0, maxItems).map((actividad) => {
                  const colors = ACTIVIDAD_COLORS[actividad.tipo]
                  const Icono = ICONOS_POR_TIPO[actividad.tipo]

                  return (
                    <div
                      key={actividad.id}
                      className="relative pl-12 group"
                    >
                      {/* Punto en la línea */}
                      <div
                        className={cn(
                          'absolute left-[19px] top-1/2 h-3 w-3 rounded-full -translate-x-1/2 border-2',
                          colors.icon,
                          'group-hover:scale-125 transition-transform duration-200'
                        )}
                      />

                      {/* Icono */}
                      <div
                        className={cn(
                          'relative z-10 flex h-8 w-8 items-center justify-center rounded-full border-2',
                          colors.icon,
                          colors.border
                        )}
                      >
                        <Icono className={cn('h-4 w-4', colors.iconText)} />
                      </div>

                      {/* Contenido */}
                      <div className="ml-4 flex-1 min-w-0 pb-4 group-last:pb-0">
                        <div className="flex items-start justify-between gap-2 mb-1">
                          <h4 className={cn('text-sm font-semibold', colors.text)}>
                            {actividad.titulo}
                          </h4>
                          <span className={cn('text-xs', 'text-benef-text-muted')}>
                            {actividad.timestampRelativo}
                          </span>
                        </div>
                        <p className="text-sm text-benef-text-secondary">
                          {actividad.descripcion}
                        </p>

                        {/* Detalles del beneficiario si existe */}
                        {actividad.beneficiario && (
                          <div className="flex items-center gap-2 text-xs text-benef-text-muted">
                            <span>
                              {actividad.beneficiario.primer_nombre}{' '}
                              {actividad.beneficiario.primer_apellido}
                            </span>
                            <Badge
                              variant="outline"
                              className="text-[10px] px-1.5 py-0"
                            >
                              {actividad.beneficiario.tipo_beneficiario}
                            </Badge>
                          </div>
                        )}
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          </ScrollArea>
        )}
      </CardContent>
    </Card>
  )
})

BeneficiariosActivityTimeline.displayName = 'BeneficiariosActivityTimeline'
