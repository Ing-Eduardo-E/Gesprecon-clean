import { useNavigate, useParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useObtenerCDP, useEditarCDP } from '../hooks/use-cdps'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import type { EditarCDPDto } from '../types'

const schema = z.object({
  fecha_expedicion: z.string().min(1, 'Requerida'),
  observaciones: z.string().optional(),
})

type FormValues = z.infer<typeof schema>

export function EditarCDPPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { data: cdp, isLoading } = useObtenerCDP(id!)
  const editar = useEditarCDP(id!)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    values: cdp
      ? {
          fecha_expedicion: cdp.fecha_expedicion,
          observaciones: cdp.observaciones ?? '',
        }
      : undefined,
  })

  if (isLoading) return <LoadingFallback text="Cargando CDP…" />
  if (!cdp) return <p className="text-sm text-red-600">CDP no encontrado.</p>

  if (cdp.estado !== 'ELABORADO') {
    return (
      <div className="rounded-lg border border-yellow-200 bg-yellow-50 p-6 text-sm text-yellow-700">
        Solo los CDPs en estado <strong>ELABORADO</strong> pueden editarse.
        <button
          onClick={() => navigate(-1)}
          className="ml-2 underline"
        >
          Volver
        </button>
      </div>
    )
  }

  function onSubmit(values: FormValues) {
    const dto: EditarCDPDto = {
      fecha_expedicion: values.fecha_expedicion,
      observaciones: values.observaciones,
    }
    editar.mutate(dto, {
      onSuccess: () => navigate(`/disponibilidades/${id}`),
    })
  }

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Editar CDP</h1>
        <p className="mt-0.5 text-sm text-neutral-500">{cdp.numero_cdp}</p>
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
            <label className="block text-sm font-medium text-neutral-700">Observaciones</label>
            <textarea
              rows={3}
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
