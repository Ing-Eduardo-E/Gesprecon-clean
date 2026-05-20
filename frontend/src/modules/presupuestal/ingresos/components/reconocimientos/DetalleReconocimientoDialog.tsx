/**
 * Diálogo para ver el detalle completo de un reconocimiento de ingreso
 */

import React from 'react'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import { 
  FileText, 
  User, 
  Calendar, 
  DollarSign, 
  Building2,
  Clock,
  AlertTriangle,
  History
} from 'lucide-react'
import { formatCurrency } from '@/lib/utils'
import type { IngresoReconocidoList } from '../../types'
import { EstadoReconocimientoLabels, EstadoReconocimientoColors } from '../../types'

interface DetalleReconocimientoDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  reconocimiento: IngresoReconocidoList | null
}

export const DetalleReconocimientoDialog: React.FC<DetalleReconocimientoDialogProps> = ({
  open,
  onOpenChange,
  reconocimiento,
}) => {
  if (!reconocimiento) return null

  const formatDate = (dateString: string) => {
    if (!dateString) return '-'
    const [year, month, day] = dateString.split('-')
    return `${day}/${month}/${year}`
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5" />
            Detalle de Reconocimiento
          </DialogTitle>
          <DialogDescription>
            Información completa del reconocimiento de ingreso {reconocimiento.numero_reconocimiento}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Encabezado con número y estado */}
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground">Número de Documento</p>
              <p className="text-2xl font-bold font-mono">{reconocimiento.numero_reconocimiento}</p>
            </div>
            <Badge className={EstadoReconocimientoColors[reconocimiento.estado]}>
              {EstadoReconocimientoLabels[reconocimiento.estado]}
            </Badge>
          </div>

          <Separator />

          {/* Información del Tercero */}
          <div className="space-y-3">
            <h4 className="font-semibold flex items-center gap-2">
              <User className="h-4 w-4" />
              Información del Tercero
            </h4>
            <div className="grid grid-cols-2 gap-4 bg-muted/50 p-4 rounded-lg">
              <div>
                <p className="text-sm text-muted-foreground">Nombre / Razón Social</p>
                <p className="font-medium">{reconocimiento.tercero_nombre}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">NIT / Identificación</p>
                <p className="font-medium">{reconocimiento.tercero_nit}</p>
              </div>
            </div>
          </div>

          {/* Información del Rubro */}
          <div className="space-y-3">
            <h4 className="font-semibold flex items-center gap-2">
              <Building2 className="h-4 w-4" />
              Rubro Presupuestal
            </h4>
            <div className="bg-muted/50 p-4 rounded-lg">
              <p className="text-sm text-muted-foreground">Código</p>
              <p className="font-mono text-sm">{reconocimiento.rubro_codigo}</p>
              <p className="text-sm text-muted-foreground mt-2">Descripción</p>
              <p className="font-medium">{reconocimiento.rubro_nombre}</p>
            </div>
          </div>

          {/* Valores */}
          <div className="space-y-3">
            <h4 className="font-semibold flex items-center gap-2">
              <DollarSign className="h-4 w-4" />
              Valores
            </h4>
            <div className="grid grid-cols-3 gap-4">
              <div className="bg-blue-50 p-4 rounded-lg text-center">
                <p className="text-sm text-blue-600">Valor Reconocido</p>
                <p className="text-xl font-bold text-blue-700">
                  {formatCurrency(parseFloat(reconocimiento.valor_reconocido))}
                </p>
                {reconocimiento.tiene_modificaciones && (
                  <div className="mt-1 flex items-center justify-center gap-1 text-xs text-blue-600">
                    <History className="h-3 w-3" />
                    <span>Original: {formatCurrency(parseFloat(reconocimiento.valor_original || '0'))}</span>
                  </div>
                )}
              </div>
              <div className="bg-green-50 p-4 rounded-lg text-center">
                <p className="text-sm text-green-600">Valor Recaudado</p>
                <p className="text-xl font-bold text-green-700">
                  {formatCurrency(parseFloat(reconocimiento.valor_recaudado))}
                </p>
              </div>
              <div className="bg-orange-50 p-4 rounded-lg text-center">
                <p className="text-sm text-orange-600">Saldo Pendiente</p>
                <p className="text-xl font-bold text-orange-700">
                  {formatCurrency(parseFloat(reconocimiento.saldo_por_recaudar))}
                </p>
              </div>
            </div>
          </div>

          {/* Fechas */}
          <div className="space-y-3">
            <h4 className="font-semibold flex items-center gap-2">
              <Calendar className="h-4 w-4" />
              Fechas
            </h4>
            <div className="grid grid-cols-2 gap-4 bg-muted/50 p-4 rounded-lg">
              <div>
                <p className="text-sm text-muted-foreground">Fecha de Reconocimiento</p>
                <p className="font-medium">{formatDate(reconocimiento.fecha_reconocimiento)}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Fecha de Vencimiento</p>
                <p className="font-medium flex items-center gap-2">
                  {formatDate(reconocimiento.fecha_vencimiento)}
                  {reconocimiento.esta_vencido && (
                    <Badge variant="destructive" className="text-xs">
                      <AlertTriangle className="h-3 w-3 mr-1" />
                      Vencido {reconocimiento.dias_vencidos}d
                    </Badge>
                  )}
                </p>
              </div>
            </div>
          </div>

          {/* Concepto */}
          {reconocimiento.concepto && (
            <div className="space-y-3">
              <h4 className="font-semibold flex items-center gap-2">
                <FileText className="h-4 w-4" />
                Concepto
              </h4>
              <div className="bg-muted/50 p-4 rounded-lg">
                <p>{reconocimiento.concepto}</p>
              </div>
            </div>
          )}

          {/* Metadatos */}
          <div className="flex items-center justify-between text-xs text-muted-foreground pt-4 border-t">
            <div className="flex items-center gap-1">
              <Clock className="h-3 w-3" />
              Vigencia: {reconocimiento.vigencia}
            </div>
            {reconocimiento.tiene_modificaciones && (
              <Badge variant="outline" className="text-xs">
                <History className="h-3 w-3 mr-1" />
                Tiene modificaciones
              </Badge>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}

export default DetalleReconocimientoDialog
