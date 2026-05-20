import { useState } from 'react'
import { useSimulador } from '../hooks/useSimulador'
import { formatCOP } from '@/shared/lib/format'
import type { SimuladorParams } from '../services/simuladorService'

const DEFAULT_PARAMS: SimuladorParams = {
  salario_basico: '',
  tipo_contrato: 'PLANTA',
  incluye_auxilio_transporte: true,
  horas_extras_diurnas: 0,
  horas_extras_nocturnas: 0,
  horas_recargo_nocturno: 0,
  dias_incapacidad: 0,
  otras_deducciones: '0',
}

export default function SimuladorPage() {
  const [params, setParams] = useState<SimuladorParams>(DEFAULT_PARAMS)
  const { mutate, data, isPending, isError, reset } = useSimulador()

  function handleChange(field: keyof SimuladorParams, value: string | boolean | number) {
    setParams((prev) => ({ ...prev, [field]: value }))
    reset()
  }

  function handleCalcular() {
    if (!params.salario_basico) return
    mutate(params)
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Simulador de Nómina</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Calcula devengados, deducciones y costo total de manera orientativa.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {/* Formulario */}
        <div className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm">
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-neutral-500">
            Parámetros
          </h2>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-neutral-700">
                Salario básico (COP)
              </label>
              <input
                type="number"
                className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm shadow-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                value={params.salario_basico}
                onChange={(e) => handleChange('salario_basico', e.target.value)}
                placeholder="1.300.000"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-neutral-700">Tipo de contrato</label>
              <select
                title="Tipo de contrato"
                className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm shadow-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                value={params.tipo_contrato}
                onChange={(e) => handleChange('tipo_contrato', e.target.value)}
              >
                <option value="PLANTA">Planta</option>
                <option value="CONTRATISTA">Contratista</option>
                <option value="PROVISIONAL">Provisional</option>
                <option value="LIBRE_NOMBRAMIENTO">Libre nombramiento</option>
                <option value="SUPERNUMERARIO">Supernumerario</option>
              </select>
            </div>

            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                id="auxilio"
                checked={params.incluye_auxilio_transporte}
                onChange={(e) => handleChange('incluye_auxilio_transporte', e.target.checked)}
                className="h-4 w-4 rounded border-neutral-300 text-primary-600 focus:ring-primary-500"
              />
              <label htmlFor="auxilio" className="text-sm text-neutral-700">
                Incluye auxilio de transporte
              </label>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-neutral-700">H.E. diurnas</label>
                <input
                  type="number"
                  title="H.E. diurnas"
                  className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm shadow-sm focus:border-primary-500 focus:outline-none"
                  value={params.horas_extras_diurnas ?? 0}
                  onChange={(e) => handleChange('horas_extras_diurnas', Number(e.target.value))}
                  min={0}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-neutral-700">H.E. nocturnas</label>
                <input
                  type="number"
                  title="H.E. nocturnas"
                  className="mt-1 block w-full rounded-md border border-neutral-300 px-3 py-2 text-sm shadow-sm focus:border-primary-500 focus:outline-none"
                  value={params.horas_extras_nocturnas ?? 0}
                  onChange={(e) => handleChange('horas_extras_nocturnas', Number(e.target.value))}
                  min={0}
                />
              </div>
            </div>

            <button
              onClick={handleCalcular}
              disabled={isPending || !params.salario_basico}
              className="w-full rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-primary-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {isPending ? 'Calculando…' : 'Calcular'}
            </button>

            {isError && (
              <p className="text-xs text-red-600">Error al calcular. Verifica los parámetros.</p>
            )}
          </div>
        </div>

        {/* Resultado */}
        <div className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm">
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-neutral-500">
            Resultado
          </h2>
          {!data ? (
            <p className="text-sm text-neutral-400">
              Ingresa los parámetros y presiona Calcular.
            </p>
          ) : (
            <dl className="space-y-2 text-sm">
              <div className="flex justify-between border-b border-neutral-100 pb-2">
                <dt className="text-neutral-500">Salario básico</dt>
                <dd className="text-neutral-900">{formatCOP(data.salario_basico)}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">Auxilio transporte</dt>
                <dd className="text-neutral-900">{formatCOP(data.auxilio_transporte)}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">Horas extras</dt>
                <dd className="text-neutral-900">{formatCOP(data.horas_extras)}</dd>
              </div>
              <div className="flex justify-between border-t border-neutral-200 pt-2 font-semibold">
                <dt className="text-neutral-700">Total devengado</dt>
                <dd className="text-green-700">{formatCOP(data.total_devengado)}</dd>
              </div>
              <div className="flex justify-between border-t border-neutral-100 pt-2">
                <dt className="text-neutral-500">Salud empleado</dt>
                <dd className="text-red-600">-{formatCOP(data.salud_empleado)}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">Pensión empleado</dt>
                <dd className="text-red-600">-{formatCOP(data.pension_empleado)}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-neutral-500">Retención fuente</dt>
                <dd className="text-red-600">-{formatCOP(data.retencion_fuente)}</dd>
              </div>
              <div className="flex justify-between font-semibold">
                <dt className="text-neutral-700">Total deducciones</dt>
                <dd className="text-red-700">-{formatCOP(data.total_deducciones)}</dd>
              </div>
              <div className="flex justify-between border-t-2 border-neutral-300 pt-2 text-base font-bold">
                <dt className="text-neutral-900">Neto a pagar</dt>
                <dd className="text-primary-700">{formatCOP(data.total_neto)}</dd>
              </div>
              <div className="mt-3 flex justify-between border-t border-neutral-100 pt-3 font-medium text-neutral-600">
                <dt>Costo total empresa</dt>
                <dd>{formatCOP(data.total_costo_empresa)}</dd>
              </div>
            </dl>
          )}
        </div>
      </div>
    </div>
  )
}
