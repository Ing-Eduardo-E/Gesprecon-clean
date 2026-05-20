import { useNavigate } from 'react-router-dom'
import { useForm, useFieldArray, Controller } from 'react-hook-form'
import type { Resolver } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { PlusCircle, Trash2 } from 'lucide-react'
import { useCrearRP } from '../hooks/use-rps'
import type { CrearRPDto } from '../types'

const detalleSchema = z.object({
  cdp_id: z.string().min(1, 'Requerido'),
  rubro_id: z.string().min(1, 'Requerido'),
  valor: z.coerce.number({ message: 'Ingrese un valor' }).positive('Debe ser mayor a cero'),
})

const schema = z.object({
  fecha_expedicion: z.string().min(1, 'Requerida'),
  vigencia_id: z.string().min(1, 'Requerida'),
  beneficiario_id: z.string().optional(),
  objeto_contrato: z.string().optional(),
  observaciones: z.string().optional(),
  detalles: z.array(detalleSchema).min(1, 'Agregue al menos un rubro'),
})

type FormValues = z.infer<typeof schema>

export function CrearRPPage() {
  const navigate = useNavigate()
  const crear = useCrearRP()

  const {
    register,
    control,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema) as Resolver<FormValues>,
    defaultValues: { detalles: [{ cdp_id: '', rubro_id: '', valor: 0 }] },
  })

  const { fields, append, remove } = useFieldArray({ control, name: 'detalles' })

  function onSubmit(values: FormValues) {
    const dto: CrearRPDto = { ...values }
    crear.mutate(dto, { onSuccess: (rp) => navigate(`/registros/${rp.id}`) })
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Nuevo RP</h1>
        <p className="mt-0.5 text-sm text-neutral-500">Registro Presupuestal</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        <fieldset className="rounded-lg border border-neutral-200 bg-white p-6">
          <legend className="mb-4 text-sm font-semibold text-neutral-900">Datos generales</legend>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-neutral-700">
                Fecha de expedición *
              </label>
              <input
                type="date"
                {...register('fecha_expedicion')}
                className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
              {errors.fecha_expedicion && (
                <p className="mt-1 text-xs text-red-600">{errors.fecha_expedicion.message}</p>
              )}
            </div>
            <div>
              <label className="block text-sm font-medium text-neutral-700">
                Vigencia fiscal *
              </label>
              <input
                type="text"
                {...register('vigencia_id')}
                className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
              {errors.vigencia_id && (
                <p className="mt-1 text-xs text-red-600">{errors.vigencia_id.message}</p>
              )}
            </div>
            <div className="col-span-2">
              <label className="block text-sm font-medium text-neutral-700">Objeto contrato</label>
              <textarea
                rows={2}
                {...register('objeto_contrato')}
                className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>
          </div>
        </fieldset>

        <fieldset className="rounded-lg border border-neutral-200 bg-white p-6">
          <legend className="mb-4 text-sm font-semibold text-neutral-900">CDPs y Rubros</legend>
          <div className="space-y-3">
            {fields.map((field, index) => (
              <div key={field.id} className="grid grid-cols-3 gap-3 items-end">
                <div>
                  <label className="block text-xs font-medium text-neutral-600">CDP *</label>
                  <Controller
                    name={`detalles.${index}.cdp_id` as const}
                    control={control}
                    render={({ field: f }) => (
                      <input
                        {...f}
                        type="text"
                        placeholder="ID del CDP"
                        className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                      />
                    )}
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-neutral-600">Rubro *</label>
                  <Controller
                    name={`detalles.${index}.rubro_id` as const}
                    control={control}
                    render={({ field: f }) => (
                      <input
                        {...f}
                        type="text"
                        placeholder="ID del rubro"
                        className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                      />
                    )}
                  />
                </div>
                <div className="flex items-end gap-2">
                  <div className="flex-1">
                    <label className="block text-xs font-medium text-neutral-600">Valor *</label>
                    <Controller
                      name={`detalles.${index}.valor` as const}
                      control={control}
                      render={({ field: f }) => (
                        <input
                          type="number"
                          min={0}
                          aria-label="Valor"
                          value={f.value}
                          onChange={(e) => f.onChange(parseFloat(e.target.value) || 0)}
                          className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                        />
                      )}
                    />
                  </div>
                  <button
                    type="button"
                    aria-label="Eliminar rubro"
                    onClick={() => remove(index)}
                    disabled={fields.length === 1}
                    className="mb-0.5 rounded p-2 text-neutral-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-30"
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </div>
            ))}
            <button
              type="button"
              onClick={() => append({ cdp_id: '', rubro_id: '', valor: 0 })}
              className="inline-flex items-center gap-1 text-sm text-primary-600 hover:underline"
            >
              <PlusCircle className="h-4 w-4" />
              Agregar detalle
            </button>
          </div>
        </fieldset>

        <div className="flex justify-end gap-3">
          <button
            type="button"
            onClick={() => navigate('/registros')}
            className="rounded-md border border-neutral-300 px-4 py-2 text-sm hover:bg-neutral-50"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={crear.isPending}
            className="rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-50"
          >
            {crear.isPending ? 'Guardando…' : 'Crear RP'}
          </button>
        </div>
      </form>
    </div>
  )
}
