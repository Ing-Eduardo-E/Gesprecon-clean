/**
 * Diálogo para ver el detalle completo de un recaudo de ingreso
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
  Receipt, 
  User, 
  Calendar, 
  DollarSign, 
  Building2,
  CreditCard,
  FileText,
  CheckCircle2,
  XCircle
} from 'lucide-react'
import { formatCurrency } from '@/lib/utils'
import type { IngresoRecaudadoList } from '../../types'
import { EstadoRecaudo, MedioPago } from '../../types/enums'

interface DetalleRecaudoDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  recaudo: IngresoRecaudadoList | null
}

// Labels para estados
const EstadoRecaudoLabels: Record<EstadoRecaudo, string> = {
  [EstadoRecaudo.RECAUDADO]: 'Recaudado',
  [EstadoRecaudo.CONCILIADO]: 'Conciliado',
  [EstadoRecaudo.ANULADO]: 'Anulado',
}

const EstadoRecaudoColors: Record<EstadoRecaudo, string> = {
  [EstadoRecaudo.RECAUDADO]: 'bg-blue-100 text-blue-800',
  [EstadoRecaudo.CONCILIADO]: 'bg-green-100 text-green-800',
  [EstadoRecaudo.ANULADO]: 'bg-red-100 text-red-800',
}

// Labels para medios de pago
const MedioPagoLabels: Record<MedioPago, string> = {
  [MedioPago.EFECTIVO]: 'Efectivo',
  [MedioPago.TRANSFERENCIA]: 'Transferencia',
  [MedioPago.CHEQUE]: 'Cheque',
  [MedioPago.PSE]: 'PSE',
  [MedioPago.DATAFONO]: 'Datáfono',
  [MedioPago.CONSIGNACION]: 'Consignación',
  [MedioPago.OTROS]: 'Otro',
}

const MedioPagoColors: Record<MedioPago, string> = {
  [MedioPago.EFECTIVO]: 'bg-green-100 text-green-800',
  [MedioPago.TRANSFERENCIA]: 'bg-blue-100 text-blue-800',
  [MedioPago.CHEQUE]: 'bg-purple-100 text-purple-800',
  [MedioPago.PSE]: 'bg-indigo-100 text-indigo-800',
  [MedioPago.DATAFONO]: 'bg-cyan-100 text-cyan-800',
  [MedioPago.CONSIGNACION]: 'bg-teal-100 text-teal-800',
  [MedioPago.OTROS]: 'bg-gray-100 text-gray-800',
}

export const DetalleRecaudoDialog: React.FC<DetalleRecaudoDialogProps> = ({
  open,
  onOpenChange,
  recaudo,
}) => {
  if (!recaudo) return null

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
            <Receipt className="h-5 w-5" />
            Detalle de Recaudo
          </DialogTitle>
          <DialogDescription>
            Información completa del recaudo {recaudo.numero_recaudo}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Encabezado con número y estado */}
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground">Número de Recaudo</p>
              <p className="text-2xl font-bold font-mono">{recaudo.numero_recaudo}</p>
            </div>
            <div className="flex gap-2">
              <Badge className={EstadoRecaudoColors[recaudo.estado]}>
                {recaudo.estado === EstadoRecaudo.CONCILIADO && <CheckCircle2 className="h-3 w-3 mr-1" />}
                {recaudo.estado === EstadoRecaudo.ANULADO && <XCircle className="h-3 w-3 mr-1" />}
                {EstadoRecaudoLabels[recaudo.estado]}
              </Badge>
            </div>
          </div>

          <Separator />

          {/* Valor del recaudo */}
          <div className="bg-green-50 p-6 rounded-lg text-center">
            <p className="text-sm text-green-600">Valor Recaudado</p>
            <p className="text-3xl font-bold text-green-700">
              {formatCurrency(parseFloat(recaudo.valor_recaudado))}
            </p>
          </div>

          {/* Información del Tercero */}
          <div className="space-y-3">
            <h4 className="font-semibold flex items-center gap-2">
              <User className="h-4 w-4" />
              Tercero
            </h4>
            <div className="bg-muted/50 p-4 rounded-lg">
              <p className="font-medium">{recaudo.tercero_nombre}</p>
            </div>
          </div>

          {/* Información del Reconocimiento */}
          <div className="space-y-3">
            <h4 className="font-semibold flex items-center gap-2">
              <FileText className="h-4 w-4" />
              Reconocimiento Asociado
            </h4>
            <div className="bg-muted/50 p-4 rounded-lg">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-sm text-muted-foreground">Número</p>
                  <p className="font-mono font-medium">{recaudo.reconocimiento_numero}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Rubro</p>
                  <p className="font-mono text-sm">{recaudo.rubro_codigo}</p>
                  <p className="text-sm">{recaudo.rubro_nombre}</p>
                </div>
              </div>
            </div>
          </div>

          {/* Medio de Pago */}
          <div className="space-y-3">
            <h4 className="font-semibold flex items-center gap-2">
              <CreditCard className="h-4 w-4" />
              Medio de Pago
            </h4>
            <div className="grid grid-cols-2 gap-4 bg-muted/50 p-4 rounded-lg">
              <div>
                <p className="text-sm text-muted-foreground">Tipo</p>
                <Badge className={MedioPagoColors[recaudo.medio_pago]}>
                  {MedioPagoLabels[recaudo.medio_pago]}
                </Badge>
              </div>
              {recaudo.recibo_caja && (
                <div>
                  <p className="text-sm text-muted-foreground">Recibo de Caja</p>
                  <p className="font-mono font-medium">{recaudo.recibo_caja}</p>
                </div>
              )}
            </div>
          </div>

          {/* Fechas */}
          <div className="space-y-3">
            <h4 className="font-semibold flex items-center gap-2">
              <Calendar className="h-4 w-4" />
              Información de Registro
            </h4>
            <div className="grid grid-cols-2 gap-4 bg-muted/50 p-4 rounded-lg">
              <div>
                <p className="text-sm text-muted-foreground">Fecha de Recaudo</p>
                <p className="font-medium">{formatDate(recaudo.fecha_recaudo)}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Registrado por</p>
                <p className="font-medium">{recaudo.recaudado_por_nombre || '-'}</p>
              </div>
            </div>
          </div>

          {/* Indicadores de acciones disponibles */}
          <div className="flex items-center justify-between text-xs text-muted-foreground pt-4 border-t">
            <div className="flex gap-4">
              {recaudo.puede_conciliarse && (
                <Badge variant="outline" className="text-xs">
                  Puede conciliarse
                </Badge>
              )}
              {recaudo.puede_anularse && (
                <Badge variant="outline" className="text-xs">
                  Puede anularse
                </Badge>
              )}
            </div>
            {recaudo.dias_sin_conciliar && recaudo.dias_sin_conciliar > 0 && (
              <span className="text-orange-600">
                {recaudo.dias_sin_conciliar} días sin conciliar
              </span>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}

export default DetalleRecaudoDialog
