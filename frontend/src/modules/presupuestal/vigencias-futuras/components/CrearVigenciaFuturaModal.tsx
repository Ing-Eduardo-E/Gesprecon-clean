import React, { useEffect } from 'react'
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, Plus, Trash2, Info } from 'lucide-react'
import { useForm, useFieldArray, Controller } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod/v4'
import { useCrearVigenciaFutura } from '../hooks/useVigenciasFuturas'
import {
  TipoVigenciaFutura, LABELS_TIPO_VF,
  OrganismoAprobador, LABELS_ORGANISMO,
} from '../types/vigencia-futura.types'

const formatCurrency = (v: number): string =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(v)

const detalleSchema = z.object({
  anio: z.coerce.number().int().min(2024, 'Año inválido').max(2100, 'Año inválido'),
  valor: z.coerce.number().positive('El valor debe ser mayor a 0'),
})

const schema = z.object({
  tipo: z.enum(['ORDINARIA', 'EXCEPCIONAL'] as const),
  organismo_aprobador: z.enum([
    'CONFIS', 'CONSEJO_GOBIERNO', 'JUNTA_DIRECTIVA', 'CONCEJO_MUNICIPAL', 'ASAMBLEA_DEPARTAMENTAL',
  ] as const),
  vigencia_solicitud: z.coerce.number().int().min(2024),
  objeto: z.string().min(10, 'El objeto debe tener al menos 10 caracteres'),
  justificacion: z.string().min(10, 'La justificación debe tener al menos 10 caracteres'),
  valor_total: z.coerce.number().positive('El valor total debe ser mayor a 0'),
  valor_vigencia_actual: z.coerce.number().min(0, 'No puede ser negativo'),
  rubro: z.coerce.number().positive('Seleccione un rubro'),
  detalles: z.array(detalleSchema).min(1, 'Debe agregar al menos un detalle por año'),
})

type FormData = z.infer<typeof schema>

interface Props {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
  vigenciaActual?: number
}

