import React from 'react'
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Label } from '@/components/ui/label'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, XCircle, AlertTriangle } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod/v4'
import { useAnularVigenciaFutura } from '../hooks/useVigenciasFuturas'
import type { AutorizacionVigenciaFutura } from '../types/vigencia-futura.types'

const formatCurrency = (v: number): string =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(v)

const schema = z.object({
  justificacion: z.string().min(10, 'La justificación debe tener al menos 10 caracteres'),
})

type FormData = z.infer<typeof schema>

interface Props {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
  vigenciaFutura: AutorizacionVigenciaFutura | null
}

export function AnularVigenciaFuturaModal({ isOpen, onClose, onSuccess, vigenciaFutura }: Props) {
  const anularMutation = useAnularVigenciaFutura()

  const { register, handleSubmit, reset, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { justificacion: '' },
  })

  React.useEffect(() => {
    if (isOpen) reset({ justificacion: '' })
  }, [isOpen, reset])

  const onSubmit = async (data: FormData) => {
    if (!vigenciaFutura) return
    try {
      await anularMutation.mutateAsync({ id: vigenciaFutura.id, data })
      reset()
      onSuccess?.()
      onClose()
    } catch { /* handled by hook */ }
  }

  if (!vigenciaFutura) return null

  return (
    <Dialog open={isOpen} onOpenChange={(open) => { if (!open) { reset(); onClose() } }}>
      <DialogContent className="sm:max-w-md bg-pres-bg-card border-pres-border">
        <DialogHeader>
          <DialogTitle className="text-pres-text flex items-center gap-2">
            <XCircle className="h-5 w-5 text-red-500" />
            Anular Vigencia Futura
          </DialogTitle>
          <DialogDescription className="text-pres-text-secondary">
            Anular la autorización {vigenciaFutura.numero_autorizacion}.
          </DialogDescription>
        </DialogHeader>

        <Alert variant="destructive" className="border-red-200 dark:border-red-800">
          <AlertTriangle className="h-4 w-4" />
          <AlertDescription>
            Esta acción es irreversible. La autorización por <strong>{formatCurrency(vigenciaFutura.valor_total)}</strong> será anulada.
          </AlertDescription>
        </Alert>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="space-y-2">
            <Label className="text-pres-text">Justificación de Anulación *</Label>
            <Textarea
              {...register('justificacion')}
              rows={3}
              placeholder="Indique el motivo de la anulación..."
              className="bg-pres-bg border-pres-border"
            />
            {errors.justificacion && (
              <p className="text-red-500 text-xs">{errors.justificacion.message}</p>
            )}
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => { reset(); onClose() }}>
              Cancelar
            </Button>
            <Button type="submit" variant="destructive" disabled={anularMutation.isPending}>
              {anularMutation.isPending && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
              Anular
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
