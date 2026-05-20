import React from 'react'
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Loader2, Play } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod/v4'
import { useEjecutarReserva } from '../hooks/useReservas'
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

export function EjecutarReservaModal({ isOpen, onClose, onSuccess, reserva }: Props) {
  const ejecutarMutation = useEjecutarReserva()

  const schema = z.object({
    valor: z.coerce.number().positive('El valor debe ser mayor a 0'),
    observacion: z.string().optional(),
  })

  type FormData = z.infer<typeof schema>

  const { register, handleSubmit, reset, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { valor: reserva?.valor_pendiente ?? 0 },
  })

  React.useEffect(() => {
    if (isOpen && reserva) {
      reset({ valor: reserva.valor_pendiente, observacion: '' })
    }
  }, [isOpen, reserva, reset])

  const onSubmit = async (data: FormData) => {
    if (!reserva) return
    try {
      await ejecutarMutation.mutateAsync({ id: reserva.id, data: { valor: data.valor, observacion: data.observacion } })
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
            <Play className={cn('h-5 w-5', reservaColors.icon)} />
            Ejecutar Reserva
          </DialogTitle>
          <DialogDescription className="text-pres-text-secondary">
            Registrar pago parcial o total de {reserva.numero_reserva}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="rounded-lg bg-orange-50 dark:bg-orange-900/20 p-3 text-sm">
            <p className="text-pres-text-secondary">Saldo pendiente: <span className="font-semibold text-pres-text">{formatCurrency(reserva.valor_pendiente)}</span></p>
          </div>

          <div className="space-y-2">
            <Label htmlFor="valor" className="text-pres-text">Valor a ejecutar *</Label>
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
            <Label htmlFor="observacion" className="text-pres-text">Observación</Label>
            <Textarea
              id="observacion"
              {...register('observacion')}
              placeholder="Observación del pago..."
              className="bg-pres-bg-card border-pres-border text-pres-text"
            />
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => { reset(); onClose() }}>
              Cancelar
            </Button>
            <Button type="submit" disabled={ejecutarMutation.isPending} className="bg-orange-600 hover:bg-orange-700 text-white">
              {ejecutarMutation.isPending ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" /> Ejecutando...</> : 'Ejecutar'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