export function CrearVigenciaFuturaModal({ isOpen, onClose, onSuccess, vigenciaActual }: Props) {
  const crearMutation = useCrearVigenciaFutura()

  const {
    register, handleSubmit, reset, control, watch, setValue,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      tipo: 'ORDINARIA',
      organismo_aprobador: 'CONFIS',
      vigencia_solicitud: vigenciaActual ?? new Date().getFullYear(),
      objeto: '',
      justificacion: '',
      valor_total: 0,
      valor_vigencia_actual: 0,
      rubro: 0,
      detalles: [{ anio: (vigenciaActual ?? new Date().getFullYear()) + 1, valor: 0 }],
    },
  })

  const { fields, append, remove } = useFieldArray({ control, name: 'detalles' })

  const watchDetalles = watch('detalles')
  const watchValorVigenciaActual = watch('valor_vigencia_actual')

  // Auto-calcular valor total
  useEffect(() => {
    const sumaDetalles = watchDetalles.reduce((acc, d) => acc + (Number(d.valor) || 0), 0)
    const valorActual = Number(watchValorVigenciaActual) || 0
    setValue('valor_total', valorActual + sumaDetalles)
  }, [watchDetalles, watchValorVigenciaActual, setValue])

  useEffect(() => {
    if (isOpen) {
      reset({
        tipo: 'ORDINARIA',
        organismo_aprobador: 'CONFIS',
        vigencia_solicitud: vigenciaActual ?? new Date().getFullYear(),
        objeto: '',
        justificacion: '',
        valor_total: 0,
        valor_vigencia_actual: 0,
        rubro: 0,
        detalles: [{ anio: (vigenciaActual ?? new Date().getFullYear()) + 1, valor: 0 }],
      })
    }
  }, [isOpen, vigenciaActual, reset])

  const onSubmit = async (data: FormData) => {
    try {
      await crearMutation.mutateAsync(data)
      reset()
      onSuccess?.()
      onClose()
    } catch { /* handled by hook */ }
  }

  const vigenciaSolicitud = watch('vigencia_solicitud')

  return (
    <Dialog open={isOpen} onOpenChange={(open) => { if (!open) { reset(); onClose() } }}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto bg-pres-bg-card border-pres-border">
        <DialogHeader>
          <DialogTitle className="text-pres-text">Nueva Vigencia Futura</DialogTitle>
          <DialogDescription className="text-pres-text-secondary">
            Solicitar autorización de vigencia futura presupuestal (Ley 819/2003).
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          {/* Tipo y organismo */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label className="text-pres-text">Tipo</Label>
              <Controller
                control={control}
                name="tipo"
                render={({ field }) => (
                  <Select value={field.value} onValueChange={field.onChange}>
                    <SelectTrigger className="bg-pres-bg border-pres-border">
                      <SelectValue placeholder="Seleccione tipo" />
                    </SelectTrigger>
                    <SelectContent>
                      {Object.entries(LABELS_TIPO_VF).map(([key, label]) => (
                        <SelectItem key={key} value={key}>{label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              />
              {errors.tipo && <p className="text-red-500 text-xs">{errors.tipo.message}</p>}
            </div>

            <div className="space-y-2">
              <Label className="text-pres-text">Organismo Aprobador</Label>
              <Controller
                control={control}
                name="organismo_aprobador"
                render={({ field }) => (
                  <Select value={field.value} onValueChange={field.onChange}>
                    <SelectTrigger className="bg-pres-bg border-pres-border">
                      <SelectValue placeholder="Seleccione organismo" />
                    </SelectTrigger>
                    <SelectContent>
                      {Object.entries(LABELS_ORGANISMO).map(([key, label]) => (
                        <SelectItem key={key} value={key}>{label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              />
              {errors.organismo_aprobador && <p className="text-red-500 text-xs">{errors.organismo_aprobador.message}</p>}
            </div>
          </div>

          {/* Vigencia y rubro */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label className="text-pres-text">Vigencia de Solicitud</Label>
              <Input type="number" {...register('vigencia_solicitud')} className="bg-pres-bg border-pres-border" />
              {errors.vigencia_solicitud && <p className="text-red-500 text-xs">{errors.vigencia_solicitud.message}</p>}
            </div>
            <div className="space-y-2">
              <Label className="text-pres-text">Rubro Presupuestal (ID)</Label>
              <Input type="number" {...register('rubro')} placeholder="ID del rubro" className="bg-pres-bg border-pres-border" />
              {errors.rubro && <p className="text-red-500 text-xs">{errors.rubro.message}</p>}
            </div>
          </div>

          {/* Objeto */}
          <div className="space-y-2">
            <Label className="text-pres-text">Objeto</Label>
            <Textarea {...register('objeto')} rows={2} placeholder="Descripción del objeto de la vigencia futura" className="bg-pres-bg border-pres-border" />
            {errors.objeto && <p className="text-red-500 text-xs">{errors.objeto.message}</p>}
          </div>

          {/* Justificación */}
          <div className="space-y-2">
            <Label className="text-pres-text">Justificación</Label>
            <Textarea {...register('justificacion')} rows={2} placeholder="Justificación técnica y económica" className="bg-pres-bg border-pres-border" />
            {errors.justificacion && <p className="text-red-500 text-xs">{errors.justificacion.message}</p>}
          </div>

          {/* Valor vigencia actual */}
          <div className="space-y-2">
            <Label className="text-pres-text">Valor Vigencia Actual</Label>
            <Input type="number" step="1" {...register('valor_vigencia_actual')} className="bg-pres-bg border-pres-border" />
            {errors.valor_vigencia_actual && <p className="text-red-500 text-xs">{errors.valor_vigencia_actual.message}</p>}
          </div>

          {/* Detalles por año */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <Label className="text-pres-text font-medium">Distribución por Año Futuro</Label>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => {
                  const lastAnio = fields.length > 0
                    ? watchDetalles[fields.length - 1]?.anio || vigenciaSolicitud
                    : vigenciaSolicitud
                  append({ anio: Number(lastAnio) + 1, valor: 0 })
                }}
              >
                <Plus className="h-4 w-4 mr-1" /> Agregar Año
              </Button>
            </div>

            {errors.detalles?.message && (
              <p className="text-red-500 text-xs">{errors.detalles.message}</p>
            )}

            {fields.map((field, index) => (
              <div key={field.id} className="flex items-end gap-3">
                <div className="flex-1 space-y-1">
                  <Label className="text-xs text-pres-text-secondary">Año</Label>
                  <Input type="number" {...register(`detalles.${index}.anio`)} className="bg-pres-bg border-pres-border" />
                  {errors.detalles?.[index]?.anio && (
                    <p className="text-red-500 text-xs">{errors.detalles[index].anio.message}</p>
                  )}
                </div>
                <div className="flex-1 space-y-1">
                  <Label className="text-xs text-pres-text-secondary">Valor</Label>
                  <Input type="number" step="1" {...register(`detalles.${index}.valor`)} className="bg-pres-bg border-pres-border" />
                  {errors.detalles?.[index]?.valor && (
                    <p className="text-red-500 text-xs">{errors.detalles[index].valor.message}</p>
                  )}
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={() => remove(index)}
                  disabled={fields.length <= 1}
                >
                  <Trash2 className="h-4 w-4 text-red-500" />
                </Button>
              </div>
            ))}
          </div>

          {/* Valor total calculado */}
          <Alert className="border-indigo-200 dark:border-indigo-800 bg-indigo-50 dark:bg-indigo-900/20">
            <Info className="h-4 w-4 text-indigo-600" />
            <AlertDescription className="text-indigo-700 dark:text-indigo-300">
              Valor total calculado: <strong>{formatCurrency(watch('valor_total'))}</strong>
            </AlertDescription>
          </Alert>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => { reset(); onClose() }}>
              Cancelar
            </Button>
            <Button type="submit" disabled={crearMutation.isPending}>
              {crearMutation.isPending && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
              Crear Solicitud
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
