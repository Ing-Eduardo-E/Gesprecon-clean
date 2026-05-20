import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useListarNotas } from '../hooks/useNotas'
import { useCrearNota } from '../hooks/useCrearNota'
import { useNotasFiltrosStore } from '../stores/filtros-store'
import { notaSchema, type NotaFormValues } from '../schemas/notaSchema'
import type { EstadoDian, TipoNota } from '@/types'
import type { NotaDian } from '../types'
import { cn } from '@/shared/lib/cn'

const ESTADO_COLORS: Record<EstadoDian, string> = {
  PENDIENTE:      'bg-neutral-100 text-neutral-700',
  ENVIANDO:       'bg-blue-100 text-blue-700',
  EN_VALIDACION:  'bg-yellow-100 text-yellow-700',
  ACEPTADO:       'bg-green-100 text-green-700',
  RECHAZADO:      'bg-red-100 text-red-700',
  ANULADO:        'bg-neutral-200 text-neutral-500',
}

const TIPO_LABELS: Record<TipoNota, string> = {
  CREDITO: 'Nota crédito',
  DEBITO:  'Nota débito',
}

function NotaRow({ nota }: { nota: NotaDian }) {
  return (
    <tr className="border-b border-neutral-100 hover:bg-neutral-50">
      <td className="px-4 py-3 text-sm font-medium text-primary-600">
        <Link to={`/notas/${nota.id}`}>{nota.numero_nota}</Link>
      </td>
      <td className="px-4 py-3 text-sm text-neutral-700">
        <span className={cn('rounded px-2 py-0.5 text-xs font-medium',
          nota.tipo === 'CREDITO' ? 'bg-green-50 text-green-700' : 'bg-amber-50 text-amber-700'
        )}>
          {TIPO_LABELS[nota.tipo]}
        </span>
      </td>
      <td className="px-4 py-3 text-sm text-neutral-500 font-mono">{nota.documento_origen_numero}</td>
      <td className="px-4 py-3">
        <span className={cn('rounded px-2 py-0.5 text-xs font-medium', ESTADO_COLORS[nota.estado])}>
          {nota.estado}
        </span>
      </td>
      <td className="px-4 py-3 text-right text-sm font-medium text-neutral-700">
        {Number(nota.valor).toLocaleString('es-CO', {
          style: 'currency',
          currency: 'COP',
          maximumFractionDigits: 0,
        })}
      </td>
    </tr>
  )
}

