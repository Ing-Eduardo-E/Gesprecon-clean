import React from 'react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Save, X, Loader2 } from 'lucide-react'

interface CDPFormHeaderProps {
  onSave: () => void
  onCancel: () => void
  loading?: boolean
}

export const CDPFormHeader: React.FC<CDPFormHeaderProps> = ({
  onSave,
  onCancel,
  loading = false
}) => {
  return (
    <Card className="sticky top-0 z-10 rounded-sm border-pres-border bg-pres-bg-inset shadow-sm transition-all">
      <div className="px-3 py-2 flex items-center justify-between">
        <div className="pres-subtitle text-pres-text transition-colors">
          Nuevo Certificado de Disponibilidad Presupuestal
        </div>
        
        <div className="flex items-center gap-1.5">
          <Button
            size="sm"
            variant="outline"
            onClick={onCancel}
            className="h-7 text-[11px] px-2.5 gap-1 border-pres-border hover:bg-pres-bg-card transition-colors"
          >
            <X className="h-3 w-3" />
            Cancelar
          </Button>
          
          <Button
            size="sm"
            onClick={onSave}
            disabled={loading}
            className="h-7 text-[11px] px-2.5 gap-1 bg-blue-600 hover:bg-blue-700 text-white shadow-md shadow-blue-500/20 transition-all"
          >
            {loading ? (
              <>
                <Loader2 className="h-3 w-3 animate-spin" />
                Guardando...
              </>
            ) : (
              <>
                <Save className="h-3 w-3" />
                Guardar CDP
              </>
            )}
          </Button>
        </div>
      </div>
    </Card>
  )
}

export default CDPFormHeader