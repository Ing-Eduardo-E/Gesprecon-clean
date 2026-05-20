/**
 * Formulario para Editar Obligación Presupuestal
 * Solo permite editar OPs en estado ELABORADA
 * - Embebido en Dashboard
 * - Validación con react-hook-form + Zod
 * - Simplificado: sin campos de documento (se verifican en Contratación)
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
import { X, Save, Edit, AlertCircle } from 'lucide-react'
import { cn, gespreconTheme } from '@/lib/theme'
import { useState } from 'react'
import { toast } from 'sonner'
import { opService } from '../../services/op.service'
import type { EditarOPDTO, ObligacionPresupuestal } from '../../types/op.types'

// Schema de validación Zod (simplificado - sin campos de documento)
const editarOPSchema = z.object({
  objeto_obligacion: z.string()
    .min(10, 'El objeto debe tener al menos 10 caracteres')
    .max(500, 'El objeto no puede exceder 500 caracteres')
    .optional(),

  valor_total: z.preprocess(
    (val) => {
      if (val === '' || val === undefined || val === null) return undefined;
      return typeof val === 'string' ? parseFloat(val) : val;
    },
    z.number().positive('El valor debe ser positivo').optional()
  ),

  observaciones: z.string()
    .max(1000, 'Las observaciones no pueden exceder 1000 caracteres')
    .optional(),
})

type FormData = z.infer<typeof editarOPSchema>

interface EditarOPFormProps {
  op: ObligacionPresupuestal
  onBack: () => void
  onSuccess?: () => void
}

export const EditarOPForm: React.FC<EditarOPFormProps> = ({ op, onBack, onSuccess }) => {
  const [loading, setLoading] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormData>({
    // @ts-expect-error zodResolver Zod v4 compatibility
    resolver: zodResolver(editarOPSchema),
    defaultValues: {
      objeto_obligacion: op.concepto_obligacion || '',
      valor_total: parseFloat(String(op.valor_obligacion || 0)),
      observaciones: op.observaciones || '',
    }
  })

  const onSubmit = async (data: FormData) => {
    setLoading(true)

    try {
      const dto: EditarOPDTO = {
        op_id: op.id,
        objeto_obligacion: data.objeto_obligacion || undefined,
        valor_total: data.valor_total,
        observaciones: data.observaciones || undefined,
      }

      const result = await opService.editar(dto)

      toast.success('OP Actualizada', {
        description: `Obligación Presupuestal ${result.numero_op} actualizada correctamente`,
      })

      onSuccess?.()
      onBack()
    } catch (err) {
      const error = err as { response?: { data?: { message?: string; detail?: string } } }
      const errorMsg = error?.response?.data?.message ||
        error?.response?.data?.detail ||
        'Error al actualizar la Obligación Presupuestal'

      toast.error('Error al Actualizar', {
        description: errorMsg,
      })
    } finally {
      setLoading(false)
    }
  }

  // Validar que la OP pueda editarse
  if (op.estado !== 'ELABORADA') {
    return (
      <div className="space-y-6 bg-pres-bg min-h-screen p-6">
        <Card className="gesprecon-card-transparent border-0">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className={cn(gespreconTheme.text.title, "text-xl")}>
                Editar Obligación Presupuestal
              </CardTitle>
              <Button
                variant="ghost"
                size="sm"
                onClick={onBack}
                className="h-8 w-8 p-0"
              >
                <X className="h-4 w-4" />
              </Button>
            </div>
          </CardHeader>
        </Card>

        <Card className="bg-yellow-50 dark:bg-yellow-950/30 border-yellow-200 dark:border-yellow-800 transition-colors">
          <CardContent className="pt-6">
            <div className="flex items-start space-x-3">
              <AlertCircle className="w-5 h-5 text-yellow-600 dark:text-yellow-400 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-yellow-900 dark:text-yellow-200">No se puede editar</p>
                <p className="text-sm text-yellow-800 dark:text-yellow-300 mt-1">
                  Solo se pueden editar Obligaciones Presupuestales en estado ELABORADA.
                  Esta OP está en estado {op.estado}.
                </p>
                <Button
                  onClick={onBack}
                  className="mt-4"
                  variant="outline"
                >
                  Volver
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="space-y-6 bg-pres-bg min-h-screen p-6">
      {/* Header con botón cerrar */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 rounded-full bg-amber-500/20 flex items-center justify-center">
                <Edit className="w-5 h-5 text-amber-400" />
              </div>
              <CardTitle className={cn(gespreconTheme.text.title, "text-xl")}>
                Editar Obligación Presupuestal
              </CardTitle>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={onBack}
              className="h-8 w-8 p-0"
              type="button"
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
          <p className={gespreconTheme.text.description}>
            Modificar los datos de la OP {op.numero_op}
          </p>
        </CardHeader>
      </Card>

      {/* Información no editable */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <CardTitle className="text-lg">Información General</CardTitle>
        </CardHeader>
        <CardContent>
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
              <span className="font-medium text-pres-text-secondary">NIT:</span>
              <p className="text-pres-text">{op.beneficiario_nit}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Formulario */}
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Datos de la Obligación */}
        <Card className="gesprecon-card-transparent border-0">
          <CardHeader>
            <CardTitle className="text-lg">Datos de la Obligación</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="objeto_obligacion">Objeto de la Obligación</Label>
              <Textarea
                id="objeto_obligacion"
                {...register('objeto_obligacion')}
                rows={3}
              />
              {errors.objeto_obligacion && (
                <p className="text-sm text-red-500">{errors.objeto_obligacion.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="valor_total">Valor Total</Label>
              <Input
                id="valor_total"
                type="number"
                step="0.01"
                {...register('valor_total')}
              />
              {errors.valor_total && (
                <p className="text-sm text-red-500">{errors.valor_total.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="observaciones">Observaciones</Label>
              <Textarea
                id="observaciones"
                {...register('observaciones')}
                rows={2}
              />
              {errors.observaciones && (
                <p className="text-sm text-red-500">{errors.observaciones.message}</p>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Botones de acción */}
        <div className="flex justify-end space-x-3">
          <Button
            type="button"
            variant="outline"
            onClick={onBack}
            disabled={loading}
          >
            <X className="w-4 h-4 mr-2" />
            Cancelar
          </Button>
          <Button type="submit" disabled={loading}>
            <Save className="w-4 h-4 mr-2" />
            {loading ? 'Guardando...' : 'Guardar Cambios'}
          </Button>
        </div>
      </form>
    </div>
  )
}

export default EditarOPForm
