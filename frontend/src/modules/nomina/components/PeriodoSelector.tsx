/**
 * PeriodoSelector - Componente para seleccionar periodo de nómina
 * Muestra año, mes, tipo de periodo y estado
 */
import React from 'react'
import { Calendar, ChevronDown } from 'lucide-react'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { formatISODate } from '@/utils/dateUtils'
import { useNominaPeriodos } from '../hooks/useNominaPeriodos'
import type { PeriodoNomina } from '../types/nomina.types'

interface PeriodoSelectorProps {
  value?: number
  onChange: (periodoId: number | null) => void
  placeholder?: string
  soloAbiertos?: boolean
  className?: string
}

const MESES = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
]

const ESTADO_COLORS: Record<string, string> = {
  borrador: 'bg-blue-100 text-blue-800 border-blue-200',
  calculado: 'bg-yellow-100 text-yellow-800 border-yellow-200',
  aprobado: 'bg-green-100 text-green-800 border-green-200',
  pagado: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  cerrado: 'bg-gray-100 text-gray-800 border-gray-200',
  anulado: 'bg-red-100 text-red-800 border-red-200',
}

/** Estados que permiten agregar/modificar novedades */
const ESTADOS_EDITABLES = ['borrador', 'calculado']

export const PeriodoSelector: React.FC<PeriodoSelectorProps> = ({
  value,
  onChange,
  placeholder = 'Seleccionar periodo...',
  soloAbiertos = false,
  className,
}) => {
  const { periodos: allPeriodos, loading } = useNominaPeriodos({})

  const periodos = soloAbiertos
    ? allPeriodos?.filter(p => ESTADOS_EDITABLES.includes(p.estado))
    : allPeriodos

  const formatPeriodo = (periodo: PeriodoNomina) => {
    const mes = MESES[periodo.mes - 1]
    const tipo = periodo.tipo_periodo === 'MENSUAL' ? 'Mensual' : 
                 periodo.tipo_periodo === 'QUINCENAL' ? `Q${periodo.codigo.slice(-1)}` : ''
    return `${mes} ${periodo.year} ${tipo ? `- ${tipo}` : ''}`
  }

  return (
    <Select
      value={value?.toString()}
      onValueChange={(val) => onChange(val ? parseInt(val) : null)}
    >
      <SelectTrigger className={cn("w-full", className)}>
        <div className="flex items-center gap-2">
          <Calendar className="h-4 w-4 text-muted-foreground" />
          <SelectValue placeholder={placeholder} />
        </div>
      </SelectTrigger>
      <SelectContent>
        {loading ? (
          <SelectItem value="loading" disabled>
            Cargando periodos...
          </SelectItem>
        ) : !periodos || periodos.length === 0 ? (
          <SelectItem value="empty" disabled>
            No hay periodos disponibles
          </SelectItem>
        ) : (
          periodos.map((periodo) => (
            <SelectItem 
              key={periodo.id} 
              value={periodo.id.toString()}
              className="py-3"
            >
              <div className="flex items-center justify-between w-full gap-3">
                <div className="flex flex-col">
                  <span className="font-medium">
                    {formatPeriodo(periodo)}
                  </span>
                  <span className="text-xs text-muted-foreground">
                    {formatISODate(periodo.fecha_inicio)} - {formatISODate(periodo.fecha_fin)}
                  </span>
                </div>
                <Badge 
                  variant="outline"
                  className={cn("text-xs", ESTADO_COLORS[periodo.estado])}
                >
                  {periodo.estado}
                </Badge>
              </div>
            </SelectItem>
          ))
        )}
      </SelectContent>
    </Select>
  )
}
