/**
 * Modal para anular un Pago Presupuestal
 * Transición: Cualquier estado (excepto PAGADO) → ANULADO
 */
import React from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, AlertTriangle, XCircle } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAnularPP } from '../hooks/usePagos'
import type { PP } from '../types/pp.types'
import { cn } from '@/lib/theme'
import { getWorkflowColors } from '@/lib/module-colors'
import { logger } from '@/utils/logger'

const pagoColors = getWorkflowColors('pago')

// Schema de validación
const anularPPSchema = z.object({
  motivo_anulacion: z.string()
    .min(10, 'El motivo debe tener al menos 10 caracteres')
    .max(500, 'El motivo no puede exceder 500 caracteres'),
})

type FormData = z.infer<typeof anularPPSchema>

interface AnularPPModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
  pp: PP | null
}

export const AnularPPModal: React.FC<AnularPPModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  pp,
}) => {
  const anularPPMutation = useAnularPP()

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(anularPPSchema),
  })

  const onSubmit = async (data: FormData) => {
    if (!pp) return

    try {
      await anularPPMutation.mutateAsync({
        ppId: pp.id,
        data: {
          motivo_anulacion: data.motivo_anulacion,
        },
      })
      reset()
      onSuccess?.()
      onClose()
    } catch (error) {
      logger.error('Error al anular PP:', error)
    }
  }

  const handleClose = () => {
    reset()
    onClose()
  }

  const formatCurrency = (amount: number): string => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2
    }).format(amount)
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="max-w-2xl bg-pres-bg-card transition-colors">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-pres-text transition-colors">
            <XCircle className="w-5 h-5 text-red-600" />
            Anular Pago Presupuestal
          </DialogTitle>
          <DialogDescription>
            Indique el motivo de anulación del PP
          </DialogDescription>
        </DialogHeader>

        {pp && (
          <>
            {/* Información del PP */}
            <div className="border rounded-lg p-4 bg-pres-bg-inset border-pres-border">
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-pres-text-secondary transition-colors">Número PP:</span>
                  <div className="font-semibold text-pres-text transition-colors">{pp.numero_pp}</div>
                </div>
                <div>
                  <span className="text-pres-text-secondary transition-colors">Número OP:</span>
                  <div className="font-semibold text-pres-text transition-colors">{pp.numero_op}</div>
                </div>
                <div className="col-span-2">
                  <span className="text-pres-text-secondary transition-colors">Beneficiario:</span>
                  <div className="font-semibold text-pres-text transition-colors">
                    {pp.beneficiario_nombre} - {pp.beneficiario_documento}
                  </div>
                </div>
                <div>
                  <span className="text-pres-text-secondary transition-colors">Valor:</span>
                  <div className={cn('font-semibold transition-colors', pagoColors.text)}>
                    {formatCurrency(pp.valor_pago)}
                  </div>
                </div>
                <div>
                  <span className="text-pres-text-secondary transition-colors">Estado Actual:</span>
                  <div className="font-semibold text-pres-text transition-colors">{pp.estado_label || pp.estado}</div>
                </div>
              </div>
            </div>

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div>
                <Label htmlFor="motivo_anulacion">Motivo de Anulación *</Label>
                <Textarea
                  id="motivo_anulacion"
                  {...register('motivo_anulacion')}
                  placeholder="Explique detalladamente el motivo por el cual se anula este PP..."
                  rows={4}
                  className="resize-none"
                />
                {errors.motivo_anulacion && (
                  <p className="text-sm text-red-600 mt-1">
                    {errors.motivo_anulacion.message}
                  </p>
                )}
              </div>

              <Alert variant="destructive">
                <AlertTriangle className="h-4 w-4" />
                <AlertDescription>
                  <strong>Advertencia:</strong> Esta acción no se puede deshacer. Al anular este PP,
                  pasará al estado "Anulado" y no podrá procesarse ningún pago. Verifique que sea
                  la acción correcta antes de continuar.
                </AlertDescription>
              </Alert>

              {/* Error general */}
              {anularPPMutation.isError && (
                <Alert variant="destructive">
                  <AlertTriangle className="h-4 w-4" />
                  <AlertDescription>
                    {anularPPMutation.error?.message || 'Error al anular el PP'}
                  </AlertDescription>
                </Alert>
              )}

              <DialogFooter>
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleClose}
                  disabled={isSubmitting}
                >
                  Cancelar
                </Button>
                <Button
                  type="submit"
                  disabled={isSubmitting}
                  variant="destructive"
                >
                  {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
                  Anular PP
                </Button>
              </DialogFooter>
            </form>
          </>
        )}
      </DialogContent>
    </Dialog>
  )
}

