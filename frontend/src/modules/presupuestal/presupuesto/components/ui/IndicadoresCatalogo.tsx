/**
 * Componente para mostrar indicadores visuales del estado de búsqueda en catálogos
 * Incluye spinner de carga, checkmark de éxito y warning de código no encontrado
 */

import { LoadingSpinner } from '@/components/ui/loading-spinner'
import { CheckCircle, AlertTriangle } from 'lucide-react'

interface IndicadoresCatalogoProps {
  buscandoCatalogo: boolean
  catalogoEncontrado: { encontrado?: boolean; success?: boolean } | null
}

export default function IndicadoresCatalogo({
  buscandoCatalogo,
  catalogoEncontrado
}: IndicadoresCatalogoProps) {
  if (buscandoCatalogo) {
    return (
      <div className="flex items-center gap-0.5">
        <LoadingSpinner size="sm" className="w-3 h-3" />
        <span className="text-xs text-blue-600">...</span>
      </div>
    )
  }

  if (catalogoEncontrado?.encontrado) {
    return (
      <div className="flex items-center gap-0.5" title="Código encontrado en catálogo oficial - Auto-llenado activado">
        <CheckCircle className="w-3 h-3 text-green-600" />
        <span className="text-xs text-green-600 font-medium">✓</span>
      </div>
    )
  }

  if (catalogoEncontrado?.success && !catalogoEncontrado?.encontrado) {
    return (
      <div className="flex items-center gap-0.5" title="Código no existe en catálogo - Se creará como personalizado">
        <AlertTriangle className="w-3 h-3 text-orange-600" />
        <span className="text-xs text-orange-600 font-medium">!</span>
      </div>
    )
  }

  return null
}