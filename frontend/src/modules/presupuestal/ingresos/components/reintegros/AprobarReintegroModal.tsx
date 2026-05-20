/**
 * Modal para aprobar un reintegro de ingreso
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
import { Badge } from '@/components/ui/badge'
import { formatearMoneda } from '@/lib/utils/formatters'
import type { ReintegroIngreso } from '../../types/reintegro.types'
import { MotivoReintegroLabels } from '../../types/reintegro.types'

const aprobarSchema = z.object({
  numero_acto: z.string({ required_error: 'Ingrese el número de acto' }).min(1, 'Requerido'),
})

type AprobarFormData = z.infer<typeof aprobarSchema>

interface AprobarReintegroModalProps {
  open: boolean
  onClose: () => void
  reintegro: ReintegroIngreso | null
  onSubmit: (id: number, data: { numero_acto: string }) => void
  isLoading?: boolean
}

export const AprobarReintegroModal: React.FC<AprobarReintegroModalProps> = ({
  open,
  onClose,
  reintegro,
  onSubmit,
  isLoading = false,
}) => {
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<AprobarFormData>({
    resolver: zodResolver(aprobarSchema),
  })

  const handleClose = () => {
    reset()
    onClose()
  }

  const handleFormSubmit = (data: AprobarFormData) => {
    if (reintegro) {
      onSubmit(reintegro.id, data)
    }
  }

  if (!reintegro) return null

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Aprobar Reintegro</DialogTitle>
          <DialogDescription>
            Aprobar la solicitud de reintegro <strong>{reintegro.numero_reintegro}</strong>
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3 p-4 rounded-md bg-muted/50">
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">Beneficiario:</span>
            <span className="font-medium">{reintegro.beneficiario_nombre}</span>
          </div>
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">Recaudo:</span>
            <span className="font-mono">{reintegro.recaudo_numero}</span>
          </div>
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">Motivo:</span>
            <span>{MotivoReintegroLabels[reintegro.motivo]}</span>
          </div>
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">Valor:</span>
            <span className="font-semibold text-lg">
              {formatearMoneda(Number(reintegro.valor_reintegro))}
            </span>
          </div>
        </div>

        <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="numero_acto">Número de Acto de Aprobación *</Label>
            <Input
              id="numero_acto"
              placeholder="Ej: RES-2026-0045"
              {...register('numero_acto')}
            />
            {errors.numero_acto && (
              <p className="text-xs text-red-500">{errors.numero_acto.message}</p>
            )}
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={handleClose} disabled={isLoading}>
              Cancelar
            </Button>
            <Button type="submit" disabled={isLoading}>
              {isLoading ? 'Aprobando...' : 'Aprobar Reintegro'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
