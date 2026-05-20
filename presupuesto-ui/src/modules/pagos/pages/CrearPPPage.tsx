import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useCrearPP } from '../hooks/use-pps'
import type { CrearPPDto } from '../types'

const schema = z.object({
  fecha_pago: z.string().min(1, 'Requerida'),
  vigencia_id: z.string().min(1, 'Requerida'),
  op_id: z.string().min(1, 'Requerida'),
  forma_pago: z.enum(['TRANSFERENCIA', 'CHEQUE', 'EFECTIVO']).optional(),
  banco: z.string().optional(),
  cuenta: z.string().optional(),
  observaciones: z.string().optional(),
})

type FormValues = z.infer<typeof schema>

export function CrearPPPage() {
  const navigate = useNavigate()
  const crear = useCrearPP()

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
  })

  function onSubmit(values: FormValues) {
    const dto: CrearPPDto = { ...values }
    crear.mutate(dto, { onSuccess: (pp) => navigate(`/pagos/${pp.id}`) })
  }

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Nuevo Pago</h1>
        <p className="mt-0.5 text-sm text-neutral-500">Pago Presupuestal (PP)</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        <fieldset className="rounded-lg border border-neutral-200 bg-white p-6">
          <legend className="mb-4 text-sm font-semibold text-neutral-900">Datos del pago</legend>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-neutral-700">Fecha de pago *</label>
              <input
                type="date"
                {...register('fecha_pago')}
                className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
              {errors.fecha_pago && (
                <p className="mt-1 text-xs text-red-600">{errors.fecha_pago.message}</p>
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
              <label className="block text-sm font-medium text-neutral-700">
                Obligación (OP) *
              </label>
              <input
                type="text"
                placeholder="ID de la OP"
                {...register('op_id')}
                className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
              {errors.op_id && (
                <p className="mt-1 text-xs text-red-600">{errors.op_id.message}</p>
              )}
            </div>
            <div>
              <label className="block text-sm font-medium text-neutral-700">Forma de pago</label>
              <select
                {...register('forma_pago')}
                className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                <option value="">— Seleccione —</option>
                <option value="TRANSFERENCIA">Transferencia</option>
                <option value="CHEQUE">Cheque</option>
                <option value="EFECTIVO">Efectivo</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-neutral-700">Banco</label>
              <input
                type="text"
                {...register('banco')}
                className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>
            <div className="col-span-2">
              <label className="block text-sm font-medium text-neutral-700">
                Número de cuenta
              </label>
              <input
                type="text"
                {...register('cuenta')}
                className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>
            <div className="col-span-2">
              <label className="block text-sm font-medium text-neutral-700">Observaciones</label>
              <textarea
                rows={3}
                {...register('observaciones')}
                className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>
          </div>
        </fieldset>

        <div className="flex justify-end gap-3">
          <button
            type="button"
            onClick={() => navigate('/pagos')}
            className="rounded-md border border-neutral-300 px-4 py-2 text-sm hover:bg-neutral-50"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={crear.isPending}
            className="rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-50"
          >
            {crear.isPending ? 'Guardando…' : 'Crear PP'}
          </button>
        </div>
      </form>
    </div>
  )
}
