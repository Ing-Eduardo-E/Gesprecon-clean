/**
 * Formulario para Anular un Reconocimiento de Ingreso
 * Permite anular un reconocimiento existente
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
import { useAnularReconocimiento } from '../../hooks/useAnularReconocimiento'
import { logger } from '@/utils/logger'

interface AnularReconocimientoFormProps {
  reconocimientoId: number
  numeroReconocimiento: string
  onClose: () => void
  onSuccess?: () => void
}

const anularReconocimientoSchema = z.object({
  motivo_anulacion: z.string()
    .min(10, 'El motivo debe tener al menos 10 caracteres')
    .max(500, 'El motivo no puede exceder 500 caracteres'),
})

type AnularReconocimientoFormData = z.infer<typeof anularReconocimientoSchema>

export const AnularReconocimientoForm: React.FC<AnularReconocimientoFormProps> = ({
  reconocimientoId,
  numeroReconocimiento,
  onClose,
  onSuccess,
}) => {
  const anularMutation = useAnularReconocimiento()

  const form = useForm<AnularReconocimientoFormData>({
    resolver: zodResolver(anularReconocimientoSchema),
    defaultValues: {
      motivo_anulacion: '',
    },
  })

  const onSubmit = async (data: AnularReconocimientoFormData) => {
    try {
      await anularMutation.mutateAsync({
        id: reconocimientoId,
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
      logger.error('Error al anular reconocimiento:', error)
    }
  }

  return (
    <div className="p-6 space-y-6 bg-pres-bg min-h-screen">
      <div>
        <h2 className="text-2xl font-bold text-pres-text">Anular Reconocimiento</h2>
        <p className="text-pres-text-secondary mt-1">
          Documento: <span className="font-mono font-semibold">{numeroReconocimiento}</span>
        </p>
      </div>

      <Alert variant="destructive">
        <AlertTriangle className="h-4 w-4" />
        <AlertTitle>Advertencia</AlertTitle>
        <AlertDescription>
          Esta acción anulará el reconocimiento de ingreso. Si el reconocimiento tiene recaudos asociados,
          deberá anularlos primero. Esta operación no se puede deshacer.
        </AlertDescription>
      </Alert>

      {anularMutation.isError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            {anularMutation.error instanceof Error
              ? anularMutation.error.message
              : 'Error al anular el reconocimiento. Por favor, intente nuevamente.'}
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
                    placeholder="Indique el motivo por el cual se anula este reconocimiento..."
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
              Anular Reconocimiento
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}

export default AnularReconocimientoForm
