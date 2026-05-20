/**
 * Formulario para Conciliar un Recaudo de Ingreso
 * Permite marcar un recaudo como conciliado contablemente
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
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Calendar } from '@/components/ui/calendar'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { CalendarIcon, Loader2, AlertCircle, CheckCircle2 } from 'lucide-react'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { toISODateString } from '@/utils/dateUtils'
import { useConciliarRecaudo } from '../../hooks/useConciliarRecaudo'
import { cn } from '@/lib/theme'
import { formatDate } from '@/lib/utils'
import { logger } from '@/utils/logger'

interface ConciliarRecaudoFormProps {
  recaudoId: number
  numeroRecaudo: string
  onClose: () => void
  onSuccess?: () => void
}

const conciliarRecaudoSchema = z.object({
  fecha_conciliacion: z.string().min(1, 'La fecha de conciliación es obligatoria'),
  numero_documento_contable: z.string().optional(),
  observaciones: z.string().optional(),
})

type ConciliarRecaudoFormData = z.infer<typeof conciliarRecaudoSchema>

export const ConciliarRecaudoForm: React.FC<ConciliarRecaudoFormProps> = ({
  recaudoId,
  numeroRecaudo,
  onClose,
  onSuccess,
}) => {
  const conciliarMutation = useConciliarRecaudo()

  const form = useForm<ConciliarRecaudoFormData>({
    resolver: zodResolver(conciliarRecaudoSchema),
    defaultValues: {
      fecha_conciliacion: toISODateString(new Date())!,
      numero_documento_contable: '',
      observaciones: '',
    },
  })

  const onSubmit = async (data: ConciliarRecaudoFormData) => {
    try {
      await conciliarMutation.mutateAsync({
        id: recaudoId,
        dto: {
          fecha_conciliacion: data.fecha_conciliacion,
          numero_documento_contable: data.numero_documento_contable || undefined,
          observaciones_conciliacion: data.observaciones || undefined,
        },
      })
      if (onSuccess) {
        onSuccess()
      }
      onClose()
    } catch (error) {
      logger.error('Error al conciliar recaudo:', error)
    }
  }

  return (
    <div className="p-6 space-y-6 bg-pres-bg min-h-screen">
      <div>
        <h2 className="text-2xl font-bold text-pres-text">Conciliar Recaudo</h2>
        <p className="text-pres-text-secondary mt-1">
          Documento: <span className="font-mono font-semibold">{numeroRecaudo}</span>
        </p>
      </div>

      <Alert>
        <CheckCircle2 className="h-4 w-4" />
        <AlertTitle>Conciliación Contable</AlertTitle>
        <AlertDescription>
          Esta acción marcará el recaudo como conciliado con el módulo de contabilidad.
          El recaudo debe estar previamente registrado en el sistema contable.
        </AlertDescription>
      </Alert>

      {conciliarMutation.isError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            {conciliarMutation.error instanceof Error
              ? conciliarMutation.error.message
              : 'Error al conciliar el recaudo. Por favor, intente nuevamente.'}
          </AlertDescription>
        </Alert>
      )}

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Fecha de Conciliación */}
            <FormField
              control={form.control}
              name="fecha_conciliacion"
              render={({ field }) => (
                <FormItem className="md:col-span-2">
                  <FormLabel>Fecha de Conciliación *</FormLabel>
                  <Popover>
                    <PopoverTrigger asChild>
                      <FormControl>
                        <Button
                          variant="outline"
                          className={cn(
                            'w-full pl-3 text-left font-normal',
                            !field.value && 'text-muted-foreground'
                          )}
                        >
                          {field.value ? formatDate(field.value) : 'Seleccionar fecha'}
                          <CalendarIcon className="ml-auto h-4 w-4 opacity-50" />
                        </Button>
                      </FormControl>
                    </PopoverTrigger>
                    <PopoverContent className="w-auto p-0" align="start">
                      <Calendar
                        mode="single"
                        selected={field.value}
                        onSelect={field.onChange}
                        disabled={(date) => date > new Date() || date < new Date('1900-01-01')}
                        initialFocus
                      />
                    </PopoverContent>
                  </Popover>
                  <FormDescription>
                    Fecha en que se realizó la conciliación contable
                  </FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Número de Documento Contable */}
            <FormField
              control={form.control}
              name="numero_documento_contable"
              render={({ field }) => (
                <FormItem className="md:col-span-2">
                  <FormLabel>Número de Documento Contable</FormLabel>
                  <FormControl>
                    <Input
                      placeholder="Ej: COM-2025-001234"
                      {...field}
                    />
                  </FormControl>
                  <FormDescription>
                    Número del comprobante contable asociado (opcional)
                  </FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Observaciones */}
            <FormField
              control={form.control}
              name="observaciones"
              render={({ field }) => (
                <FormItem className="md:col-span-2">
                  <FormLabel>Observaciones</FormLabel>
                  <FormControl>
                    <Textarea
                      placeholder="Notas adicionales sobre la conciliación..."
                      className="resize-none"
                      rows={3}
                      {...field}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
          </div>

          <div className="flex justify-end gap-3 pt-4 border-t">
            <Button
              type="button"
              variant="outline"
              onClick={onClose}
              disabled={conciliarMutation.isPending}
            >
              Cancelar
            </Button>
            <Button type="submit" disabled={conciliarMutation.isPending}>
              {conciliarMutation.isPending && (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              )}
              Conciliar Recaudo
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}

export default ConciliarRecaudoForm
