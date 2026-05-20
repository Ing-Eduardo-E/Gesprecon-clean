/**
 * EstampillasPage
 * Gestión de estampillas fiscales por entidad.
 * Cada entidad configura sus propias estampillas, tasas y cuentas contables.
 */

import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Stamp, Plus, Pencil, Trash2, Power, ChevronLeft } from 'lucide-react'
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
  useEstampillas,
  useCrearEstampilla,
  useActualizarEstampilla,
  useEliminarEstampilla,
  useToggleEstampilla,
} from '../hooks/useEstampillas'
import { configuracionColors } from '../styles/configuracion-classes'
import type { ConfigEstampilla, ConfigEstampillaPayload, BaseAplicacion } from '../types/estampilla.types'

// ── Helpers ──────────────────────────────────────────────────────────────────

const formatTasa = (tasa: string) => `${parseFloat(tasa).toFixed(4).replace(/\.?0+$/, '')}%`

const BASE_OPTIONS: { value: BaseAplicacion; label: string }[] = [
  { value: 'VALOR_PAGO',     label: 'Sobre valor del pago' },
  { value: 'VALOR_CONTRATO', label: 'Sobre valor del contrato' },
]

// ── Formulario ────────────────────────────────────────────────────────────────

interface EstampillaFormProps {
  initial?: Partial<ConfigEstampilla>
  onSubmit: (data: ConfigEstampillaPayload) => void
  onCancel: () => void
  loading: boolean
}

function EstampillaForm({ initial, onSubmit, onCancel, loading }: EstampillaFormProps) {
  const [nombre,          setNombre]         = useState(initial?.nombre          ?? '')
  const [descripcion,     setDescripcion]     = useState(initial?.descripcion     ?? '')
  const [tasa,            setTasa]            = useState(String(parseFloat(initial?.tasa ?? '0') || ''))
  const [baseAplicacion,  setBaseAplicacion]  = useState<BaseAplicacion>(
    initial?.base_aplicacion ?? 'VALOR_PAGO'
  )
  const [cuentaContable,  setCuentaContable]  = useState(
    initial?.cuenta_contable ? String(initial.cuenta_contable) : ''
  )

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      nombre,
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
          placeholder='Ej: ProUdenar, Adulto Mayor, ProCultura'
          required
          maxLength={100}
        />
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
            placeholder='Ej: 0.5, 2, 4'
            required
          />
          <p className='text-[10px] text-muted-foreground mt-1'>
            Ej: 0.5 = 0.5% · 2 = 2% · 4 = 4%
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
          placeholder='ID de la cuenta del PGC (subcuenta de 2440)'
        />
        <p className='text-[10px] text-muted-foreground mt-1'>
          Normalmente una subcuenta de 2440 — Impuestos, contribuciones y tasas por pagar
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
          {loading ? 'Guardando...' : initial?.id ? 'Guardar cambios' : 'Crear estampilla'}
        </Button>
      </DialogFooter>
    </form>
  )
}

// ── Página principal ──────────────────────────────────────────────────────────

