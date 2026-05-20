import { useConfiguracion } from '../hooks/useConfiguracion'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatCOP } from '@/shared/lib/format'

export default function ConfiguracionPage() {
  const { data, isLoading, isError } = useConfiguracion()

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Configuración de Nómina</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Parámetros base: salario mínimo, auxilio de transporte y porcentajes de aportes.
        </p>
      </div>

      {isLoading && <LoadingFallback text="Cargando configuración..." />}

      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Error al cargar la configuración. Intenta nuevamente.
        </div>
      )}

      {!isLoading && !isError && data && (
        <div className="grid gap-4 md:grid-cols-2">
          {/* Valores base */}
          <div className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm">
            <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-neutral-500">
              Valores base
            </h2>
            <dl className="space-y-2 text-sm">
              <div className="flex justify-between">
                <dt className="text-neutral-500">Salario mínimo</dt>
                <dd className="text-neutral-900">{formatCOP(data.salario_minimo)}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">Auxilio de transporte</dt>
                <dd className="text-neutral-900">{formatCOP(data.auxilio_transporte)}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">UVT</dt>
                <dd className="text-neutral-900">{formatCOP(data.uvt)}</dd>
              </div>
            </dl>
          </div>

          {/* Aportes empleado */}
          <div className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm">
            <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-neutral-500">
              Aportes empleado (%)
            </h2>
            <dl className="space-y-2 text-sm">
              <div className="flex justify-between">
                <dt className="text-neutral-500">Salud</dt>
                <dd className="text-neutral-900">{data.porcentaje_salud_empleado}%</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">Pensión</dt>
                <dd className="text-neutral-900">{data.porcentaje_pension_empleado}%</dd>
              </div>
              {data.porcentaje_fsp_solidaridad && (
                <div className="flex justify-between">
                  <dt className="text-neutral-500">Fondo solidaridad</dt>
                  <dd className="text-neutral-900">{data.porcentaje_fsp_solidaridad}%</dd>
                </div>
              )}
            </dl>
          </div>

          {/* Aportes empresa */}
          <div className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm md:col-span-2">
            <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-neutral-500">
              Aportes empresa (%)
            </h2>
            <dl className="grid grid-cols-2 gap-x-8 gap-y-2 text-sm sm:grid-cols-3">
              <div className="flex justify-between">
                <dt className="text-neutral-500">Salud</dt>
                <dd className="text-neutral-900">{data.porcentaje_salud_empresa}%</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">Pensión</dt>
                <dd className="text-neutral-900">{data.porcentaje_pension_empresa}%</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">ARL</dt>
                <dd className="text-neutral-900">{data.porcentaje_arl}%</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">Caja compensación</dt>
                <dd className="text-neutral-900">{data.porcentaje_caja}%</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">SENA</dt>
                <dd className="text-neutral-900">{data.porcentaje_sena}%</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">ICBF</dt>
                <dd className="text-neutral-900">{data.porcentaje_icbf}%</dd>
              </div>
            </dl>
          </div>
        </div>
      )}
    </div>
  )
}
