/**
 * Modal para crear solicitud de reintegro de ingreso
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
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { MotivoReintegro, MotivoReintegroLabels } from '../../types/reintegro.types'

const crearReintegroSchema = z.object({
  ingreso_recaudado_id: z.number({ required_error: 'Seleccione un recaudo' }).min(1, 'Seleccione un recaudo'),
  beneficiario_id: z.number({ required_error: 'Seleccione un beneficiario' }).min(1, 'Seleccione un beneficiario'),
  valor_reintegro: z.number({ required_error: 'Ingrese el valor' }).positive('El valor debe ser mayor a 0'),
  motivo: z.string({ required_error: 'Seleccione un motivo' }).min(1, 'Seleccione un motivo'),
  justificacion: z.string({ required_error: 'Ingrese la justificación' }).min(10, 'Mínimo 10 caracteres'),
  fecha_solicitud: z.string({ required_error: 'Ingrese la fecha' }).min(1, 'Ingrese la fecha'),
  observaciones: z.string().optional(),
})

type CrearReintegroFormData = z.infer<typeof crearReintegroSchema>

interface CrearReintegroModalProps {
  open: boolean
  onClose: () => void
  onSubmit: (data: CrearReintegroFormData) => void
  isLoading?: boolean
}

export const CrearReintegroModal: React.FC<CrearReintegroModalProps> = ({
  open,
  onClose,
  onSubmit,
  isLoading = false,
}) => {
  const {
    register,
    handleSubmit,
    setValue,
    reset,
    formState: { errors },
  } = useForm<CrearReintegroFormData>({
    resolver: zodResolver(crearReintegroSchema),
    defaultValues: {
      fecha_solicitud: new Date().toISOString().split('T')[0],
      observaciones: '',
    },
  })

  const handleClose = () => {
    reset()
    onClose()
  }

  const handleFormSubmit = (data: CrearReintegroFormData) => {
    onSubmit(data)
  }

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="sm:max-w-[600px]">
        <DialogHeader>
          <DialogTitle>Solicitar Reintegro de Ingreso</DialogTitle>
          <DialogDescription>
            Registrar una solicitud de devolución sobre un recaudo de ingreso.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="ingreso_recaudado_id">ID Recaudo *</Label>
              <Input
                id="ingreso_recaudado_id"
                type="number"
                placeholder="ID del recaudo"
                {...register('ingreso_recaudado_id', { valueAsNumber: true })}
              />
              {errors.ingreso_recaudado_id && (
                <p className="text-xs text-red-500">{errors.ingreso_recaudado_id.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="beneficiario_id">ID Beneficiario *</Label>
              <Input
                id="beneficiario_id"
                type="number"
                placeholder="ID del beneficiario"
                {...register('beneficiario_id', { valueAsNumber: true })}
              />
              {errors.beneficiario_id && (
                <p className="text-xs text-red-500">{errors.beneficiario_id.message}</p>
              )}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="valor_reintegro">Valor a Devolver *</Label>
              <Input
                id="valor_reintegro"
                type="number"
                step="0.01"
                min="0.01"
                placeholder="0.00"
                {...register('valor_reintegro', { valueAsNumber: true })}
              />
              {errors.valor_reintegro && (
                <p className="text-xs text-red-500">{errors.valor_reintegro.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="fecha_solicitud">Fecha de Solicitud *</Label>
              <Input id="fecha_solicitud" type="date" {...register('fecha_solicitud')} />
              {errors.fecha_solicitud && (
                <p className="text-xs text-red-500">{errors.fecha_solicitud.message}</p>
              )}
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="motivo">Motivo *</Label>
            <Select onValueChange={(v) => setValue('motivo', v)}>
              <SelectTrigger>
                <SelectValue placeholder="Seleccione un motivo" />
              </SelectTrigger>
              <SelectContent>
                {Object.entries(MotivoReintegroLabels).map(([key, label]) => (
                  <SelectItem key={key} value={key}>
                    {label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {errors.motivo && <p className="text-xs text-red-500">{errors.motivo.message}</p>}
          </div>

          <div className="space-y-2">
            <Label htmlFor="justificacion">Justificación *</Label>
            <Textarea
              id="justificacion"
              rows={3}
              placeholder="Describa el motivo del reintegro..."
              {...register('justificacion')}
            />
            {errors.justificacion && (
              <p className="text-xs text-red-500">{errors.justificacion.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="observaciones">Observaciones</Label>
            <Textarea
              id="observaciones"
              rows={2}
              placeholder="Observaciones adicionales (opcional)"
              {...register('observaciones')}
            />
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={handleClose} disabled={isLoading}>
              Cancelar
            </Button>
            <Button type="submit" disabled={isLoading}>
              {isLoading ? 'Registrando...' : 'Solicitar Reintegro'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
