/**
 * Formulario para Ajustar una Proyección de Ingreso
 * Permite modificar el valor proyectado con justificación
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
import { Loader2, AlertCircle, TrendingUp, TrendingDown } from 'lucide-react'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { useAjustarProyeccion } from '../../hooks/useProyeccionMutations'
import { formatCurrency } from '@/lib/utils'
import { logger } from '@/utils/logger'

interface AjustarProyeccionFormProps {
  proyeccionId: number
  rubroCodigo: string
  rubroNombre: string
  valorActual: number
  onClose: () => void
  onSuccess?: () => void
}

const ajustarProyeccionSchema = z.object({
  nuevo_valor: z.string()
    .min(1, 'El nuevo valor es obligatorio')
    .refine((val) => !isNaN(parseFloat(val)) && parseFloat(val) >= 0, {
      message: 'El valor debe ser un número positivo',
    }),
  justificacion: z.string()
    .min(20, 'La justificación debe tener al menos 20 caracteres')
    .max(500, 'La justificación no puede exceder 500 caracteres'),
})

type AjustarProyeccionFormData = z.infer<typeof ajustarProyeccionSchema>

export const AjustarProyeccionForm: React.FC<AjustarProyeccionFormProps> = ({
  proyeccionId,
  rubroCodigo,
  rubroNombre,
  valorActual,
  onClose,
  onSuccess,
}) => {
  const ajustarMutation = useAjustarProyeccion()

  const form = useForm<AjustarProyeccionFormData>({
    resolver: zodResolver(ajustarProyeccionSchema),
    defaultValues: {
      nuevo_valor: '',
      justificacion: '',
    },
  })

  const nuevoValor = form.watch('nuevo_valor')
  const nuevoValorNumerico = nuevoValor ? parseFloat(nuevoValor) : 0
  const diferencia = nuevoValorNumerico - valorActual
  const porcentajeCambio = valorActual > 0 ? (diferencia / valorActual) * 100 : 0
  const esIncremento = diferencia > 0
  const esDecremento = diferencia < 0

  const onSubmit = async (data: AjustarProyeccionFormData) => {
    const nuevoValorFinal = parseFloat(data.nuevo_valor)

    // Validar que el valor sea diferente
    if (nuevoValorFinal === valorActual) {
      form.setError('nuevo_valor', {
        message: 'El nuevo valor debe ser diferente al valor actual',
      })
      return
    }

    try {
      await ajustarMutation.mutateAsync({
        id: proyeccionId,
        dto: {
          valor_ajuste: nuevoValorFinal - valorActual,
          justificacion: data.justificacion,
        },
      })
      if (onSuccess) {
        onSuccess()
      }
      onClose()
    } catch (error) {
      logger.error('Error al ajustar proyección:', error)
    }
  }

  return (
    <div className="p-6 space-y-6 bg-pres-bg min-h-screen">
      <div>
        <h2 className="text-2xl font-bold text-pres-text">Ajustar Proyección de Ingreso</h2>
        <div className="mt-2 text-sm text-pres-text-secondary">
          <div>Rubro: <span className="font-mono font-semibold">{rubroCodigo}</span></div>
          <div className="text-xs text-pres-text-muted">{rubroNombre}</div>
        </div>
      </div>

      <Alert>
        <AlertCircle className="h-4 w-4" />
        <AlertTitle>Ajuste de Proyección</AlertTitle>
        <AlertDescription>
          Este ajuste modificará la proyección presupuestal para el rubro seleccionado.
          El cambio quedará registrado en el histórico de ajustes.
        </AlertDescription>
      </Alert>

      {ajustarMutation.isError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            {ajustarMutation.error instanceof Error
              ? ajustarMutation.error.message
              : 'Error al ajustar la proyección. Por favor, intente nuevamente.'}
          </AlertDescription>
        </Alert>
      )}

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
          {/* Valor Actual */}
          <div className="bg-pres-bg-inset p-4 rounded-lg border border-pres-border">
            <label className="text-sm font-medium text-pres-text-secondary">Valor Actual</label>
            <div className="text-2xl font-bold text-pres-text mt-1">
              {formatCurrency(valorActual)}
            </div>
          </div>

          {/* Nuevo Valor */}
          <FormField
            control={form.control}
            name="nuevo_valor"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Nuevo Valor Proyectado *</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    step="0.01"
                    placeholder="0.00"
                    {...field}
                  />
                </FormControl>
                <FormDescription>Nuevo monto proyectado para el rubro (COP)</FormDescription>
                <FormMessage />
              </FormItem>
            )}
          />

          {/* Indicador de Diferencia */}
          {nuevoValor && nuevoValorNumerico !== valorActual && (
            <div className={`p-4 rounded-lg border ${esIncremento ? 'bg-green-50 border-green-200' : 'bg-orange-50 border-orange-200'}`}>
              <div className="flex items-center gap-2">
                {esIncremento ? (
                  <TrendingUp className="h-5 w-5 text-green-600" />
                ) : (
                  <TrendingDown className="h-5 w-5 text-orange-600" />
                )}
                <div>
                  <div className="font-semibold text-sm">
                    {esIncremento ? 'Incremento' : 'Decremento'}:{' '}
                    <span className={esIncremento ? 'text-green-600' : 'text-orange-600'}>
                      {formatCurrency(Math.abs(diferencia))}
                    </span>
                  </div>
                  <div className="text-xs text-pres-text-secondary">
                    Variación: {porcentajeCambio.toFixed(2)}%
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Justificación */}
          <FormField
            control={form.control}
            name="justificacion"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Justificación del Ajuste *</FormLabel>
                <FormControl>
                  <Textarea
                    placeholder="Describa el motivo del ajuste a la proyección presupuestal..."
                    className="resize-none"
                    rows={5}
                    {...field}
                  />
                </FormControl>
                <FormDescription>
                  Mínimo 20 caracteres. Sea específico sobre las razones del ajuste.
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
              disabled={ajustarMutation.isPending}
            >
              Cancelar
            </Button>
            <Button type="submit" disabled={ajustarMutation.isPending}>
              {ajustarMutation.isPending && (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              )}
              Ajustar Proyección
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}

export default AjustarProyeccionForm
