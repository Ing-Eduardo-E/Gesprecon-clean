/**
 * Formulario para Anular Obligación Presupuestal
 * Transición: ELABORADA/CAUSADA → ANULADA
 * - Embebido en Dashboard
 * - Validación con react-hook-form + Zod
 * - Incluye botón cerrar (X)
 * - Requiere motivo de anulación (min 10 caracteres)
 * - Diseño compacto con scroll interno
 */
import React from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'

import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Ban, AlertTriangle, FileText, Info, XCircle } from 'lucide-react'
import { cn, gespreconTheme } from '@/lib/theme'
import { useAnularObligacion } from '@/modules/presupuestal/hooks/useObligaciones'
import type { ObligacionPresupuestal } from '../../types/op.types'

// Schema de validación Zod
const anularOPSchema = z.object({
  motivo_anulacion: z.string()
    .min(10, 'El motivo debe tener al menos 10 caracteres')
    .max(1000, 'El motivo no puede exceder 1000 caracteres'),
})

type FormData = z.infer<typeof anularOPSchema>

interface AnularOPFormProps {
  op: ObligacionPresupuestal
  onBack: () => void
  onSuccess?: () => void
}

export const AnularOPForm: React.FC<AnularOPFormProps> = ({ op, onBack, onSuccess }) => {
  // ✅ Usar hook de React Query que invalida el caché automáticamente
  const anularMutation = useAnularObligacion()

  const {
    register,
    handleSubmit,
    formState: { errors },
    watch,
  } = useForm<FormData>({
    resolver: zodResolver(anularOPSchema),
  })

  const motivoLength = watch('motivo_anulacion')?.length || 0

  const onSubmit = async (data: FormData) => {
    anularMutation.mutate(
      { id: op.id, motivo: data.motivo_anulacion },
      {
        onSuccess: () => {
          onSuccess?.()
          onBack()
        }
      }
    )
  }

  return (
    <div className="flex flex-col h-full max-h-[85vh] bg-pres-bg transition-colors">
      {/* Header fijo */}
      <div className="flex-shrink-0 border-b border-pres-border bg-gradient-to-r from-red-50 dark:from-red-950/30 to-white dark:to-pres-bg-card p-4 rounded-t-lg">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-red-500 to-red-600 flex items-center justify-center shadow-lg shadow-red-500/20">
            <Ban className="w-5 h-5 text-white" />
          </div>
          <div>
            <h2 className={cn(gespreconTheme.text.title, "text-lg text-red-700 dark:text-red-400")}>
              Anular Obligación Presupuestal
            </h2>
            <p className="text-xs text-pres-text-muted">
              Cancelar OP por causas legales o administrativas
            </p>
          </div>
        </div>
      </div>

      {/* Contenido con scroll */}
      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-4">
        {/* Información de la OP - Compacta */}
        <div className="grid grid-cols-2 gap-x-4 gap-y-2 p-3 bg-pres-bg-inset rounded-lg border border-pres-border-subtle">
          <div className="flex items-center gap-2">
            <FileText className="w-4 h-4 text-gray-400 dark:text-gray-500" />
            <div>
              <span className="text-xs text-pres-text-muted">Número OP</span>
              <p className="text-sm font-semibold text-pres-text">{op.numero_op}</p>
            </div>
          </div>
          <div>
            <span className="text-xs text-pres-text-muted">Estado</span>
            <p>
              <span className={cn(
                "inline-block px-2 py-0.5 rounded text-xs font-medium",
                op.estado === 'ELABORADA' ? 'bg-blue-100 dark:bg-blue-900/40 text-blue-700 dark:text-blue-300' :
                  op.estado === 'CAUSADA' ? 'bg-green-100 dark:bg-green-900/40 text-green-700 dark:text-green-300' :
                    'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300'
              )}>
                {op.estado}
              </span>
            </p>
          </div>
          <div>
            <span className="text-xs text-pres-text-muted">RP Origen</span>
            <p className="text-sm font-medium text-gray-800 dark:text-gray-200">{op.numero_rp}</p>
          </div>
          <div>
            <span className="text-xs text-pres-text-muted">Valor</span>
            <p className="text-sm font-bold text-pres-text">${op.valor_total.toLocaleString('es-CO')}</p>
          </div>
          <div className="col-span-2">
            <span className="text-xs text-pres-text-muted">Beneficiario</span>
            <p className="text-sm text-gray-800 dark:text-gray-200">{op.beneficiario_nombre}</p>
            <p className="text-xs text-pres-text-muted">NIT: {op.beneficiario_nit}</p>
          </div>
          <div className="col-span-2 pt-1 border-t border-pres-border">
            <span className="text-xs text-pres-text-muted">Objeto</span>
            <p className="text-xs text-gray-700 dark:text-gray-300 line-clamp-2">{op.objeto_obligacion}</p>
          </div>
        </div>

        {/* Advertencia compacta */}
        <div className="bg-gradient-to-r from-red-100 to-red-50 rounded-lg p-3 border border-red-200 dark:border-red-800">
          <div className="flex gap-2">
            <AlertTriangle className="w-5 h-5 text-red-600 flex-shrink-0" />
            <div className="flex-1 min-w-0">
              <p className="text-sm font-bold text-red-800 dark:text-red-300 flex items-center gap-1">
                ⚠️ Acción Irreversible
              </p>
              <ul className="text-xs text-red-700 dark:text-red-400 mt-1 space-y-0.5 ml-3 list-disc">
                <li>Esta acción NO puede revertirse</li>
                <li>La OP quedará marcada como ANULADA</li>
                <li>El saldo del RP se liberará automáticamente</li>
                <li>Quedará registrada en auditoría</li>
              </ul>
            </div>
          </div>
        </div>

        {/* Formulario */}
        <form onSubmit={handleSubmit(onSubmit)} id="anular-op-form" className="space-y-3">
          <div className="space-y-2">
            <Label htmlFor="motivo_anulacion" className="text-sm font-semibold flex items-center gap-1">
              <Info className="w-3.5 h-3.5" />
              Justificación de la Anulación *
            </Label>
            <Textarea
              id="motivo_anulacion"
              {...register('motivo_anulacion')}
              placeholder="Describa en detalle las razones legales o administrativas para anular esta obligación presupuestal..."
              rows={4}
              className={cn(
                "text-sm resize-none transition-all",
                errors.motivo_anulacion
                  ? "border-red-400 focus:ring-red-500"
                  : "focus:ring-blue-500"
              )}
            />
            <div className="flex justify-between items-center">
              {errors.motivo_anulacion ? (
                <p className="text-xs text-red-500">{errors.motivo_anulacion.message}</p>
              ) : (
                <p className="text-xs text-gray-400 dark:text-gray-500">Mínimo 10 caracteres</p>
              )}
              <span className={cn(
                "text-xs",
                motivoLength < 10 ? "text-gray-400 dark:text-gray-500" : "text-green-600"
              )}>
                {motivoLength}/1000
              </span>
            </div>
          </div>

          {/* Ejemplos colapsados */}
          <details className="group">
            <summary className="cursor-pointer text-xs text-blue-600 hover:text-blue-800 font-medium flex items-center gap-1">
              <span className="group-open:rotate-90 transition-transform">▶</span>
              Ver ejemplos de motivos válidos
            </summary>
            <div className="mt-2 bg-blue-50 dark:bg-blue-950/30 rounded-lg p-2.5 border border-blue-100 dark:border-blue-900">
              <ul className="text-xs text-blue-800 dark:text-blue-300 space-y-0.5 ml-4 list-disc">
                <li>Incumplimiento contractual del proveedor</li>
                <li>Rechazo de bienes o servicios por no cumplir especificaciones</li>
                <li>Modificación presupuestal aprobada por autoridad competente</li>
                <li>Decisión judicial o administrativa que ordena anulación</li>
                <li>Error en constitución de la obligación</li>
              </ul>
            </div>
          </details>

          {/* Confirmación */}
          <div className="bg-red-50 dark:bg-red-950/30 rounded-lg p-3 border border-red-200 dark:border-red-800">
            <label className="flex items-start gap-2 cursor-pointer group">
              <input
                type="checkbox"
                id="confirmacion"
                required
                className="mt-0.5 w-4 h-4 text-red-600 rounded focus:ring-red-500 border-red-300 dark:border-red-700"
              />
              <span className="text-xs text-red-800 dark:text-red-300 group-hover:text-red-900 dark:group-hover:text-red-200">
                <strong>Confirmo</strong> que he revisado la información y entiendo que esta acción es <strong>irreversible</strong>
              </span>
            </label>
          </div>
        </form>
      </div>

      {/* Footer fijo con botones */}
      <div className="flex-shrink-0 border-t border-pres-border bg-pres-bg-inset p-4 rounded-b-lg">
        <div className="flex justify-end gap-3">
          <Button
            type="button"
            variant="outline"
            onClick={onBack}
            disabled={anularMutation.isPending}
            className="min-w-[100px]"
          >
            <XCircle className="w-4 h-4 mr-2" />
            Cancelar
          </Button>
          <Button
            type="submit"
            form="anular-op-form"
            disabled={anularMutation.isPending}
            className="min-w-[140px] bg-gradient-to-r from-red-600 to-red-700 hover:from-red-700 hover:to-red-800 shadow-lg shadow-red-500/20"
          >
            <Ban className="w-4 h-4 mr-2" />
            {anularMutation.isPending ? 'Anulando...' : 'Anular OP'}
          </Button>
        </div>
      </div>
    </div>
  )
}

export default AnularOPForm
