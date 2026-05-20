/**
 * Component: BannerVigenciaActual
 * Sistema GESPRECON - Frontend
 *
 * Banner sticky persistente que muestra el contexto de vigencia actual
 * Siempre visible para prevenir errores de contexto
 */

import React from 'react'
import { Calendar, Info, Lock, Pencil } from 'lucide-react'
import { useVigencia } from '../hooks/useVigencia'
import { useVigenciaPermission } from '../hooks/useVigenciaPermission'
import { Badge } from '@/components/ui/badge'
import type { EstadoVigencia } from '../types/vigencia.types'

// ============================================================================
// HELPERS
// ============================================================================

/**
 * Obtener configuración de color según estado
 */
const getEstadoConfig = (estado: EstadoVigencia) => {
  switch (estado) {
    case 'ABIERTA':
      return {
        bg: 'bg-green-100 dark:bg-green-950/30',
        border: 'border-green-300 dark:border-green-700',
        text: 'text-green-900 dark:text-green-100',
        icon: Pencil,
        iconColor: 'text-green-700 dark:text-green-300'
      }
    case 'FUTURA':
      return {
        bg: 'bg-blue-100 dark:bg-blue-950/30',
        border: 'border-blue-300 dark:border-blue-700',
        text: 'text-blue-900 dark:text-blue-100',
        icon: Calendar,
        iconColor: 'text-blue-700 dark:text-blue-300'
      }
    case 'CERRADA':
      return {
        bg: 'bg-gray-100 dark:bg-gray-900/30',
        border: 'border-gray-300 dark:border-gray-700',
        text: 'text-gray-900 dark:text-gray-100',
        icon: Lock,
        iconColor: 'text-gray-700 dark:text-gray-300'
      }
    default:
      return {
        bg: 'bg-gray-100',
        border: 'border-gray-300',
        text: 'text-gray-900',
        icon: Info,
        iconColor: 'text-gray-700'
      }
  }
}

/**
 * Obtener texto de modo según estado
 */
const getModoTexto = (estado: EstadoVigencia): string => {
  switch (estado) {
    case 'ABIERTA':
      return 'Modo Operación'
    case 'FUTURA':
      return 'Modo Planificación'
    case 'CERRADA':
      return 'Modo Consulta'
    default:
      return 'Modo Desconocido'
  }
}

/**
 * Obtener descripción del modo
 */
const getModoDescripcion = (estado: EstadoVigencia): string => {
  switch (estado) {
    case 'ABIERTA':
      return 'Puedes crear CDPs, RPs, obligaciones y realizar ejecución presupuestal'
    case 'FUTURA':
      return 'Puedes planificar presupuestos futuros. No se pueden hacer ejecuciones reales'
    case 'CERRADA':
      return 'Solo consulta. Esta vigencia está cerrada y no permite modificaciones'
    default:
      return ''
  }
}

// ============================================================================
// COMPONENT
// ============================================================================

export const BannerVigenciaActual: React.FC = () => {
  const { vigenciaActual, loading } = useVigencia()
  const { puedeOperar, puedePlanificar, soloConsulta } = useVigenciaPermission()

  // No mostrar si está cargando o no hay vigencia
  if (loading || !vigenciaActual) {
    return null
  }

  const config = getEstadoConfig(vigenciaActual.estado)
  const Icon = config.icon
  const modoTexto = getModoTexto(vigenciaActual.estado)
  const descripcion = getModoDescripcion(vigenciaActual.estado)

  return (
    <div
      className={`
        sticky top-0 z-30
        border-b ${config.border}
        ${config.bg}
        transition-colors duration-200
      `}
    >
      <div className="container mx-auto px-4 py-2">
        <div className="flex items-center justify-between gap-4 flex-wrap">
          {/* Información principal */}
          <div className="flex items-center gap-3">
            {/* Icono de estado */}
            <div className={`p-2 rounded-md bg-white/50 dark:bg-gray-900/50`}>
              <Icon className={`h-5 w-5 ${config.iconColor}`} />
            </div>

            {/* Texto de vigencia */}
            <div className="flex flex-col">
              <div className="flex items-center gap-2">
                <span className={`text-sm font-semibold ${config.text}`}>
                  Trabajando en: Vigencia {vigenciaActual.anio}
                </span>
                {vigenciaActual.tipo_periodo === 'TRIMESTRAL' && (
                  <Badge variant="outline" className="text-xs">
                    Trimestral
                  </Badge>
                )}
              </div>
              <span className={`text-xs ${config.text} opacity-90`}>
                {descripcion}
              </span>
            </div>
          </div>

          {/* Badges de modo y permisos */}
          <div className="flex items-center gap-2 flex-wrap">
            {/* Badge de modo */}
            <Badge
              variant="default"
              className={
                `font-medium ` +
                (vigenciaActual.estado === 'ABIERTA' ? 'bg-green-200 text-green-900 border-green-300' :
                 vigenciaActual.estado === 'FUTURA' ? 'bg-blue-200 text-blue-900 border-blue-300' :
                 vigenciaActual.estado === 'CERRADA' ? 'bg-gray-200 text-gray-900 border-gray-300' : '')
              }
            >
              {modoTexto}
            </Badge>

            {/* Indicadores de permisos */}
            {puedeOperar && (
              <Badge variant="outline" className="text-xs">
                Ejecución activa
              </Badge>
            )}
            {puedePlanificar && (
              <Badge variant="outline" className="text-xs">
                Planificación
              </Badge>
            )}
            {soloConsulta && (
              <Badge variant="outline" className="text-xs">
                Solo lectura
              </Badge>
            )}

            {/* Indicador de rezago */}
            {vigenciaActual.tiene_rezago && (
              <Badge variant="default" className="text-xs bg-yellow-200 text-yellow-900 border-yellow-300">
                Con rezago presupuestal
              </Badge>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
