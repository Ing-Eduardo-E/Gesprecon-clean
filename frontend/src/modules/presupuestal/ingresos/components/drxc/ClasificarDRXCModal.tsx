/**
 * Modal para clasificar un DRXC - vincular a rubro de ingreso
 */
import React from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { zodResolver } from '@hookform/resolvers/zod'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Badge } from '@/components/ui/badge'
import { Loader2, AlertTriangle } from 'lucide-react'
import type { DRXCList } from '../../types/drxc.types'
import { EstadoDRXCColors } from '../../types/enums'
import { useClasificarDRXC } from '../../hooks/useDRXC'
import { useToast } from '@/hooks/use-toast'
import { formatearMoneda } from '@/lib/utils/formatters'

const clasificarSchema = z.object({
  rubro_ingreso_id: z.coerce
    .number({ invalid_type_error: 'Seleccione un rubro de ingreso' })
    .positive('Seleccione un rubro de ingreso'),
  ingreso_reconocido_id: z.coerce
    .number()
    .positive()
    .optional()
    .nullable()
    .transform((val) => val || null),
  valor: z.coerce
    .number({ invalid_type_error: 'Ingrese un valor numérico' })
    .positive('El valor debe ser mayor a cero'),
  observaciones: z.string().optional(),
})

type ClasificarFormData = z.infer<typeof clasificarSchema>

interface ClasificarDRXCModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  drxc: DRXCList | null
  onSuccess?: () => void
}

export const ClasificarDRXCModal: React.FC<ClasificarDRXCModalProps> = ({
  open,
  onOpenChange,
  drxc,
  onSuccess,
}) => {
  const { toast } = useToast()
  const clasificarMutation = useClasificarDRXC()

  const valorPendiente = drxc ? parseFloat(drxc.valor_pendiente) : 0

  const form = useForm<ClasificarFormData>({
    resolver: zodResolver(clasificarSchema),
    defaultValues: {
      rubro_ingreso_id: undefined,
      ingreso_reconocido_id: null,
      valor: undefined,
      observaciones: '',
    },
  })

  React.useEffect(() => {
    if (open && drxc) {
      form.reset({
        rubro_ingreso_id: undefined,
        ingreso_reconocido_id: null,
        valor: valorPendiente,
        observaciones: '',
      })
    }
  }, [open, drxc, valorPendiente, form])

  const onSubmit = async (data: ClasificarFormData) => {
    if (!drxc) return

    if (data.valor > valorPendiente) {
      form.setError('valor', {
        message: `El valor no puede exceder el pendiente (${formatearMoneda(valorPendiente)})`,
      })
      return
    }

    try {
      await clasificarMutation.mutateAsync({
        id: drxc.id,
        data: {
          rubro_ingreso_id: data.rubro_ingreso_id,
          ingreso_reconocido_id: data.ingreso_reconocido_id,
          valor: data.valor,
          observaciones: data.observaciones,
        },
      })
      toast({
        title: 'Clasificación exitosa',
        description: `Se clasificaron ${formatearMoneda(data.valor)} del DRXC ${drxc.numero_drxc}`,
      })
      form.reset()
      onOpenChange(false)
      onSuccess?.()
    } catch (error: unknown) {
      const message =
        error instanceof Error ? error.message : 'Error al clasificar el DRXC'
      toast({ title: 'Error', description: message, variant: 'destructive' })
    }
  }

  if (!drxc) return null

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Clasificar DRXC</DialogTitle>
          <DialogDescription>
            Vincule este recaudo a un rubro de ingreso presupuestal.
          </DialogDescription>
        </DialogHeader>

        {/* Info del DRXC */}
        <div className="bg-muted/50 rounded-lg p-4 space-y-2">
          <div className="flex items-center justify-between">
            <span className="font-mono font-semibold">{drxc.numero_drxc}</span>
            <Badge className={EstadoDRXCColors[drxc.estado]}>{drxc.estado_display}</Badge>
          </div>
          <div className="grid grid-cols-3 gap-2 text-sm">
            <div>
              <span className="text-muted-foreground">Total:</span>
              <p className="font-medium">{formatearMoneda(drxc.valor_total)}</p>
            </div>
            <div>
              <span className="text-muted-foreground">Clasificado:</span>
              <p className="font-medium text-green-600">{formatearMoneda(drxc.valor_clasificado)}</p>
            </div>
            <div>
              <span className="text-muted-foreground">Pendiente:</span>
              <p className="font-medium text-amber-600">{formatearMoneda(drxc.valor_pendiente)}</p>
            </div>
          </div>
        </div>

        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="rubro_ingreso_id">Rubro de Ingreso *</Label>
            <Input
              id="rubro_ingreso_id"
              type="number"
              placeholder="ID del rubro de ingreso"
              {...form.register('rubro_ingreso_id')}
            />
            {form.formState.errors.rubro_ingreso_id && (
              <p className="text-sm text-destructive">{form.formState.errors.rubro_ingreso_id.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="ingreso_reconocido_id">Ingreso Reconocido (Opcional)</Label>
            <Input
              id="ingreso_reconocido_id"
              type="number"
              placeholder="ID del ingreso reconocido (opcional)"
              {...form.register('ingreso_reconocido_id')}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="valor">Valor a Clasificar *</Label>
            <Input
              id="valor"
              type="number"
              step="0.01"
              min="0.01"
              max={valorPendiente}
              placeholder="0.00"
              {...form.register('valor')}
            />
            {form.formState.errors.valor && (
              <p className="text-sm text-destructive">{form.formState.errors.valor.message}</p>
            )}
            <p className="text-xs text-muted-foreground">
              Máximo: {formatearMoneda(valorPendiente)}
            </p>
          </div>

          <div className="space-y-2">
            <Label htmlFor="observaciones">Observaciones</Label>
            <Textarea
              id="observaciones"
              placeholder="Notas sobre la clasificación..."
              rows={2}
              {...form.register('observaciones')}
            />
          </div>

          {valorPendiente < parseFloat(drxc.valor_total) && (
            <div className="flex items-center gap-2 text-amber-600 text-sm">
              <AlertTriangle className="h-4 w-4" />
              <span>Este DRXC ya tiene clasificaciones parciales.</span>
            </div>
          )}

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancelar
            </Button>
            <Button type="submit" disabled={clasificarMutation.isPending}>
              {clasificarMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Clasificar
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
