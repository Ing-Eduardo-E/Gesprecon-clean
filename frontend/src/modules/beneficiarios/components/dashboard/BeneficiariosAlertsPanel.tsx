/**
 * BeneficiariosAlertsPanel
 * Panel de alertas y notificaciones del dashboard
 */

import { memo } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

export type TipoAlerta = 'vencidos' | 'sin-documentos' | 'bloqueados' | 'pendientes' | 'faltan-datos'

export interface Alerta {
  id: string
  tipo: TipoAlerta
  titulo: string
  descripcion: string
  accion?: {
    label: string
    onClick: () => void
  }
}

export interface BeneficiariosAlertsPanelProps {
  alertas?: Alerta[]
  title?: string
  onVerTodas?: () => void
}

// Configuración de colores y estilos por tipo de alerta
const ALERTA_CONFIG: Record<TipoAlerta, { bgColor: string; textColor: string; borderColor: string; iconColor: string }> = {
  vencidos: {
    bgColor: 'bg-red-50 dark:bg-red-950/30',
    textColor: 'text-red-700 dark:text-red-400',
    borderColor: 'border-red-200 dark:border-red-700/50',
    iconColor: 'text-red-500 dark:text-red-400',
  },
  'sin-documentos': {
    bgColor: 'bg-amber-50 dark:bg-amber-950/30',
    textColor: 'text-amber-700 dark:text-amber-400',
    borderColor: 'border-amber-200 dark:border-amber-700/50',
    iconColor: 'text-amber-500 dark:text-amber-400',
  },
  bloqueados: {
    bgColor: 'bg-slate-100 dark:bg-slate-900/30',
    textColor: 'text-slate-700 dark:text-slate-300',
    borderColor: 'border-slate-200 dark:border-slate-700/50',
    iconColor: 'text-slate-500 dark:text-slate-400',
  },
  pendientes: {
    bgColor: 'bg-blue-50 dark:bg-blue-950/30',
    textColor: 'text-blue-700 dark:text-blue-400',
    borderColor: 'border-blue-200 dark:border-blue-700/50',
    iconColor: 'text-blue-500 dark:text-blue-400',
  },
  'faltan-datos': {
    bgColor: 'bg-purple-50 dark:bg-purple-950/30',
    textColor: 'text-purple-700 dark:text-purple-400',
    borderColor: 'border-purple-200 dark:border-purple-700/50',
    iconColor: 'text-purple-500 dark:text-purple-400',
  },
}

// Iconos por tipo de alerta
import {
  AlertTriangle,
  FileText,
  Shield,
  Clock,
  AlertCircle,
  ChevronRight,
} from 'lucide-react'

const ICONOS_POR_TIPO: Record<TipoAlerta, React.ElementType> = {
  vencidos: AlertTriangle,
  'sin-documentos': FileText,
  bloqueados: Shield,
  pendientes: Clock,
  'faltan-datos': AlertCircle,
}

/**
 * Componente de panel de alertas
 */
export const BeneficiariosAlertsPanel = memo(function BeneficiariosAlertsPanel({
  alertas = [],
  title = 'Atención Requerida',
  onVerTodas,
}: BeneficiariosAlertsPanelProps) {
  const hayAlertas = alertas.length > 0

  return (
    <Card className="benef-card">
      <CardContent className="p-6">
        {/* Header */}
        <div className="flex items-center justify-between mb-6 border-b border-benef-border-subtle/50 pb-4">
          <div className="flex items-center gap-3">
            <h3 className="text-xl font-bold tracking-tight text-benef-text flex items-center gap-2">
              <AlertCircle className="h-5 w-5 text-benef-accent-orange" />
              {title}
            </h3>
          </div>
          {hayAlertas && alertas.length > 3 && (
            <Button variant="ghost" size="sm" onClick={onVerTodas}>
              Ver todas
              <ChevronRight className="h-4 w-4 ml-1" />
            </Button>
          )}
        </div>

        {/* Lista de alertas */}
        {!hayAlertas ? (
          <div className="text-center py-8 text-benef-text-muted">
            <AlertCircle className="mx-auto h-8 w-8 mb-3 opacity-50" />
            <p className="text-sm">No hay alertas pendientes</p>
          </div>
        ) : (
          <div className="flex flex-col gap-3">
            {alertas.slice(0, 5).map((alerta) => {
              const config = ALERTA_CONFIG[alerta.tipo]
              const Icono = ICONOS_POR_TIPO[alerta.tipo]

              return (
                <div
                  key={alerta.id}
                  className={cn(
                    'flex items-start gap-3 p-4 rounded-lg border transition-all duration-200 hover:shadow-md',
                    config.bgColor,
                    config.borderColor
                  )}
                >
                  {/* Icono */}
                  <div className={cn('p-2 rounded-full', config.bgColor)}>
                    <Icono className={cn('h-4 w-4', config.iconColor)} />
                  </div>

                  {/* Contenido */}
                  <div className="flex-1 min-w-0">
                    <h4 className={cn('text-sm font-semibold', config.textColor)}>
                      {alerta.titulo}
                    </h4>
                    <p className="text-xs text-benef-text-muted mt-1">
                      {alerta.descripcion}
                    </p>
                  </div>

                  {/* Badge y Acción */}
                  <div className="flex items-center gap-2">
                    <Badge variant="outline" className={cn('text-xs', config.textColor)}>
                      {alerta.tipo.replace('-', ' ').toUpperCase()}
                    </Badge>
                    {alerta.accion && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={alerta.accion.onClick}
                        className="h-8 w-8 p-0"
                      >
                        <ChevronRight className="h-4 w-4" />
                      </Button>
                    )}
                  </div>
                </div>
              )
            })}

            {/* Contador de alertas restantes */}
            {alertas.length > 5 && (
              <div className="text-center py-3">
                <p className="text-sm text-benef-text-muted">
                  +{alertas.length - 5} alertas más
                </p>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
})

BeneficiariosAlertsPanel.displayName = 'BeneficiariosAlertsPanel'
