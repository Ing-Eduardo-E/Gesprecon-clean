/**
 * Modal para registrar pago de un reintegro aprobado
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
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { formatearMoneda } from '@/lib/utils/formatters'
import type { ReintegroIngreso, PagarReintegroData } from '../../types/reintegro.types'
import { MedioPagoReintegroLabels } from '../../types/reintegro.types'

const pagarSchema = z.object({
  medio_pago: z.string({ required_error: 'Seleccione medio de pago' }).min(1, 'Requerido'),
  numero_comprobante: z.string({ required_error: 'Ingrese el comprobante' }).min(1, 'Requerido'),
})

type PagarFormData = z.infer<typeof pagarSchema>

interface PagarReintegroModalProps {
  open: boolean
  onClose: () => void
  reintegro: ReintegroIngreso | null
  onSubmit: (id: number, data: PagarReintegroData) => void
  isLoading?: boolean
}

export const PagarReintegroModal: React.FC<PagarReintegroModalProps> = ({
  open,
  onClose,
  reintegro,
  onSubmit,
  isLoading = false,
}) => {
  const {
    register,
    handleSubmit,
    setValue,
    reset,
    formState: { errors },
  } = useForm<PagarFormData>({
    resolver: zodResolver(pagarSchema),
  })

  const handleClose = () => {
    reset()
    onClose()
  }

  const handleFormSubmit = (data: PagarFormData) => {
    if (reintegro) {
      onSubmit(reintegro.id, {
        medio_pago: data.medio_pago as PagarReintegroData['medio_pago'],
        numero_comprobante: data.numero_comprobante,
      })
    }
  }

  if (!reintegro) return null

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Registrar Pago de Reintegro</DialogTitle>
          <DialogDescription>
            Registrar el pago del reintegro <strong>{reintegro.numero_reintegro}</strong>
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3 p-4 rounded-md bg-muted/50">
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">Beneficiario:</span>
            <span className="font-medium">{reintegro.beneficiario_nombre}</span>
          </div>
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">Valor a pagar:</span>
            <span className="font-semibold text-lg">
              {formatearMoneda(Number(reintegro.valor_reintegro))}
            </span>
          </div>
        </div>

        <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="medio_pago">Medio de Pago *</Label>
            <Select onValueChange={(v) => setValue('medio_pago', v)}>
              <SelectTrigger>
                <SelectValue placeholder="Seleccione medio de pago" />
              </SelectTrigger>
              <SelectContent>
                {Object.entries(MedioPagoReintegroLabels).map(([key, label]) => (
                  <SelectItem key={key} value={key}>
                    {label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {errors.medio_pago && (
              <p className="text-xs text-red-500">{errors.medio_pago.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="numero_comprobante">Número de Comprobante *</Label>
            <Input
              id="numero_comprobante"
              placeholder="Número de comprobante de pago"
              {...register('numero_comprobante')}
            />
            {errors.numero_comprobante && (
              <p className="text-xs text-red-500">{errors.numero_comprobante.message}</p>
            )}
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={handleClose} disabled={isLoading}>
              Cancelar
            </Button>
            <Button type="submit" disabled={isLoading} className="bg-green-600 hover:bg-green-700">
              {isLoading ? 'Procesando...' : 'Registrar Pago'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
