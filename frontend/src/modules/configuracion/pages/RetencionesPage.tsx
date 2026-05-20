/**
 * RetencionesPage
 * Gestión de retenciones tributarias por entidad.
 * Cada entidad configura sus propias retenciones, tasas y cuentas contables.
 * Tipos: Renta (2436), ICA (2436), IVA/ReteIVA (2445), Timbre (2436), Otro.
 */

import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Receipt, Plus, Pencil, Trash2, Power, ChevronLeft } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button }  from '@/components/ui/button'
import { Badge }   from '@/components/ui/badge'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog'
import {
  useRetenciones,
  useCrearRetencion,
  useActualizarRetencion,
  useEliminarRetencion,
  useToggleRetencion,
} from '../hooks/useRetenciones'
import { configuracionColors } from '../styles/configuracion-classes'
import type { ConfigRetencion, ConfigRetencionPayload, BaseAplicacion, TipoRetencion } from '../types/retencion.types'

// ── Helpers ──────────────────────────────────────────────────────────────────

const formatTasa = (tasa: string) => `${parseFloat(tasa).toFixed(4).replace(/\.?0+$/, '')}%`

const BASE_OPTIONS: { value: BaseAplicacion; label: string }[] = [
  { value: 'VALOR_PAGO',     label: 'Sobre valor del pago' },
  { value: 'VALOR_CONTRATO', label: 'Sobre valor del contrato' },
]

const TIPO_OPTIONS: { value: TipoRetencion; label: string; cuenta: string }[] = [
  { value: 'RENTA',  label: 'Retención en la Fuente (Renta)',        cuenta: '2436' },
  { value: 'ICA',    label: 'Reteica (Industria y Comercio)',         cuenta: '2436' },
  { value: 'IVA',    label: 'ReteIVA (Impuesto al Valor Agregado)',   cuenta: '2445' },
  { value: 'TIMBRE', label: 'Impuesto de Timbre',                     cuenta: '2436' },
  { value: 'OTRO',   label: 'Otra retención tributaria',              cuenta: '—'    },
]

const TIPO_BADGE: Record<TipoRetencion, string> = {
  RENTA:  'bg-blue-100 text-blue-700 dark:bg-blue-950/40 dark:text-blue-300',
  ICA:    'bg-purple-100 text-purple-700 dark:bg-purple-950/40 dark:text-purple-300',
  IVA:    'bg-orange-100 text-orange-700 dark:bg-orange-950/40 dark:text-orange-300',
  TIMBRE: 'bg-rose-100 text-rose-700 dark:bg-rose-950/40 dark:text-rose-300',
  OTRO:   'bg-muted text-muted-foreground',
}

// ── Formulario ────────────────────────────────────────────────────────────────

interface RetencionFormProps {
  initial?: Partial<ConfigRetencion>
  onSubmit: (data: ConfigRetencionPayload) => void
  onCancel: () => void
  loading: boolean
}

