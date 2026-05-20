import React, { memo } from 'react'
import { Button } from '@/components/ui/button'
import { CardHeader, CardTitle } from '@/components/ui/card'
import { Download } from 'lucide-react'

interface CDPTableHeaderProps {
  vigenciaActual: number | null
  loading: boolean
  cdpsFiltrados: unknown[]
  total: number
  onExportar: () => void
}

export const CDPTableHeader: React.FC<CDPTableHeaderProps> = ({
  vigenciaActual,
  loading,
  cdpsFiltrados,
  total,
  onExportar
}) => {
  return (
    <CardHeader className="pb-2 pt-3">
      <div className="flex items-center justify-between">
        <CardTitle className="text-sm text-pres-text">
          Lista de CDPs {vigenciaActual && `- Vigencia ${vigenciaActual}`} {loading ? '(cargando...)' : `(${cdpsFiltrados.length} de ${total})`}
        </CardTitle>
        <Button
          variant="outline"
          size="sm"
          onClick={onExportar}
          disabled={!vigenciaActual || cdpsFiltrados.length === 0}
          className="h-7 text-xs gap-1 border-pres-border text-pres-text hover:bg-pres-bg-inset transition-colors"
          title="Exportar reporte de disponibilidades activas (elaboradas y comprometidas) con encabezado completo"
        >
          <Download className="h-3 w-3" />
          Exportar Excel
        </Button>
      </div>
    </CardHeader>
  )
}

export default memo(CDPTableHeader)