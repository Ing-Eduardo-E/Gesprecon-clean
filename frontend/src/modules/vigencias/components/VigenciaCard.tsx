/**
 * Component: VigenciaCard
 * Sistema GESPRECON - Frontend
 *
 * Tarjeta para mostrar información de una vigencia fiscal
 */

import React from 'react'
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { formatISODate } from '@/utils/dateUtils'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  Calendar,
  Lock,
  Unlock,
  AlertTriangle,
  MoreVertical,
  Eye,
  PlayCircle
} from 'lucide-react'
import type { Vigencia, EstadoVigencia } from '../types/vigencia.types'
import { formatDistanceToNow } from 'date-fns'
import { es } from 'date-fns/locale'

// ============================================================================
// TYPES
// ============================================================================

interface VigenciaCardProps {
  vigencia: Vigencia
  onVer?: (vigencia: Vigencia) => void
  onCerrar?: (vigencia: Vigencia) => void
  onActivar?: (vigencia: Vigencia) => void
}

// ============================================================================
// HELPERS
// ============================================================================

/**
 * Obtener badge según estado
 */
const getEstadoBadge = (estado: EstadoVigencia) => {
  switch (estado) {
    case 'ABIERTA':
      return <Badge variant="default" className="bg-green-200 text-green-900 border-green-300 dark:bg-green-900/40 dark:text-green-300 dark:border-green-700">Activa</Badge>
    case 'CERRADA':
      return <Badge variant="secondary">Cerrada</Badge>
    case 'FUTURA':
      return <Badge variant="outline">Futura</Badge>
    default:
      return null
  }
}

/**
 * Obtener icono según estado
 */
const getEstadoIcon = (estado: EstadoVigencia) => {
  switch (estado) {
    case 'ABIERTA':
      return <Unlock className="h-5 w-5 text-green-600" />
    case 'CERRADA':
      return <Lock className="h-5 w-5 text-gray-600" />
    case 'FUTURA':
      return <Calendar className="h-5 w-5 text-blue-600" />
    default:
      return null
  }
}

/**
 * Formatear fecha relativa
 */
const formatFechaRelativa = (fecha: string | null): string => {
  if (!fecha) return '-'

  try {
    return formatDistanceToNow(new Date(fecha), {
      addSuffix: true,
      locale: es
    })
  } catch {
    return '-'
  }
}

// ============================================================================
// COMPONENT
// ============================================================================

export const VigenciaCard: React.FC<VigenciaCardProps> = ({
  vigencia,
  onVer,
  onCerrar,
  onActivar
}) => {
  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            {getEstadoIcon(vigencia.estado)}
            <div>
              <CardTitle className="text-xl">
                Vigencia {vigencia.anio}
              </CardTitle>
              <p className="text-sm text-muted-foreground mt-1">
                {vigencia.tipo_periodo === 'TRIMESTRAL' ? 'Trimestral (4 periodos)' : 'Semestral (2 periodos)'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {getEstadoBadge(vigencia.estado)}
            {vigencia.es_actual && (
              <Badge variant="default">Actual</Badge>
            )}
          </div>
        </div>
      </CardHeader>

      <CardContent>
        <div className="space-y-3">
          {/* Fechas */}
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <p className="text-muted-foreground">Fecha apertura:</p>
              <p className="font-medium">
                {vigencia.fecha_apertura
                  ? formatISODate(vigencia.fecha_apertura)
                  : '-'
                }
              </p>
            </div>
            <div>
              <p className="text-muted-foreground">Fecha cierre:</p>
              <p className="font-medium">
                {vigencia.fecha_cierre
                  ? formatISODate(vigencia.fecha_cierre)
                  : '-'
                }
              </p>
            </div>
          </div>

          {/* Rezago presupuestal */}
          {vigencia.tiene_rezago && (
            <div className="border border-amber-200 dark:border-amber-800 rounded-lg p-3 bg-amber-50 dark:bg-amber-950/20">
              <div className="flex items-start gap-2">
                <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
                <div className="space-y-1">
                  <p className="text-sm font-medium text-amber-900 dark:text-amber-100">
                    Tiene rezago presupuestal
                  </p>
                  <div className="flex gap-2 text-xs">
                    {vigencia.tiene_reservas && (
                      <Badge variant="default" className="text-xs bg-yellow-100 text-yellow-900 border-yellow-300 dark:bg-yellow-900/30 dark:text-yellow-300 dark:border-yellow-700">RP</Badge>
                    )}
                    {vigencia.tiene_cuentas_pagar && (
                      <Badge variant="default" className="text-xs bg-yellow-100 text-yellow-900 border-yellow-300 dark:bg-yellow-900/30 dark:text-yellow-300 dark:border-yellow-700">CPP</Badge>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Notas de cierre */}
          {vigencia.notas_cierre && (
            <div className="border rounded-lg p-3 bg-muted/50">
              <p className="text-xs text-muted-foreground mb-1">Notas de cierre:</p>
              <p className="text-sm line-clamp-2">{vigencia.notas_cierre}</p>
            </div>
          )}

          {/* Última actualización */}
          <p className="text-xs text-muted-foreground">
            Última actualización: {formatFechaRelativa(vigencia.updated_at)}
          </p>
        </div>
      </CardContent>

      <CardFooter className="flex items-center justify-between border-t pt-4">
        <Button
          variant="outline"
          size="sm"
          onClick={() => onVer?.(vigencia)}
        >
          <Eye className="h-4 w-4 mr-2" />
          Ver detalles
        </Button>

        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="sm">
              <MoreVertical className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            {vigencia.estado === 'ABIERTA' && (
              <DropdownMenuItem onClick={() => onCerrar?.(vigencia)}>
                <Lock className="h-4 w-4 mr-2" />
                Cerrar vigencia
              </DropdownMenuItem>
            )}
            {vigencia.estado === 'FUTURA' && (
              <DropdownMenuItem onClick={() => onActivar?.(vigencia)}>
                <PlayCircle className="h-4 w-4 mr-2" />
                Activar vigencia
              </DropdownMenuItem>
            )}
            <DropdownMenuItem onClick={() => onVer?.(vigencia)}>
              <Eye className="h-4 w-4 mr-2" />
              Ver detalles
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </CardFooter>
    </Card>
  )
}
