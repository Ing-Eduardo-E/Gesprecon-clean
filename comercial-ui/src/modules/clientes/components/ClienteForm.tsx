import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { clienteSchema, type ClienteFormValues } from '../schemas/clienteSchema'
import type { Cliente } from '../types'

const TIPOS = ['CC','TI','PAS','CE','DNI','RUT','NIT','OTRO'] as const

const TIPO_LABEL: Record<string, string> = {
  CC: 'Cédula de ciudadanía', TI: 'Tarjeta de identidad',
  PAS: 'Pasaporte', CE: 'Cédula de extranjería',
  DNI: 'DNI', RUT: 'RUT', NIT: 'NIT', OTRO: 'Otro',
}

interface Props {
  defaultValues?: Partial<ClienteFormValues>
  cliente?:       Cliente
  onSubmit:       (values: ClienteFormValues) => void
  onCancel:       () => void
  isLoading?:     boolean
}

export function ClienteForm({ defaultValues, cliente, onSubmit, onCancel, isLoading }: Props) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ClienteFormValues>({
    resolver: zodResolver(clienteSchema),
    defaultValues: defaultValues ?? {
      tipo_identificacion:   cliente?.tipo_identificacion,
      numero_identificacion: cliente?.numero_identificacion ?? '',
      nombre:                cliente?.nombre ?? '',
      apellido:              cliente?.apellido ?? '',
      email:                 cliente?.email ?? '',
      telefono:              cliente?.telefono ?? '',
      direccion:             cliente?.direccion ?? '',
      municipio_codigo:      cliente?.municipio_codigo ?? '',
    },
  })

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
      {/* Tipo + número */}
      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-1">
          <label className="text-xs font-medium text-neutral-700">
            Tipo de identificación <span className="text-red-500">*</span>
          </label>
          <select
            {...register('tipo_identificacion')}
            className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
          >
            <option value="">Seleccionar…</option>
            {TIPOS.map((t) => (
              <option key={t} value={t}>{TIPO_LABEL[t]}</option>
            ))}
          </select>
          {errors.tipo_identificacion && (
            <p className="text-xs text-red-500">{errors.tipo_identificacion.message}</p>
          )}
        </div>

        <div className="space-y-1">
          <label className="text-xs font-medium text-neutral-700">
            Número de identificación <span className="text-red-500">*</span>
          </label>
          <input
            {...register('numero_identificacion')}
            className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
            placeholder="12345678"
          />
          {errors.numero_identificacion && (
            <p className="text-xs text-red-500">{errors.numero_identificacion.message}</p>
          )}
        </div>
      </div>

      {/* Nombre + Apellido */}
      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-1">
          <label className="text-xs font-medium text-neutral-700">
            Nombre <span className="text-red-500">*</span>
          </label>
          <input
            {...register('nombre')}
            className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
          />
          {errors.nombre && (
            <p className="text-xs text-red-500">{errors.nombre.message}</p>
          )}
        </div>

        <div className="space-y-1">
          <label className="text-xs font-medium text-neutral-700">Apellido</label>
          <input
            {...register('apellido')}
            className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
          />
        </div>
      </div>

      {/* Email + Teléfono */}
      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-1">
          <label className="text-xs font-medium text-neutral-700">Correo electrónico</label>
          <input
            type="email"
            {...register('email')}
            className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
          />
          {errors.email && (
            <p className="text-xs text-red-500">{errors.email.message}</p>
          )}
        </div>

        <div className="space-y-1">
          <label className="text-xs font-medium text-neutral-700">Teléfono</label>
          <input
            type="tel"
            {...register('telefono')}
            className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
          />
          {errors.telefono && (
            <p className="text-xs text-red-500">{errors.telefono.message}</p>
          )}
        </div>
      </div>

      {/* Dirección */}
      <div className="space-y-1">
        <label className="text-xs font-medium text-neutral-700">Dirección</label>
        <input
          {...register('direccion')}
          className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
        />
      </div>

      {/* Acciones */}
      <div className="flex justify-end gap-3 border-t border-neutral-200 pt-4">
        <button
          type="button"
          onClick={onCancel}
          className="rounded-md border border-neutral-300 px-4 py-2 text-sm font-medium text-neutral-700 hover:bg-neutral-50"
        >
          Cancelar
        </button>
        <button
          type="submit"
          disabled={isLoading}
          className="rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-60"
        >
          {isLoading ? 'Guardando…' : cliente ? 'Actualizar' : 'Crear cliente'}
        </button>
      </div>
    </form>
  )
}
