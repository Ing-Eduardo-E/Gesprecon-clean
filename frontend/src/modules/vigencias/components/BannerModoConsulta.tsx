/**
 * Component: BannerModoConsulta
 * Sistema GESPRECON - Frontend
 *
 * Banner sticky que se muestra cuando el usuario está consultando
 * una vigencia anterior (modo solo lectura)
 */

import React from 'react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { AlertTriangle, ArrowLeft } from 'lucide-react'
import { useVigencia } from '../hooks/useVigencia'

// ============================================================================
// COMPONENT
// ============================================================================

export const BannerModoConsulta: React.FC = () => {
  const { vigenciaActual, modoConsulta, volverVigenciaActual } = useVigencia()

  // No mostrar banner si no está en modo consulta
  if (!modoConsulta || !vigenciaActual) {
    return null
  }

  return (
    <Alert
      variant="default"
      className="sticky top-0 z-50 border-l-4 border-amber-500 rounded-none shadow-md bg-amber-50 dark:bg-amber-950/30"
    >
      <AlertTriangle className="h-4 w-4" />
      <AlertDescription className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <span className="font-semibold">
            Modo consulta:
          </span>
          <span>
            Estás consultando la vigencia {vigenciaActual.anio} ({vigenciaActual.estado.toLowerCase()}).
          </span>
          <span className="text-amber-700 dark:text-amber-300">
            No puedes realizar cambios en esta vigencia.
          </span>
        </div>

        <Button
          variant="outline"
          size="sm"
          onClick={volverVigenciaActual}
          className="shrink-0"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Volver a vigencia actual
        </Button>
      </AlertDescription>
    </Alert>
  )
}
