import React from 'react'
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, BookOpen, AlertTriangle } from 'lucide-react'
import { useForm, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod/v4'
import { useConstituirReservas } from '../hooks/useReservas'
import { LimitesReservasInfo } from './LimitesReservasInfo'
import { cn } from '@/lib/theme'
import { getWorkflowColors } from '@/lib/module-colors'

const reservaColors = getWorkflowColors('reserva')

interface Props {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
}

const schema = z.object({
  vigencia_cierre_id: z.coerce.number().positive('Seleccione la vigencia de cierre'),
  vigencia_nueva_id: z.coerce.number().positive('Seleccione la nueva vigencia'),
  fecha_limite: z.string().optional(),
})

type FormData = z.infer<typeof schema>

export function ConstituirReservasModal({ isOpen, onClose, onSuccess }: Props) {
  const constituirMutation = useConstituirReservas()

  const { register, handleSubmit, reset, formState: { errors }, control } = useForm<FormData>({
    resolver: zodResolver(schema),
  })

  const vigenciaCierreId = useWatch({ control, name: 'vigencia_cierre_id' })

  const onSubmit = async (data: FormData) => {
    try {
      await constituirMutation.mutateAsync({
        vigencia_cierre_id: data.vigencia_cierre_id,
        vigencia_nueva_id: data.vigencia_nueva_id,
        fecha_limite: data.fecha_limite || null,
      })
      reset()
      onSuccess?.()
      onClose()
    } catch { /* handled by hook */ }
  }

  return (
    <Dialog open={isOpen} onOpenChange={(open) => { if (!open) { reset(); onClose() } }}>
      <DialogContent className="sm:max-w-lg bg-pres-bg-card border-pres-border">
        <DialogHeader>
          <DialogTitle className="text-pres-text flex items-center gap-2">
            <BookOpen className={cn('h-5 w-5', reservaColors.icon)} />
            Constituir Reservas y Cuentas por Pagar
          </DialogTitle>
          <DialogDescription className="text-pres-text-secondary">
            Proceso de cierre de vigencia (Art. 89 D.111/96). Identifica automáticamente RPs y OPs pendientes.
          </DialogDescription>
        </DialogHeader>

        <Alert className="border-amber-200 dark:border-amber-800 bg-amber-50 dark:bg-amber-900/20">
          <AlertTriangle className="h-4 w-4 text-amber-600" />
          <AlertDescription className="text-amber-800 dark:text-amber-200">
            Este proceso creará reservas para todos los RPs con saldo pendiente y cuentas por pagar para las OPs causadas no pagadas de la vigencia de cierre.
          </AlertDescription>
        </Alert>

        {vigenciaCierreId > 0 && (
          <LimitesReservasInfo vigenciaOrigen={vigenciaCierreId} />
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="vigencia_cierre_id" className="text-pres-text">ID Vigencia de Cierre *</Label>
            <Input
              id="vigencia_cierre_id"
              type="number"
              {...register('vigencia_cierre_id')}
              placeholder="ID de la vigencia que se cierra"
              className="bg-pres-bg-card border-pres-border text-pres-text"
            />
            {errors.vigencia_cierre_id && <p className="text-xs text-red-500">{errors.vigencia_cierre_id.message}</p>}
          </div>

          <div className="space-y-2">
            <Label htmlFor="vigencia_nueva_id" className="text-pres-text">ID Nueva Vigencia *</Label>
            <Input
              id="vigencia_nueva_id"
              type="number"
              {...register('vigencia_nueva_id')}
              placeholder="ID de la nueva vigencia de ejecución"
              className="bg-pres-bg-card border-pres-border text-pres-text"
            />
            {errors.vigencia_nueva_id && <p className="text-xs text-red-500">{errors.vigencia_nueva_id.message}</p>}
          </div>

          <div className="space-y-2">
            <Label htmlFor="fecha_limite" className="text-pres-text">Fecha Límite de Ejecución</Label>
            <Input
              id="fecha_limite"
              type="date"
              {...register('fecha_limite')}
              className="bg-pres-bg-card border-pres-border text-pres-text"
            />
            <p className="text-xs text-pres-text-secondary">Si no se especifica, se usará el 31 de diciembre de la nueva vigencia.</p>
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => { reset(); onClose() }}>
              Cancelar
            </Button>
            <Button type="submit" disabled={constituirMutation.isPending} className="bg-orange-600 hover:bg-orange-700 text-white">
              {constituirMutation.isPending ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" /> Procesando...</> : 'Constituir Reservas'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