function CrearNotaDialog({
  onClose,
  onCreated,
}: {
  onClose: () => void
  onCreated: () => void
}) {
  const crearNota = useCrearNota()
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<NotaFormValues>({ resolver: zodResolver(notaSchema) })

  const onSubmit = (values: NotaFormValues) => {
    crearNota.mutate(values, { onSuccess: onCreated })
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="w-full max-w-md rounded-xl border border-neutral-200 bg-white p-6 shadow-lg">
        <h3 className="mb-4 text-lg font-semibold text-neutral-900">Nueva nota</h3>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div>
            <label className="mb-1 block text-sm font-medium text-neutral-700">
              Tipo de nota
            </label>
            <select
              {...register('tipo')}
              className="w-full rounded border border-neutral-200 px-3 py-2 text-sm"
            >
              <option value="">Selecciona…</option>
              <option value="CREDITO">Nota crédito</option>
              <option value="DEBITO">Nota débito</option>
            </select>
            {errors.tipo && (
              <p className="mt-1 text-xs text-red-600">{errors.tipo.message}</p>
            )}
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-neutral-700">
              ID documento origen (UUID)
            </label>
            <input
              {...register('documento_origen_id')}
              type="text"
              placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
              className="w-full rounded border border-neutral-200 px-3 py-2 text-sm font-mono"
            />
            {errors.documento_origen_id && (
              <p className="mt-1 text-xs text-red-600">{errors.documento_origen_id.message}</p>
            )}
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-neutral-700">
              Valor (COP)
            </label>
            <input
              {...register('valor')}
              type="text"
              inputMode="decimal"
              placeholder="100000.00"
              className="w-full rounded border border-neutral-200 px-3 py-2 text-sm"
            />
            {errors.valor && (
              <p className="mt-1 text-xs text-red-600">{errors.valor.message}</p>
            )}
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-neutral-700">Motivo</label>
            <textarea
              {...register('motivo')}
              rows={3}
              className="w-full rounded border border-neutral-200 px-3 py-2 text-sm"
              placeholder="Describe el motivo de la nota (mín. 10 caracteres)…"
            />
            {errors.motivo && (
              <p className="mt-1 text-xs text-red-600">{errors.motivo.message}</p>
            )}
          </div>

          {crearNota.isError && (
            <p className="text-xs text-red-600">
              {crearNota.error?.detail ?? 'Error al crear la nota'}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-neutral-200 px-4 py-2 text-sm text-neutral-600 hover:bg-neutral-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={crearNota.isPending}
              className="rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-50"
            >
              {crearNota.isPending ? 'Creando...' : 'Crear nota'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default function NotasPage() {
  const { setFiltros, resetFiltros, ...filtros } = useNotasFiltrosStore()
  const { data, isLoading, isError } = useListarNotas(filtros)
  const [showDialog, setShowDialog] = useState(false)

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold text-neutral-900">Notas Crédito / Débito</h2>
          <p className="text-sm text-neutral-500">Gestión de notas DIAN</p>
        </div>
        <button
          type="button"
          onClick={() => setShowDialog(true)}
          className="flex items-center gap-2 rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700"
        >
          <Plus className="h-4 w-4" />
          Nueva nota
        </button>
      </div>

      <div className="flex flex-wrap gap-3 rounded-lg border border-neutral-200 bg-white p-3">
        <select
          aria-label="Tipo de nota"
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm"
          value={filtros.tipo ?? ''}
          onChange={(e) => setFiltros({ tipo: e.target.value as TipoNota | '' })}
        >
          <option value="">Todos los tipos</option>
          <option value="CREDITO">Nota crédito</option>
          <option value="DEBITO">Nota débito</option>
        </select>

        <select
          aria-label="Estado de la nota"
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm"
          value={filtros.estado ?? ''}
          onChange={(e) => setFiltros({ estado: e.target.value as EstadoDian | '' })}
        >
          <option value="">Todos los estados</option>
          {(['PENDIENTE', 'ENVIANDO', 'EN_VALIDACION', 'ACEPTADO', 'RECHAZADO', 'ANULADO'] as EstadoDian[]).map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>

        <button
          type="button"
          onClick={() => resetFiltros()}
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm text-neutral-500 hover:bg-neutral-50"
        >
          Limpiar
        </button>
      </div>

      {isError && (
        <div className="rounded border border-red-200 bg-red-50 p-4 text-sm text-red-600">
          Error al cargar las notas.
        </div>
      )}

      <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white">
        <table className="min-w-full">
          <thead>
            <tr className="border-b border-neutral-200 bg-neutral-50 text-left text-xs font-semibold uppercase tracking-wider text-neutral-500">
              <th className="px-4 py-3">Número</th>
              <th className="px-4 py-3">Tipo</th>
              <th className="px-4 py-3">Doc. Origen</th>
              <th className="px-4 py-3">Estado</th>
              <th className="px-4 py-3 text-right">Valor</th>
            </tr>
          </thead>
          <tbody>
            {isLoading
              ? Array.from({ length: 6 }).map((_, i) => (
                  <tr key={i} className="border-b border-neutral-100">
                    {Array.from({ length: 5 }).map((__, j) => (
                      <td key={j} className="px-4 py-3">
                        <div className="h-4 animate-pulse rounded bg-neutral-100" />
                      </td>
                    ))}
                  </tr>
                ))
              : data?.results.map((nota) => <NotaRow key={nota.id} nota={nota} />)}
          </tbody>
        </table>
        {data && data.count === 0 && !isLoading && (
          <p className="py-10 text-center text-sm text-neutral-400">Sin notas para los filtros seleccionados.</p>
        )}
      </div>

      {data && (
        <div className="flex items-center justify-between text-xs text-neutral-500">
          <span>{data.count} registros</span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={!data.previous}
              onClick={() => setFiltros({ page: (filtros.page ?? 1) - 1 })}
              className="rounded border px-3 py-1 disabled:opacity-40"
            >
              Anterior
            </button>
            <button
              type="button"
              disabled={!data.next}
              onClick={() => setFiltros({ page: (filtros.page ?? 1) + 1 })}
              className="rounded border px-3 py-1 disabled:opacity-40"
            >
              Siguiente
            </button>
          </div>
        </div>
      )}

      {showDialog && (
        <CrearNotaDialog
          onClose={() => setShowDialog(false)}
          onCreated={() => setShowDialog(false)}
        />
      )}
    </div>
  )
}