function RetencionForm({ initial, onSubmit, onCancel, loading }: RetencionFormProps) {
  const [nombre,         setNombre]        = useState(initial?.nombre         ?? '')
  const [tipo,           setTipo]          = useState<TipoRetencion>(initial?.tipo ?? 'RENTA')
  const [descripcion,    setDescripcion]   = useState(initial?.descripcion    ?? '')
  const [tasa,           setTasa]          = useState(String(parseFloat(initial?.tasa ?? '0') || ''))
  const [baseAplicacion, setBaseAplicacion] = useState<BaseAplicacion>(
    initial?.base_aplicacion ?? 'VALOR_PAGO'
  )
  const [cuentaContable, setCuentaContable] = useState(
    initial?.cuenta_contable ? String(initial.cuenta_contable) : ''
  )

  const tipoSeleccionado = TIPO_OPTIONS.find((t) => t.value === tipo)

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      nombre,
      tipo,
      descripcion,
      tasa: parseFloat(tasa),
      base_aplicacion: baseAplicacion,
      cuenta_contable: cuentaContable ? Number(cuentaContable) : null,
    })
  }

  const labelCls = 'block text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-1'
  const inputCls = 'w-full rounded-md border border-border bg-background px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-500 transition'

  return (
    <form onSubmit={handleSubmit} className='space-y-4'>
      <div>
        <label className={labelCls}>Nombre *</label>
        <input
          className={inputCls}
          value={nombre}
          onChange={(e) => setNombre(e.target.value)}
          placeholder='Ej: Retención Renta Servicios, ReteICA Bogotá, ReteIVA'
          required
          maxLength={100}
        />
      </div>

      <div>
        <label className={labelCls}>Tipo de retención *</label>
        <select
          className={inputCls}
          value={tipo}
          onChange={(e) => setTipo(e.target.value as TipoRetencion)}
        >
          {TIPO_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>
        {tipoSeleccionado && (
          <p className='text-[10px] text-muted-foreground mt-1'>
            Cuenta contable típica: {tipoSeleccionado.cuenta}
          </p>
        )}
      </div>

      <div>
        <label className={labelCls}>Descripción</label>
        <input
          className={inputCls}
          value={descripcion}
          onChange={(e) => setDescripcion(e.target.value)}
          placeholder='Descripción opcional'
          maxLength={255}
        />
      </div>

      <div className='grid grid-cols-2 gap-3'>
        <div>
          <label className={labelCls}>Tasa (%) *</label>
          <input
            type='number'
            step='0.0001'
            min='0'
            max='100'
            className={inputCls}
            value={tasa}
            onChange={(e) => setTasa(e.target.value)}
            placeholder='Ej: 2.5, 0.5, 15'
            required
          />
          <p className='text-[10px] text-muted-foreground mt-1'>
            Ej: 2.5 = 2.5% · 15 = 15% (ReteIVA)
          </p>
        </div>

        <div>
          <label className={labelCls}>Base de aplicación *</label>
          <select
            className={inputCls}
            value={baseAplicacion}
            onChange={(e) => setBaseAplicacion(e.target.value as BaseAplicacion)}
          >
            {BASE_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
        </div>
      </div>

      <div>
        <label className={labelCls}>ID Cuenta contable (opcional)</label>
        <input
          type='number'
          className={inputCls}
          value={cuentaContable}
          onChange={(e) => setCuentaContable(e.target.value)}
          placeholder='ID de la cuenta del PGC'
        />
        <p className='text-[10px] text-muted-foreground mt-1'>
          2436 para Renta / ICA / Timbre · 2445 para ReteIVA
        </p>
      </div>

      <DialogFooter>
        <Button type='button' variant='outline' onClick={onCancel} disabled={loading}>
          Cancelar
        </Button>
        <Button
          type='submit'
          disabled={loading || !nombre || !tasa}
          className={cn(configuracionColors.primary.gradient, 'text-white')}
        >
          {loading ? 'Guardando...' : initial?.id ? 'Guardar cambios' : 'Crear retención'}
        </Button>
      </DialogFooter>
    </form>
  )
}

// ── Página principal ──────────────────────────────────────────────────────────

export function RetencionesPage() {
  const navigate = useNavigate()
  const { data: retenciones = [], isLoading } = useRetenciones()
  const crearMutation      = useCrearRetencion()
  const actualizarMutation = useActualizarRetencion()
  const eliminarMutation   = useEliminarRetencion()
  const toggleMutation     = useToggleRetencion()

  const [modalOpen,    setModalOpen]    = useState(false)
  const [editTarget,   setEditTarget]   = useState<ConfigRetencion | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<ConfigRetencion | null>(null)

  const handleCreate = (data: ConfigRetencionPayload) => {
    crearMutation.mutate(data, { onSuccess: () => setModalOpen(false) })
  }

  const handleEdit = (data: ConfigRetencionPayload) => {
    if (!editTarget) return
    actualizarMutation.mutate(
      { id: editTarget.id, payload: data },
      { onSuccess: () => setEditTarget(null) }
    )
  }

  const handleDelete = () => {
    if (!deleteTarget) return
    eliminarMutation.mutate(deleteTarget.id, { onSuccess: () => setDeleteTarget(null) })
  }

  const activas   = retenciones.filter((r) => r.activa).length
  const inactivas = retenciones.length - activas

  return (
    <div className='p-6 space-y-6'>
      {/* Header */}
      <div className='flex items-center gap-3'>
        <button
          onClick={() => navigate('/dashboard/configuracion')}
          className='text-muted-foreground hover:text-foreground transition-colors'
        >
          <ChevronLeft className='h-5 w-5' />
        </button>
        <div className={cn('h-10 w-10 rounded-xl flex items-center justify-center shrink-0', configuracionColors.moduleIcon)}>
          <Receipt className='h-5 w-5 text-white' />
        </div>
        <div className='flex-1'>
          <h1 className='text-xl font-bold text-foreground'>Retenciones Tributarias</h1>
          <p className='text-sm text-muted-foreground'>
            Configura las retenciones que se aplican automáticamente en los pagos de esta entidad
          </p>
        </div>
        <Button
          onClick={() => setModalOpen(true)}
          className={cn(configuracionColors.primary.gradient, 'text-white gap-2')}
        >
          <Plus className='h-4 w-4' />
          Nueva retención
        </Button>
      </div>

      {/* Métricas rápidas */}
      <div className='grid grid-cols-3 gap-4'>
        {[
          { label: 'Total',     value: retenciones.length, color: 'text-foreground' },
          { label: 'Activas',   value: activas,            color: 'text-emerald-500' },
          { label: 'Inactivas', value: inactivas,          color: 'text-muted-foreground' },
        ].map(({ label, value, color }) => (
          <div key={label} className='rounded-lg border bg-card p-4 text-center'>
            <div className={cn('text-2xl font-bold', color)}>{value}</div>
            <div className='text-xs text-muted-foreground mt-1'>{label}</div>
          </div>
        ))}
      </div>

      {/* Info contable */}
      <div className='rounded-lg border bg-muted/30 p-4 text-xs text-muted-foreground space-y-1'>
        <p className='font-semibold text-foreground'>Cuentas contables de referencia (RCP-CGN)</p>
        <p>· <strong>2436</strong> — Retención en la Fuente, ReteICA, Timbre</p>
        <p>· <strong>2445</strong> — ReteIVA (Impuesto al Valor Agregado)</p>
        <p>· Solo las retenciones <strong>activas</strong> con base <em>Sobre valor del pago</em> se aplican automáticamente al generar el asiento del PP.</p>
      </div>

      {/* Lista */}
      <div className='rounded-lg border overflow-hidden'>
        {isLoading ? (
          <div className='flex items-center justify-center py-12'>
            <div className='h-6 w-6 animate-spin rounded-full border-4 border-emerald-500 border-r-transparent' />
          </div>
        ) : retenciones.length === 0 ? (
          <div className='flex flex-col items-center gap-3 py-12 text-muted-foreground'>
            <Receipt className='h-10 w-10 opacity-30' />
            <p className='text-sm'>No hay retenciones configuradas</p>
            <Button
              variant='outline'
              size='sm'
              onClick={() => setModalOpen(true)}
              className='gap-2'
            >
              <Plus className='h-3.5 w-3.5' />
              Crear primera retención
            </Button>
          </div>
        ) : (
          <table className='w-full text-sm'>
            <thead>
              <tr className='bg-muted/30 border-b'>
                {['NOMBRE / TIPO', 'TASA', 'BASE', 'CUENTA', 'ESTADO', 'ACCIONES'].map((h) => (
                  <th
                    key={h}
                    className='px-4 py-3 text-left text-[10px] font-bold tracking-widest text-muted-foreground'
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {retenciones.map((ret) => (
                <tr key={ret.id} className='border-b last:border-0 hover:bg-muted/20 transition-colors'>
                  <td className='px-4 py-3'>
                    <div className='font-semibold text-foreground'>{ret.nombre}</div>
                    <Badge className={cn('mt-1 text-[10px] px-1.5 py-0', TIPO_BADGE[ret.tipo])}>
                      {ret.tipo_display}
                    </Badge>
                    {ret.descripcion && (
                      <div className='text-xs text-muted-foreground truncate max-w-[220px] mt-0.5'>
                        {ret.descripcion}
                      </div>
                    )}
                  </td>
                  <td className='px-4 py-3 font-mono font-bold text-emerald-600 dark:text-emerald-400'>
                    {formatTasa(ret.tasa)}
                  </td>
                  <td className='px-4 py-3 text-xs text-muted-foreground'>
                    {ret.base_aplicacion_display}
                  </td>
                  <td className='px-4 py-3'>
                    {ret.cuenta_codigo ? (
                      <span className='font-mono text-xs text-foreground'>{ret.cuenta_codigo}</span>
                    ) : (
                      <span className='text-xs text-muted-foreground italic'>Sin asignar</span>
                    )}
                  </td>
                  <td className='px-4 py-3'>
                    <Badge
                      className={
                        ret.activa
                          ? configuracionColors.estados.activo
                          : configuracionColors.estados.pendiente
                      }
                    >
                      {ret.activa ? 'Activa' : 'Inactiva'}
                    </Badge>
                  </td>
                  <td className='px-4 py-3'>
                    <div className='flex items-center gap-1'>
                      <button
                        title={ret.activa ? 'Desactivar' : 'Activar'}
                        onClick={() => toggleMutation.mutate(ret.id)}
                        disabled={toggleMutation.isPending}
                        className={cn(
                          'p-1.5 rounded transition-colors',
                          ret.activa
                            ? 'text-emerald-500 hover:bg-emerald-50 dark:hover:bg-emerald-950/30'
                            : 'text-muted-foreground hover:bg-muted'
                        )}
                      >
                        <Power className='h-3.5 w-3.5' />
                      </button>
                      <button
                        title='Editar'
                        onClick={() => setEditTarget(ret)}
                        className='p-1.5 rounded text-muted-foreground hover:text-foreground hover:bg-muted transition-colors'
                      >
                        <Pencil className='h-3.5 w-3.5' />
                      </button>
                      <button
                        title='Eliminar'
                        onClick={() => setDeleteTarget(ret)}
                        className='p-1.5 rounded text-muted-foreground hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-950/30 transition-colors'
                      >
                        <Trash2 className='h-3.5 w-3.5' />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Modal crear */}
      <Dialog open={modalOpen} onOpenChange={setModalOpen}>
        <DialogContent className='max-w-lg'>
          <DialogHeader>
            <DialogTitle>Nueva retención tributaria</DialogTitle>
          </DialogHeader>
          <RetencionForm
            onSubmit={handleCreate}
            onCancel={() => setModalOpen(false)}
            loading={crearMutation.isPending}
          />
        </DialogContent>
      </Dialog>

      {/* Modal editar */}
      <Dialog open={!!editTarget} onOpenChange={(o) => !o && setEditTarget(null)}>
        <DialogContent className='max-w-lg'>
          <DialogHeader>
            <DialogTitle>Editar retención</DialogTitle>
          </DialogHeader>
          {editTarget && (
            <RetencionForm
              initial={editTarget}
              onSubmit={handleEdit}
              onCancel={() => setEditTarget(null)}
              loading={actualizarMutation.isPending}
            />
          )}
        </DialogContent>
      </Dialog>

      {/* Confirm eliminar */}
      <Dialog open={!!deleteTarget} onOpenChange={(o) => !o && setDeleteTarget(null)}>
        <DialogContent className='max-w-sm'>
          <DialogHeader>
            <DialogTitle>Eliminar retención</DialogTitle>
          </DialogHeader>
          <p className='text-sm text-muted-foreground'>
            ¿Confirmas que deseas eliminar{' '}
            <strong className='text-foreground'>{deleteTarget?.nombre}</strong>?
            Esta acción no se puede deshacer.
          </p>
          <DialogFooter>
            <Button variant='outline' onClick={() => setDeleteTarget(null)}>
              Cancelar
            </Button>
            <Button
              variant='destructive'
              onClick={handleDelete}
              disabled={eliminarMutation.isPending}
            >
              {eliminarMutation.isPending ? 'Eliminando...' : 'Eliminar'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

export default RetencionesPage
