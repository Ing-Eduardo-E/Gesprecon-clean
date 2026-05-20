import { useNavigate, useParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useObtenerRP, useEditarRP } from '../hooks/use-rps'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import type { EditarRPDto } from '../types'

const schema = z.object({
  fecha_expedicion: z.string().min(1, 'Requerida'),
  objeto_contrato: z.string().optional(),
  observaciones: z.string().optional(),
})

type FormValues = z.infer<typeof schema>

export function EditarRPPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { data: rp, isLoading } = useObtenerRP(id!)
  const editar = useEditarRP(id!)

  const { register, handleSubmit, formState: { errors } } = useForm<FormValues>({
    resolver: zodResolver(schema),
    values: rp
      ? {
          fecha_expedicion: rp.fecha_expedicion,
          objeto_contrato: rp.objeto_contrato ?? '',
          observaciones: rp.observaciones ?? '',
        }
      : undefined,
  })

  if (isLoading) return <LoadingFallback text="Cargando RP…" />
  if (!rp) return <p className="text-sm text-red-600">RP no encontrado.</p>

  if (rp.estado !== 'BORRADOR') {
    return (
      <div className="rounded-lg border border-yellow-200 bg-yellow-50 p-6 text-sm text-yellow-700">
        Solo los RPs en estado <strong>BORRADOR</strong> pueden editarse.{' '}
        <button onClick={() => navigate(-1)} className="underline">
          Volver
        </button>
      </div>
    )
  }

  function onSubmit(values: FormValues) {
    const dto: EditarRPDto = { ...values }
    editar.mutate(dto, { onSuccess: () => navigate(`/registros/${id}`) })
  }

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Editar RP</h1>
        <p className="mt-0.5 text-sm text-neutral-500">{rp.numero_rp}</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div className="rounded-lg border border-neutral-200 bg-white p-6 space-y-4">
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
            <label className="block text-sm font-medium text-neutral-700">Objeto contrato</label>
            <textarea
              rows={2}
              {...register('objeto_contrato')}
              className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-neutral-700">Observaciones</label>
            <textarea
              rows={2}
              {...register('observaciones')}
              className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>
        </div>

        <div className="flex justify-end gap-3">
          <button
            type="button"
            onClick={() => navigate(-1)}
            className="rounded-md border border-neutral-300 px-4 py-2 text-sm hover:bg-neutral-50"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={editar.isPending}
            className="rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-50"
          >
            {editar.isPending ? 'Guardando…' : 'Guardar cambios'}
          </button>
        </div>
      </form>
    </div>
  )
}
