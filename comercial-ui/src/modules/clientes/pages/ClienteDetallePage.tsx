import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Pencil } from 'lucide-react'
import { useObtenerCliente } from '../hooks/useObtenerCliente'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatFechaCol } from '@/shared/lib/format'
import { usePermiso } from '@/shared/hooks/usePermiso'

export function ClienteDetallePage() {
  const { id }   = useParams<{ id: string }>()
  const navigate = useNavigate()
  const puedeEditar = usePermiso('comercial.clientes.crear')

  const { data: cliente, isLoading, isError } = useObtenerCliente(id)

  if (isLoading) return <LoadingFallback text="Cargando cliente…" />

  if (isError || !cliente) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-sm text-red-700">
        No se pudo cargar el cliente. Verifica el ID e intenta de nuevo.
      </div>
    )
  }

  return (
    <div className="space-y-5">
      {/* Encabezado */}
      <div className="flex items-center gap-4">
        <button
          type="button"
          onClick={() => navigate(-1)}
          className="rounded-md p-2 text-neutral-500 hover:bg-neutral-100"
          aria-label="Volver"
        >
          <ArrowLeft className="h-5 w-5" />
        </button>
        <div className="flex-1">
          <h1 className="text-xl font-semibold text-neutral-900">
            {cliente.nombre} {cliente.apellido ?? ''}
          </h1>
          <p className="mt-0.5 text-sm text-neutral-500">
            {cliente.tipo_identificacion} {cliente.numero_identificacion}
          </p>
        </div>
        {puedeEditar && (
          <button
            type="button"
            onClick={() => navigate('/clientes', { state: { editarId: cliente.id } })}
            className="flex items-center gap-2 rounded-md border border-neutral-300 px-3 py-2 text-sm font-medium text-neutral-700 hover:bg-neutral-50"
          >
            <Pencil className="h-4 w-4" />
            Editar
          </button>
        )}
      </div>

      {/* Detalle */}
      <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white">
        <dl className="grid grid-cols-2 gap-x-8 gap-y-4 p-6 sm:grid-cols-3">
          <div>
            <dt className="text-xs font-medium text-neutral-500">Correo electrónico</dt>
            <dd className="mt-0.5 text-sm text-neutral-900">{cliente.email ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-neutral-500">Teléfono</dt>
            <dd className="mt-0.5 text-sm text-neutral-900">{cliente.telefono ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-neutral-500">Dirección</dt>
            <dd className="mt-0.5 text-sm text-neutral-900">{cliente.direccion ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-neutral-500">Municipio (DANE)</dt>
            <dd className="mt-0.5 text-sm text-neutral-900">{cliente.municipio_codigo ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-neutral-500">Estado</dt>
            <dd className="mt-0.5">
              <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${
                cliente.activo
                  ? 'bg-success-100 text-success-700'
                  : 'bg-neutral-100 text-neutral-500'
              }`}>
                {cliente.activo ? 'Activo' : 'Inactivo'}
              </span>
            </dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-neutral-500">Creado</dt>
            <dd className="mt-0.5 text-sm text-neutral-900">{formatFechaCol(cliente.created_at)}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-neutral-500">Actualizado</dt>
            <dd className="mt-0.5 text-sm text-neutral-900">{formatFechaCol(cliente.updated_at)}</dd>
          </div>
        </dl>
      </div>
    </div>
  )
}
