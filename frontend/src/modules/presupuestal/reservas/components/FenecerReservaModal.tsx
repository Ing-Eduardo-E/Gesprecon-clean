import React, { useState } from 'react'
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Loader2, Clock } from 'lucide-react'
import { useFenecerReserva } from '../hooks/useReservas'
import type { ReservaPresupuestal } from '../types/reserva.types'
import { formatISODate } from '@/utils/dateUtils'
import { cn } from '@/lib/theme'
import { getWorkflowColors } from '@/lib/module-colors'

const reservaColors = getWorkflowColors('reserva')

const formatCurrency = (v: number): string =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(v)

interface Props {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
  reserva: ReservaPresupuestal | null
}

export function FenecerReservaModal({ isOpen, onClose, onSuccess, reserva }: Props) {
  const fenecerMutation = useFenecerReserva()
  const [justificacion, setJustificacion] = useState('')

  const handleSubmit = async () => {
    if (!reserva) return
    try {
      await fenecerMutation.mutateAsync({ id: reserva.id, justificacion })
      setJustificacion('')
      onSuccess?.()
      onClose()
    } catch { /* handled by hook */ }
  }

  if (!reserva) return null

  return (
    <Dialog open={isOpen} onOpenChange={(open) => { if (!open) { setJustificacion(''); onClose() } }}>
      <DialogContent className="sm:max-w-md bg-pres-bg-card border-pres-border">
        <DialogHeader>
          <DialogTitle className="text-pres-text flex items-center gap-2">
            <Clock className={cn('h-5 w-5', reservaColors.icon)} />
            Fenecer Reserva
          </DialogTitle>
          <DialogDescription className="text-pres-text-secondary">
            Fenecer {reserva.numero_reserva} por vencimiento del plazo de ejecución.
            Todo el saldo pendiente será liberado al presupuesto.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <div className="rounded-lg bg-amber-50 dark:bg-amber-900/20 p-3 text-sm space-y-1">
            <p className="text-pres-text-secondary">Saldo a liberar: <span className="font-semibold text-pres-text">{formatCurrency(reserva.valor_pendiente)}</span></p>
            <p className="text-pres-text-secondary">Fecha límite: <span className="font-semibold text-pres-text">{formatISODate(reserva.fecha_limite_ejecucion)}</span></p>
            {reserva.esta_vencida && (
              <p className="text-red-600 dark:text-red-400 font-medium">Esta reserva se encuentra vencida</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="justificacion" className="text-pres-text">Justificación (opcional)</Label>
            <Textarea
              id="justificacion"
              value={justificacion}
              onChange={(e) => setJustificacion(e.target.value)}
              placeholder="Motivo del fenecimiento..."
              rows={3}
              className="bg-pres-bg-card border-pres-border text-pres-text"
            />
          </div>
        </div>

        <DialogFooter>
          <Button type="button" variant="outline" onClick={() => { setJustificacion(''); onClose() }}>
            Cancelar
          </Button>
          <Button onClick={handleSubmit} disabled={fenecerMutation.isPending} className="bg-orange-600 hover:bg-orange-700 text-white">
            {fenecerMutation.isPending ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" /> Feneciendo...</> : 'Confirmar Fenecimiento'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
