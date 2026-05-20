/**
 * Modal para crear un nuevo DRXC - Documento de Recaudo por Clasificar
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Loader2 } from 'lucide-react'
import { OrigenRecaudo, OrigenRecaudoLabels } from '../../types/enums'
import { useCrearDRXC } from '../../hooks/useDRXC'
import { useToast } from '@/hooks/use-toast'

const crearDRXCSchema = z.object({
  fecha_recaudo: z.string().min(1, 'La fecha de recaudo es requerida'),
  valor_total: z.coerce
    .number({ invalid_type_error: 'Ingrese un valor numérico' })
    .positive('El valor debe ser mayor a cero'),
  origen_recaudo: z.string().min(1, 'Seleccione el origen del recaudo'),
  referencia_bancaria: z.string().optional(),
  cuenta_bancaria: z.string().optional(),
  entidad_bancaria: z.string().optional(),
  tercero_nombre: z.string().optional(),
  tercero_identificacion: z.string().optional(),
  concepto: z.string().optional(),
  observaciones: z.string().optional(),
})

type CrearDRXCFormData = z.infer<typeof crearDRXCSchema>

interface CrearDRXCModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: () => void
}

export const CrearDRXCModal: React.FC<CrearDRXCModalProps> = ({
  open,
  onOpenChange,
  onSuccess,
}) => {
  const { toast } = useToast()
  const crearMutation = useCrearDRXC()

  const form = useForm<CrearDRXCFormData>({
    resolver: zodResolver(crearDRXCSchema),
    defaultValues: {
      fecha_recaudo: new Date().toISOString().split('T')[0],
      valor_total: undefined,
      origen_recaudo: '',
      referencia_bancaria: '',
      cuenta_bancaria: '',
      entidad_bancaria: '',
      tercero_nombre: '',
      tercero_identificacion: '',
      concepto: '',
      observaciones: '',
    },
  })

  const onSubmit = async (data: CrearDRXCFormData) => {
    try {
      await crearMutation.mutateAsync({
        ...data,
        origen_recaudo: data.origen_recaudo as OrigenRecaudo,
      })
      toast({
        title: 'DRXC creado exitosamente',
        description: 'El documento de recaudo por clasificar ha sido registrado.',
      })
      form.reset()
      onOpenChange(false)
      onSuccess?.()
    } catch (error: unknown) {
      const message =
        error instanceof Error ? error.message : 'Error al crear el DRXC'
      toast({ title: 'Error', description: message, variant: 'destructive' })
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Registrar DRXC</DialogTitle>
          <DialogDescription>
            Registre un nuevo Documento de Recaudo por Clasificar para ingresos pendientes de identificación presupuestal.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="fecha_recaudo">Fecha de Recaudo *</Label>
              <Input
                id="fecha_recaudo"
                type="date"
                {...form.register('fecha_recaudo')}
              />
              {form.formState.errors.fecha_recaudo && (
                <p className="text-sm text-destructive">{form.formState.errors.fecha_recaudo.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="valor_total">Valor Total *</Label>
              <Input
                id="valor_total"
                type="number"
                step="0.01"
                min="0.01"
                placeholder="0.00"
                {...form.register('valor_total')}
              />
              {form.formState.errors.valor_total && (
                <p className="text-sm text-destructive">{form.formState.errors.valor_total.message}</p>
              )}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Origen del Recaudo *</Label>
              <Select
                value={form.watch('origen_recaudo')}
                onValueChange={(val) => form.setValue('origen_recaudo', val)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccione origen..." />
                </SelectTrigger>
                <SelectContent>
                  {Object.entries(OrigenRecaudoLabels).map(([value, label]) => (
                    <SelectItem key={value} value={value}>
                      {label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {form.formState.errors.origen_recaudo && (
                <p className="text-sm text-destructive">{form.formState.errors.origen_recaudo.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="referencia_bancaria">Referencia Bancaria</Label>
              <Input
                id="referencia_bancaria"
                placeholder="Ej: REF-2026-001"
                {...form.register('referencia_bancaria')}
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="entidad_bancaria">Entidad Bancaria</Label>
              <Input
                id="entidad_bancaria"
                placeholder="Ej: Bancolombia"
                {...form.register('entidad_bancaria')}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="cuenta_bancaria">Cuenta Bancaria</Label>
              <Input
                id="cuenta_bancaria"
                placeholder="Ej: 1234-5678-90"
                {...form.register('cuenta_bancaria')}
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="tercero_nombre">Nombre del Tercero</Label>
              <Input
                id="tercero_nombre"
                placeholder="Nombre o razón social"
                {...form.register('tercero_nombre')}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="tercero_identificacion">Identificación</Label>
              <Input
                id="tercero_identificacion"
                placeholder="NIT o CC"
                {...form.register('tercero_identificacion')}
              />
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="concepto">Concepto</Label>
            <Textarea
              id="concepto"
              placeholder="Descripción breve del recaudo..."
              rows={2}
              {...form.register('concepto')}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="observaciones">Observaciones</Label>
            <Textarea
              id="observaciones"
              placeholder="Notas adicionales..."
              rows={2}
              {...form.register('observaciones')}
            />
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancelar
            </Button>
            <Button type="submit" disabled={crearMutation.isPending}>
              {crearMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Registrar DRXC
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