export function EstampillasPage() {
  const navigate = useNavigate()
  const { data: estampillas = [], isLoading } = useEstampillas()
  const crearMutation     = useCrearEstampilla()
  const actualizarMutation = useActualizarEstampilla()
  const eliminarMutation  = useEliminarEstampilla()
  const toggleMutation    = useToggleEstampilla()

  const [modalOpen,   setModalOpen]   = useState(false)
  const [editTarget,  setEditTarget]  = useState<ConfigEstampilla | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<ConfigEstampilla | null>(null)

  const handleCreate = (data: ConfigEstampillaPayload) => {
    crearMutation.mutate(data, { onSuccess: () => setModalOpen(false) })
  }

  const handleEdit = (data: ConfigEstampillaPayload) => {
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

  const activas   = estampillas.filter((e) => e.activa).length
  const inactivas = estampillas.length - activas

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
          <Stamp className='h-5 w-5 text-white' />
        </div>
        <div className='flex-1'>
          <h1 className='text-xl font-bold text-foreground'>Estampillas Fiscales</h1>
          <p className='text-sm text-muted-foreground'>
            Configura las estampillas que aplican en los pagos de esta entidad
          </p>
        </div>
        <Button
          onClick={() => setModalOpen(true)}
          className={cn(configuracionColors.primary.gradient, 'text-white gap-2')}
        >
          <Plus className='h-4 w-4' />
          Nueva estampilla
        </Button>
      </div>

      {/* Métricas rápidas */}
      <div className='grid grid-cols-3 gap-4'>
        {[
          { label: 'Total',    value: estampillas.length, color: 'text-foreground' },
          { label: 'Activas',  value: activas,   color: 'text-emerald-500' },
          { label: 'Inactivas', value: inactivas, color: 'text-muted-foreground' },
        ].map(({ label, value, color }) => (
          <div key={label} className='rounded-lg border bg-card p-4 text-center'>
            <div className={cn('text-2xl font-bold', color)}>{value}</div>
            <div className='text-xs text-muted-foreground mt-1'>{label}</div>
          </div>
        ))}
      </div>

      {/* Lista */}
      <div className='rounded-lg border overflow-hidden'>
        {isLoading ? (
          <div className='flex items-center justify-center py-12'>
            <div className='h-6 w-6 animate-spin rounded-full border-4 border-emerald-500 border-r-transparent' />
          </div>
        ) : estampillas.length === 0 ? (
          <div className='flex flex-col items-center gap-3 py-12 text-muted-foreground'>
            <Stamp className='h-10 w-10 opacity-30' />
            <p className='text-sm'>No hay estampillas configuradas</p>
            <Button
              variant='outline'
              size='sm'
              onClick={() => setModalOpen(true)}
              className='gap-2'
            >
              <Plus className='h-3.5 w-3.5' />
              Crear primera estampilla
            </Button>
          </div>
        ) : (
          <table className='w-full text-sm'>
            <thead>
              <tr className='bg-muted/30 border-b'>
                {['NOMBRE', 'TASA', 'BASE', 'CUENTA', 'ESTADO', 'ACCIONES'].map((h) => (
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
              {estampillas.map((est) => (
                <tr key={est.id} className='border-b last:border-0 hover:bg-muted/20 transition-colors'>
                  <td className='px-4 py-3'>
                    <div className='font-semibold text-foreground'>{est.nombre}</div>
                    {est.descripcion && (
                      <div className='text-xs text-muted-foreground truncate max-w-[200px]'>
                        {est.descripcion}
                      </div>
                    )}
                  </td>
                  <td className='px-4 py-3 font-mono font-bold text-emerald-600 dark:text-emerald-400'>
                    {formatTasa(est.tasa)}
                  </td>
                  <td className='px-4 py-3 text-xs text-muted-foreground'>
                    {est.base_aplicacion_display}
                  </td>
                  <td className='px-4 py-3'>
                    {est.cuenta_codigo ? (
                      <span className='font-mono text-xs text-foreground'>{est.cuenta_codigo}</span>
                    ) : (
                      <span className='text-xs text-muted-foreground italic'>Sin asignar</span>
                    )}
                  </td>
                  <td className='px-4 py-3'>
                    <Badge
                      className={
                        est.activa
                          ? configuracionColors.estados.activo
                          : configuracionColors.estados.pendiente
                      }
                    >
                      {est.activa ? 'Activa' : 'Inactiva'}
                    </Badge>
                  </td>
                  <td className='px-4 py-3'>
                    <div className='flex items-center gap-1'>
                      <button
                        title={est.activa ? 'Desactivar' : 'Activar'}
                        onClick={() => toggleMutation.mutate(est.id)}
                        disabled={toggleMutation.isPending}
                        className={cn(
                          'p-1.5 rounded transition-colors',
                          est.activa
                            ? 'text-emerald-500 hover:bg-emerald-50 dark:hover:bg-emerald-950/30'
                            : 'text-muted-foreground hover:bg-muted'
                        )}
                      >
                        <Power className='h-3.5 w-3.5' />
                      </button>
                      <button
                        title='Editar'
                        onClick={() => setEditTarget(est)}
                        className='p-1.5 rounded text-muted-foreground hover:text-foreground hover:bg-muted transition-colors'
                      >
                        <Pencil className='h-3.5 w-3.5' />
                      </button>
                      <button
                        title='Eliminar'
                        onClick={() => setDeleteTarget(est)}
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
            <DialogTitle>Nueva estampilla fiscal</DialogTitle>
          </DialogHeader>
          <EstampillaForm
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
            <DialogTitle>Editar estampilla</DialogTitle>
          </DialogHeader>
          {editTarget && (
            <EstampillaForm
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
            <DialogTitle>Eliminar estampilla</DialogTitle>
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

export default EstampillasPage
