/**
 * Formulario para Causar Obligación Presupuestal
 * Transición: ELABORADA → CAUSADA
 * - Embebido en Dashboard
 * - Validación con react-hook-form + Zod
 * - Incluye botón cerrar (X)
 */
import React from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Check, AlertTriangle, XCircle } from 'lucide-react'
import { cn, gespreconTheme } from '@/lib/theme'
import { useCausarObligacion } from '@/modules/presupuestal/hooks/useObligaciones'
import type { ObligacionPresupuestal } from '../../types/op.types'
// Utilidades de fecha para evitar offset de timezone
import { toISODateString, getTodayISO } from '@/utils/dateUtils'

// Schema de validación Zod
const causarOPSchema = z.object({
  fecha_causacion: z.string()
    .regex(/^\d{4}-\d{2}-\d{2}$/, 'Formato de fecha inválido')
    .refine((val) => new Date(val) <= new Date(), 'La fecha no puede ser futura'),
  observaciones: z.string()
    .max(1000, 'Las observaciones no pueden exceder 1000 caracteres')
    .optional(),
})

type FormData = z.infer<typeof causarOPSchema>

interface CausarOPFormProps {
  op: ObligacionPresupuestal
  onBack: () => void
  onSuccess?: () => void
}

export const CausarOPForm: React.FC<CausarOPFormProps> = ({ op, onBack, onSuccess }) => {
  // ✅ Usar hook de React Query que invalida el caché automáticamente
  const causarMutation = useCausarObligacion()

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(causarOPSchema),
    defaultValues: {
      fecha_causacion: op.fecha_expedicion
        ? op.fecha_expedicion.toString()
        : getTodayISO(),
    }
  })

  const onSubmit = async (data: FormData) => {
    const fechaCausacion = toISODateString(data.fecha_causacion) ?? data.fecha_causacion

    causarMutation.mutate(
      {
        id: op.id,
        fecha_causacion: fechaCausacion,
        observaciones: data.observaciones
      },
      {
        onSuccess: () => {
          onSuccess?.()
          onBack()
        }
      }
    )
  }

  return (
    <div className="space-y-6 max-h-[80vh] overflow-y-auto pr-2 bg-pres-bg p-6 transition-colors">
      {/* Header */}
      <Card className="gesprecon-card-transparent border-0 sticky top-0 bg-pres-bg-card z-10 shadow-sm mb-4">
        <CardHeader>
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-full bg-green-500/20 flex items-center justify-center">
              <Check className="w-5 h-5 text-green-400" />
            </div>
            <CardTitle className={cn(gespreconTheme.text.title, "text-xl")}>
              Causar Obligación Presupuestal
            </CardTitle>
          </div>
          <p className={gespreconTheme.text.description}>
            Cambiar el estado de la OP de ELABORADA a CAUSADA
          </p>
        </CardHeader>
      </Card>

      {/* Información de la OP */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <CardTitle className="text-lg">Información de la OP</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="font-medium text-pres-text-secondary">Número OP:</span>
              <p className="text-pres-text">{op.numero_op}</p>
            </div>
            <div>
              <span className="font-medium text-pres-text-secondary">RP Origen:</span>
              <p className="text-pres-text">{op.numero_rp}</p>
            </div>
            <div>
              <span className="font-medium text-pres-text-secondary">Beneficiario:</span>
              <p className="text-pres-text">{op.beneficiario_nombre}</p>
            </div>
            <div>
              <span className="font-medium text-pres-text-secondary">Valor:</span>
              <p className="text-pres-text">${op.valor_total.toLocaleString('es-CO')}</p>
            </div>
            <div className="col-span-2">
              <span className="font-medium text-pres-text-secondary">Objeto:</span>
              <p className="text-pres-text text-sm">{op.objeto_obligacion}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Advertencia */}
      <Card className="bg-yellow-50 dark:bg-yellow-950/30 border-yellow-200 dark:border-yellow-800 transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-start space-x-3">
            <AlertTriangle className="w-5 h-5 text-yellow-600 dark:text-yellow-400 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-medium text-yellow-900 dark:text-yellow-200">Importante</p>
              <p className="text-sm text-yellow-800 dark:text-yellow-300 mt-1">
                Al causar esta OP, se reconocerá contablemente la obligación y quedará lista para el trámite de pago.
                Esta acción no puede revertirse.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Formulario */}
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6 pb-4">
        <Card className="gesprecon-card-transparent border-0">
          <CardHeader>
            <CardTitle className="text-lg">Datos de Causación</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="fecha_causacion">Fecha de Causación *</Label>
              <Input
                id="fecha_causacion"
                type="date"
                {...register('fecha_causacion')}
              />
              {errors.fecha_causacion && (
                <p className="text-sm text-red-500">{errors.fecha_causacion.message}</p>
              )}
              <p className="text-xs text-pres-text-muted">
                Fecha en la que se reconoce contablemente la obligación
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="observaciones">Observaciones</Label>
              <Textarea
                id="observaciones"
                {...register('observaciones')}
                placeholder="Observaciones adicionales sobre la causación (opcional)..."
                rows={3}
              />
              {errors.observaciones && (
                <p className="text-sm text-red-500">{errors.observaciones.message}</p>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Botones de acción - Sticky bottom para que siempre sean visibles */}
        <div className="flex justify-end space-x-3 sticky bottom-0 bg-pres-bg-card p-4 border-t border-pres-border-subtle shadow-lg -mx-2 transition-colors">
          <Button
            type="button"
            variant="outline"
            onClick={onBack}
            disabled={causarMutation.isPending}
          >
            <XCircle className="w-4 h-4 mr-2" />
            Cancelar
          </Button>
          <Button type="submit" disabled={causarMutation.isPending}>
            <Check className="w-4 h-4 mr-2" />
            {causarMutation.isPending ? 'Causando...' : 'Causar Obligación'}
          </Button>
        </div>
      </form>
    </div>
  )
}

export default CausarOPForm
