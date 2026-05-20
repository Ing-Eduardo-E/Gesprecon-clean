/**
 * Tabla de reconocimientos de ingresos (REC-YYYY-NNNN)
 */

import React, { memo } from 'react'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { Eye, DollarSign, XCircle, Edit3, History } from 'lucide-react'
import type { IngresoReconocidoList, EstadoReconocimiento } from '../../types'
import { EstadoReconocimientoLabels, EstadoReconocimientoColors } from '../../types'

/** Formatea valor como moneda COP */
const formatCurrency = (value: string) => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
  }).format(parseFloat(value))
}

import { formatISODate } from '@/utils/dateUtils'

/** Formatea fecha ISO a formato local */
const formatDate = (dateString: string) => {
  return formatISODate(dateString)
}

interface TablaReconocimientosProps {
  datos: IngresoReconocidoList[]
  loading?: boolean
  onVerDetalle?: (reconocimiento: IngresoReconocidoList) => void
  onRecaudar?: (reconocimiento: IngresoReconocidoList) => void
  onAnular?: (reconocimiento: IngresoReconocidoList) => void
  onModificar?: (reconocimiento: IngresoReconocidoList) => void
}

export const TablaReconocimientos: React.FC<TablaReconocimientosProps> = memo(({
  datos,
  loading = false,
  onVerDetalle,
  onRecaudar,
  onAnular,
  onModificar,
}) => {
  const getEstadoBadge = (estado: EstadoReconocimiento) => {
    const colorClass = EstadoReconocimientoColors[estado]
    return (
      <Badge className={colorClass}>
        {EstadoReconocimientoLabels[estado]}
      </Badge>
    )
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center py-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-pres-border"></div>
        <span className="ml-2 text-pres-text-secondary">Cargando reconocimientos...</span>
      </div>
    )
  }

  if (datos.length === 0) {
    return (
      <div className="text-center py-8 text-pres-text-muted">
        No se encontraron reconocimientos de ingresos
      </div>
    )
  }

  return (
    <TooltipProvider>
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Número</TableHead>
              <TableHead>Tercero</TableHead>
              <TableHead>Rubro</TableHead>
              <TableHead className="text-right">Valor Reconocido</TableHead>
              <TableHead className="text-right">Valor Recaudado</TableHead>
              <TableHead className="text-right">Saldo</TableHead>
              <TableHead>Fecha</TableHead>
              <TableHead>Estado</TableHead>
              <TableHead className="text-right">Acciones</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {datos.map((reconocimiento) => (
              <TableRow key={reconocimiento.id}>
                <TableCell className="font-mono font-medium">
                  {reconocimiento.numero_reconocimiento}
                </TableCell>
                <TableCell>
                  <div className="flex flex-col">
                    <span className="font-medium">{reconocimiento.tercero_nombre}</span>
                    <span className="text-xs text-pres-text-muted">{reconocimiento.tercero_nit}</span>
                  </div>
                </TableCell>
                <TableCell>
                  <div className="flex flex-col">
                    <span className="text-xs text-pres-text-secondary">{reconocimiento.rubro_codigo}</span>
                    <span className="text-sm">{reconocimiento.rubro_nombre}</span>
                  </div>
                </TableCell>
                <TableCell className="text-right font-medium">
                  {formatCurrency(reconocimiento.valor_reconocido)}
                  {reconocimiento.tiene_modificaciones && (
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <Badge variant="outline" className="ml-1 cursor-help">
                          <History className="h-3 w-3" />
                        </Badge>
                      </TooltipTrigger>
                      <TooltipContent>
                        <p>Este reconocimiento tiene modificaciones</p>
                        <p className="text-xs text-muted-foreground">
                          Original: {formatCurrency(reconocimiento.valor_original || '0')}
                        </p>
                      </TooltipContent>
                    </Tooltip>
                  )}
                </TableCell>
                <TableCell className="text-right text-green-600">
                  {formatCurrency(reconocimiento.valor_recaudado)}
                </TableCell>
                <TableCell className="text-right font-medium text-blue-600">
                  {formatCurrency(reconocimiento.saldo_por_recaudar)}
                </TableCell>
                <TableCell>
                  {formatDate(reconocimiento.fecha_reconocimiento)}
                  {reconocimiento.esta_vencido && (
                    <Badge variant="destructive" className="ml-2">
                      Vencido {reconocimiento.dias_vencidos}d
                    </Badge>
                  )}
                </TableCell>
                <TableCell>{getEstadoBadge(reconocimiento.estado)}</TableCell>
                <TableCell className="text-right">
                  <div className="flex justify-end space-x-1">
                    {onVerDetalle && (
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => onVerDetalle(reconocimiento)}
                          >
                            <Eye className="h-4 w-4" />
                          </Button>
                        </TooltipTrigger>
                        <TooltipContent>Ver detalle</TooltipContent>
                      </Tooltip>
                    )}
                    {onModificar && reconocimiento.puede_modificarse && (
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => onModificar(reconocimiento)}
                          >
                            <Edit3 className="h-4 w-4 text-blue-600" />
                          </Button>
                        </TooltipTrigger>
                        <TooltipContent>Modificar reconocimiento</TooltipContent>
                      </Tooltip>
                    )}
                    {onRecaudar && reconocimiento.puede_recaudarse && (
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => onRecaudar(reconocimiento)}
                          >
                            <DollarSign className="h-4 w-4" />
                          </Button>
                        </TooltipTrigger>
                        <TooltipContent>Registrar recaudo</TooltipContent>
                      </Tooltip>
                    )}
                    {onAnular && reconocimiento.puede_anularse && (
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => onAnular(reconocimiento)}
                          >
                            <XCircle className="h-4 w-4 text-red-600" />
                          </Button>
                        </TooltipTrigger>
                        <TooltipContent>Anular reconocimiento</TooltipContent>
                      </Tooltip>
                    )}
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </TooltipProvider>
  )
})

TablaReconocimientos.displayName = 'TablaReconocimientos'
