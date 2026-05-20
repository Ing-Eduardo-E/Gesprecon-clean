import React from 'react'
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, CheckCircle, Info } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod/v4'
import { useAprobarVigenciaFutura } from '../hooks/useVigenciasFuturas'
import type { AutorizacionVigenciaFutura } from '../types/vigencia-futura.types'

const formatCurrency = (v: number): string =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(v)

const schema = z.object({
  numero_acto_aprobacion: z.string().min(1, 'El número del acto es obligatorio'),
  observaciones: z.string().optional(),
})

type FormData = z.infer<typeof schema>

interface Props {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
  vigenciaFutura: AutorizacionVigenciaFutura | null
}

export function AprobarVigenciaFuturaModal({ isOpen, onClose, onSuccess, vigenciaFutura }: Props) {
  const aprobarMutation = useAprobarVigenciaFutura()

  const { register, handleSubmit, reset, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { numero_acto_aprobacion: '', observaciones: '' },
  })

  React.useEffect(() => {
    if (isOpen) {
      reset({ numero_acto_aprobacion: '', observaciones: '' })
    }
  }, [isOpen, reset])

  const onSubmit = async (data: FormData) => {
    if (!vigenciaFutura) return
    try {
      await aprobarMutation.mutateAsync({ id: vigenciaFutura.id, data })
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
            <CheckCircle className="h-5 w-5 text-green-600" />
            Aprobar Vigencia Futura
          </DialogTitle>
          <DialogDescription className="text-pres-text-secondary">
            Aprobar la autorización {vigenciaFutura.numero_autorizacion}.
          </DialogDescription>
        </DialogHeader>

        <Alert className="border-blue-200 dark:border-blue-800 bg-blue-50 dark:bg-blue-900/20">
          <Info className="h-4 w-4 text-blue-600" />
          <AlertDescription className="text-blue-700 dark:text-blue-300">
            Valor total: <strong>{formatCurrency(vigenciaFutura.valor_total)}</strong>
          </AlertDescription>
        </Alert>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="space-y-2">
            <Label className="text-pres-text">Número del Acto de Aprobación *</Label>
            <Input
              {...register('numero_acto_aprobacion')}
              placeholder="Ej: Acuerdo 001-2026"
              className="bg-pres-bg border-pres-border"
            />
            {errors.numero_acto_aprobacion && (
              <p className="text-red-500 text-xs">{errors.numero_acto_aprobacion.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label className="text-pres-text">Observaciones (opcional)</Label>
            <Textarea
              {...register('observaciones')}
              rows={3}
              placeholder="Observaciones adicionales..."
              className="bg-pres-bg border-pres-border"
            />
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => { reset(); onClose() }}>
              Cancelar
            </Button>
            <Button type="submit" disabled={aprobarMutation.isPending} className="bg-green-600 hover:bg-green-700">
              {aprobarMutation.isPending && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
              Aprobar
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
