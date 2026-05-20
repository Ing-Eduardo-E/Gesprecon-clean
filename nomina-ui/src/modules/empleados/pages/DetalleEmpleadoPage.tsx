import { useParams, Link } from 'react-router-dom'
import { useEmpleadoDetalle } from '../hooks/useEmpleadoDetalle'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate, formatCOP } from '@/shared/lib/format'

export default function DetalleEmpleadoPage() {
  const { id } = useParams<{ id: string }>()
  const empleadoId = Number(id ?? '0')
  const { data: empleado, isLoading, isError } = useEmpleadoDetalle(empleadoId)

  if (isLoading) return <LoadingFallback text="Cargando empleado..." />

  if (isError || !empleado) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        No se encontró el empleado o hubo un error al cargarlo.{' '}
        <Link to="/empleados" className="font-medium underline">
          Volver al listado
        </Link>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center gap-3">
        <Link to="/empleados" className="text-sm text-neutral-400 hover:text-neutral-600">
          ← Empleados
        </Link>
        <span className="text-neutral-300">/</span>
        <h1 className="text-xl font-semibold text-neutral-900">{empleado.nombre_completo}</h1>
        <span
          className={
            empleado.estado === 'ACTIVO'
              ? 'rounded-full bg-green-100 px-2 py-0.5 text-xs font-medium text-green-700'
              : 'rounded-full bg-neutral-100 px-2 py-0.5 text-xs font-medium text-neutral-500'
          }
        >
          {empleado.estado}
        </span>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {/* Datos personales */}
        <div className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm">
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-neutral-500">
            Datos personales
          </h2>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-neutral-500">Identificación</dt>
              <dd className="text-neutral-900">
                {empleado.tipo_identificacion}: {empleado.numero_identificacion}
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Fecha nacimiento</dt>
              <dd className="text-neutral-900">{formatDate(empleado.fecha_nacimiento)}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Correo</dt>
              <dd className="text-neutral-900">{empleado.correo ?? '—'}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Celular</dt>
              <dd className="text-neutral-900">{empleado.celular ?? '—'}</dd>
            </div>
          </dl>
        </div>

        {/* Datos laborales */}
        <div className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm">
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-neutral-500">
            Datos laborales
          </h2>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-neutral-500">Cargo</dt>
              <dd className="text-neutral-900">{empleado.cargo?.nombre ?? '—'}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Tipo contrato</dt>
              <dd className="text-neutral-900">{empleado.tipo_contrato}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Centro de costos</dt>
              <dd className="text-neutral-900">{empleado.centro_costos?.nombre ?? '—'}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Salario básico</dt>
              <dd className="text-neutral-900 font-medium">
                {formatCOP(empleado.salario_basico)}
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Fecha ingreso</dt>
              <dd className="text-neutral-900">{formatDate(empleado.fecha_ingreso)}</dd>
            </div>
            {empleado.fecha_retiro && (
              <div className="flex justify-between">
                <dt className="text-neutral-500">Fecha retiro</dt>
                <dd className="text-neutral-900">{formatDate(empleado.fecha_retiro)}</dd>
              </div>
            )}
          </dl>
        </div>
      </div>
    </div>
  )
}
