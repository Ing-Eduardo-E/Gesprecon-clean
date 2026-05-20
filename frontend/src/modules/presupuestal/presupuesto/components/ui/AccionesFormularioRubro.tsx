/**
 * Componente para las acciones (botones) del formulario de rubros
 * Separado para mejorar la reutilización y consistencia
 */

import { Button } from '@/components/ui/button'
import { LoadingSpinner } from '@/components/ui/loading-spinner'
import { Save, X } from 'lucide-react'

interface AccionesFormularioRubroProps {
  guardando: boolean
  onCancelar: () => void
  disabled?: boolean
}

export default function AccionesFormularioRubro({
  guardando,
  onCancelar,
  disabled = false
}: AccionesFormularioRubroProps) {
  return (
    <div className="col-span-1 flex gap-0.5">
      <Button
        type="submit"
        disabled={guardando || disabled}
        size="sm"
        className="h-6 w-6 p-0 bg-green-600 hover:bg-green-700"
        title="Guardar rubro"
      >
        {guardando ? (
          <LoadingSpinner size="sm" className="w-2.5 h-2.5" />
        ) : (
          <Save className="h-2.5 w-2.5" />
        )}
      </Button>
      <Button
        type="button"
        onClick={onCancelar}
        disabled={guardando}
        size="sm"
        variant="outline"
        className="h-6 w-6 p-0"
        title="Cancelar edición"
      >
        <X className="h-2.5 w-2.5" />
      </Button>
    </div>
  )
}
