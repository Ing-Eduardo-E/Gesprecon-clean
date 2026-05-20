import { Shield } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'

interface VigenciaSelectorProps {
  variant?: 'default' | 'compact'
}

export function VigenciaSelector({
  variant = 'default'
}: VigenciaSelectorProps) {
  const {
    vigenciaActual,
    loading: isLoading
  } = useVigenciaContext()

  const vigenciaAnio = vigenciaActual?.anio

  // Variant compacta para el header del dashboard
  if (variant === 'compact') {
    return (
      <div className="flex items-center gap-2 bg-white/10 rounded-lg px-3 py-1.5">
        <Shield className="h-4 w-4 text-white/70" />
        <span className="text-sm text-white/70">Vigencia:</span>
        <span className="font-semibold text-white">
          {isLoading ? '...' : (vigenciaAnio ?? 'No seleccionada')}
        </span>
      </div>
    )
  }

  // Variant default - muestra información detallada sin opción de cambio
  return (
    <div className="flex items-center gap-3 p-3 bg-muted/50 rounded-lg border">
      <div className="flex items-center gap-2">
        <Shield className="h-5 w-5 text-primary" />
        <span className="text-sm font-medium text-muted-foreground">
          Vigencia Fiscal Activa:
        </span>
      </div>

      <div className="flex items-center gap-2">
        <Badge variant="outline" className="font-semibold text-lg px-3 py-1">
          {isLoading ? 'Cargando...' : (vigenciaAnio ?? 'No seleccionada')}
        </Badge>
      </div>
    </div>
  )
}
