/**
 * Formulario para Anular un Recaudo de Ingreso
 * Permite anular un recaudo existente
 */
import React from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Button } from '@/components/ui/button'
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Textarea } from '@/components/ui/textarea'
import { Loader2, AlertCircle, AlertTriangle } from 'lucide-react'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { toISODateString } from '@/utils/dateUtils'
import { useAnularRecaudo } from '../../hooks/useAnularRecaudo'
import { logger } from '@/utils/logger'

interface AnularRecaudoFormProps {
  recaudoId: number
  numeroRecaudo: string
  onClose: () => void
  onSuccess?: () => void
}

const anularRecaudoSchema = z.object({
  motivo_anulacion: z.string()
    .min(10, 'El motivo debe tener al menos 10 caracteres')
    .max(500, 'El motivo no puede exceder 500 caracteres'),
})

type AnularRecaudoFormData = z.infer<typeof anularRecaudoSchema>

export const AnularRecaudoForm: React.FC<AnularRecaudoFormProps> = ({
  recaudoId,
  numeroRecaudo,
  onClose,
  onSuccess,
}) => {
  const anularMutation = useAnularRecaudo()

  const form = useForm<AnularRecaudoFormData>({
    resolver: zodResolver(anularRecaudoSchema),
    defaultValues: {
      motivo_anulacion: '',
    },
  })

  const onSubmit = async (data: AnularRecaudoFormData) => {
    try {
      await anularMutation.mutateAsync({
        id: recaudoId,
        dto: { 
          motivo_anulacion: data.motivo_anulacion,
          fecha_anulacion: toISODateString(new Date())!,
        },
      })
      if (onSuccess) {
        onSuccess()
      }
      onClose()
    } catch (error) {
      logger.error('Error al anular recaudo:', error)
    }
  }

  return (
    <div className="p-6 space-y-6 bg-pres-bg min-h-screen">
      <div>
        <h2 className="text-2xl font-bold text-pres-text">Anular Recaudo</h2>
        <p className="text-pres-text-secondary mt-1">
          Documento: <span className="font-mono font-semibold">{numeroRecaudo}</span>
        </p>
      </div>

      <Alert variant="destructive">
        <AlertTriangle className="h-4 w-4" />
        <AlertTitle>Advertencia</AlertTitle>
        <AlertDescription>
          Esta acción anulará el recaudo de ingreso. El valor volverá a estar pendiente de recaudo
          en el reconocimiento asociado. Esta operación no se puede deshacer.
        </AlertDescription>
      </Alert>

      {anularMutation.isError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            {anularMutation.error instanceof Error
              ? anularMutation.error.message
              : 'Error al anular el recaudo. Por favor, intente nuevamente.'}
          </AlertDescription>
        </Alert>
      )}

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
          <FormField
            control={form.control}
            name="motivo_anulacion"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Motivo de Anulación *</FormLabel>
                <FormControl>
                  <Textarea
                    placeholder="Indique el motivo por el cual se anula este recaudo..."
                    className="resize-none"
                    rows={5}
                    {...field}
                  />
                </FormControl>
                <FormDescription>
                  Describa claramente la razón de la anulación (mínimo 10 caracteres)
                </FormDescription>
                <FormMessage />
              </FormItem>
            )}
          />

          <div className="flex justify-end gap-3 pt-4 border-t">
            <Button
              type="button"
              variant="outline"
              onClick={onClose}
              disabled={anularMutation.isPending}
            >
              Cancelar
            </Button>
            <Button
              type="submit"
              variant="destructive"
              disabled={anularMutation.isPending}
            >
              {anularMutation.isPending && (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              )}
              Anular Recaudo
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}

export default AnularRecaudoForm
