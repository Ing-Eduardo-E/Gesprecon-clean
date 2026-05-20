import React, { memo } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table'
import { Eye, CheckCircle, XCircle, Loader2 } from 'lucide-react'
import { formatISODate } from '@/utils/dateUtils'
import {
  LABELS_TIPO_VF, LABELS_ESTADO_VF, LABELS_ORGANISMO,
  EstadoVigenciaFutura,
} from '../types/vigencia-futura.types'
import type { AutorizacionVigenciaFutura } from '../types/vigencia-futura.types'

const formatCurrency = (v: number | string): string =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(Number(v))

const getEstadoColor = (estado: string): string => {
  const colores: Record<string, string> = {
    SOLICITADA: 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-300',
    APROBADA: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
    COMPROMETIDA: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    EJECUTADA: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-300',
    ANULADA: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
    CADUCADA: 'bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-300',
  }
  return colores[estado] || 'bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-300'
}

const getTipoColor = (tipo: string): string =>
  tipo === 'ORDINARIA'
    ? 'bg-sky-100 text-sky-800 dark:bg-sky-900/30 dark:text-sky-300'
    : 'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-300'

interface Props {
  data: AutorizacionVigenciaFutura[]
  isLoading: boolean
  onVerDetalle: (vf: AutorizacionVigenciaFutura) => void
  onAprobar: (vf: AutorizacionVigenciaFutura) => void
  onAnular: (vf: AutorizacionVigenciaFutura) => void
}

export const VigenciasFuturasTable = memo(function VigenciasFuturasTable({
  data, isLoading, onVerDetalle, onAprobar, onAnular,
}: Props) {
  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-indigo-500" />
      </div>
    )
  }

  if (!data.length) {
    return (
      <div className="text-center py-12 text-pres-text-secondary">
        No se encontraron vigencias futuras con los filtros seleccionados.
      </div>
    )
  }

  return (
    <div className="rounded-md border border-pres-border overflow-hidden">
      <Table>
        <TableHeader>
          <TableRow className="bg-pres-bg-card">
            <TableHead className="text-pres-text-secondary">Número</TableHead>
            <TableHead className="text-pres-text-secondary">Tipo</TableHead>
            <TableHead className="text-pres-text-secondary">Estado</TableHead>
            <TableHead className="text-pres-text-secondary text-right">Valor Total</TableHead>
            <TableHead className="text-pres-text-secondary">Vigencia</TableHead>
            <TableHead className="text-pres-text-secondary">Organismo</TableHead>
            <TableHead className="text-pres-text-secondary">Fecha Solicitud</TableHead>
            <TableHead className="text-pres-text-secondary text-center">Acciones</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.map((vf) => (
            <TableRow key={vf.id} className="hover:bg-pres-bg-card/50 transition-colors">
              <TableCell className="font-medium text-pres-text">
                {vf.numero_autorizacion}
              </TableCell>
              <TableCell>
                <Badge className={getTipoColor(vf.tipo)} variant="outline">
                  {LABELS_TIPO_VF[vf.tipo] ?? vf.tipo_display}
                </Badge>
              </TableCell>
              <TableCell>
                <Badge className={getEstadoColor(vf.estado)} variant="outline">
                  {LABELS_ESTADO_VF[vf.estado] ?? vf.estado_display}
                </Badge>
              </TableCell>
              <TableCell className="text-right font-mono text-pres-text">
                {formatCurrency(vf.valor_total)}
              </TableCell>
              <TableCell className="text-pres-text">{vf.vigencia_solicitud}</TableCell>
              <TableCell className="text-pres-text text-sm">
                {LABELS_ORGANISMO[vf.organismo_aprobador] ?? vf.organismo_aprobador_display}
              </TableCell>
              <TableCell className="text-pres-text text-sm">
                {vf.fecha_solicitud ? formatISODate(vf.fecha_solicitud) : '-'}
              </TableCell>
              <TableCell>
                <div className="flex items-center justify-center gap-1">
                  <Button variant="ghost" size="icon" title="Ver detalle" onClick={() => onVerDetalle(vf)}>
                    <Eye className="h-4 w-4" />
                  </Button>
                  {vf.estado === EstadoVigenciaFutura.SOLICITADA && (
                    <Button variant="ghost" size="icon" title="Aprobar" onClick={() => onAprobar(vf)}>
                      <CheckCircle className="h-4 w-4 text-green-600" />
                    </Button>
                  )}
                  {(vf.estado === EstadoVigenciaFutura.SOLICITADA || vf.estado === EstadoVigenciaFutura.APROBADA) && (
                    <Button variant="ghost" size="icon" title="Anular" onClick={() => onAnular(vf)}>
                      <XCircle className="h-4 w-4 text-red-500" />
                    </Button>
                  )}
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
})
