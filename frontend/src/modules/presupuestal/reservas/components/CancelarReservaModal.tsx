import React from 'react'
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, XCircle, AlertTriangle } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod/v4'
import { useCancelarReserva } from '../hooks/useReservas'
import type { ReservaPresupuestal } from '../types/reserva.types'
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

export function CancelarReservaModal({ isOpen, onClose, onSuccess, reserva }: Props) {
  const cancelarMutation = useCancelarReserva()

  const schema = z.object({
    valor: z.coerce.number().positive('El valor debe ser mayor a 0'),
    justificacion: z.string().min(10, 'La justificación debe tener al menos 10 caracteres'),
  })

  type FormData = z.infer<typeof schema>

  const { register, handleSubmit, reset, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { valor: reserva?.valor_pendiente ?? 0, justificacion: '' },
  })

  React.useEffect(() => {
    if (isOpen && reserva) {
      reset({ valor: reserva.valor_pendiente, justificacion: '' })
    }
  }, [isOpen, reserva, reset])

  const onSubmit = async (data: FormData) => {
    if (!reserva) return
    try {
      await cancelarMutation.mutateAsync({ id: reserva.id, data })
      reset()
      onSuccess?.()
      onClose()
    } catch { /* handled by hook */ }
  }

  if (!reserva) return null

  return (
    <Dialog open={isOpen} onOpenChange={(open) => { if (!open) { reset(); onClose() } }}>
      <DialogContent className="sm:max-w-md bg-pres-bg-card border-pres-border">
        <DialogHeader>
          <DialogTitle className="text-pres-text flex items-center gap-2">
            <XCircle className="h-5 w-5 text-red-500" />
            Cancelar Reserva
          </DialogTitle>
          <DialogDescription className="text-pres-text-secondary">
            Cancelar parcial o totalmente {reserva.numero_reserva}. El valor se libera al presupuesto.
          </DialogDescription>
        </DialogHeader>

        <Alert variant="destructive" className="border-red-200 dark:border-red-800">
          <AlertTriangle className="h-4 w-4" />
          <AlertDescription>
            Esta acción libera recursos al presupuesto disponible. Asegúrese de que la justificación sea clara.
          </AlertDescription>
        </Alert>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="rounded-lg bg-orange-50 dark:bg-orange-900/20 p-3 text-sm">
            <p className="text-pres-text-secondary">Saldo pendiente: <span className="font-semibold text-pres-text">{formatCurrency(reserva.valor_pendiente)}</span></p>
          </div>

          <div className="space-y-2">
            <Label htmlFor="valor" className="text-pres-text">Valor a cancelar *</Label>
            <Input
              id="valor"
              type="number"
              step="0.01"
              min="0.01"
              max={reserva.valor_pendiente}
              {...register('valor')}
              className="bg-pres-bg-card border-pres-border text-pres-text"
            />
            {errors.valor && <p className="text-xs text-red-500">{errors.valor.message}</p>}
          </div>

          <div className="space-y-2">
            <Label htmlFor="justificacion" className="text-pres-text">Justificación *</Label>
            <Textarea
              id="justificacion"
              {...register('justificacion')}
              placeholder="Motivo de la cancelación (mín. 10 caracteres)..."
              rows={3}
              className="bg-pres-bg-card border-pres-border text-pres-text"
            />
            {errors.justificacion && <p className="text-xs text-red-500">{errors.justificacion.message}</p>}
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => { reset(); onClose() }}>
              Volver
            </Button>
            <Button type="submit" variant="destructive" disabled={cancelarMutation.isPending}>
              {cancelarMutation.isPending ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" /> Cancelando...</> : 'Cancelar Reserva'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
