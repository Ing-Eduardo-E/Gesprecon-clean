/**
 * SoportesContablesPage
 * CRUD de soportes contables (documentos fuente) según RCP-CGN.
 * GET /soportes/?vigencia=, POST /soportes/, PATCH /soportes/{id}/, DELETE /soportes/{id}/
 */

import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import api from '@/services/api'
import { getTodayISO } from '@/utils/dateUtils'

const CONT_API = '/contabilidad'

const TIPO_OPTIONS = [
  { value: 'FACTURA', label: 'Factura de Compra/Venta' },
  { value: 'CUENTA_COBRO', label: 'Cuenta de Cobro' },
  { value: 'ORDEN_COMPRA', label: 'Orden de Compra/Servicio' },
  { value: 'CONTRATO', label: 'Contrato' },
  { value: 'NOMINA', label: 'Liquidación de Nómina' },
  { value: 'EXTRACTO', label: 'Extracto Bancario' },
  { value: 'ACTA', label: 'Acta' },
  { value: 'RESOLUCION', label: 'Resolución' },
  { value: 'RECIBO_PAGO', label: 'Recibo de Pago' },
  { value: 'EGRESO', label: 'Comprobante de Egreso' },
  { value: 'INGRESO', label: 'Comprobante de Ingreso' },
  { value: 'OTRO', label: 'Otro Documento' },
]

const formatCOP = (v: number | string) => {
  const n = typeof v === 'string' ? parseFloat(v) : v
  if (isNaN(n)) return '$0'
  return n.toLocaleString('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 })
}

interface Soporte {
  id: number
  tipo: string
  tipo_display: string
  numero: string
  fecha: string
  descripcion: string
  descripcion_tercero: string
  valor_total: string
  vigencia: number
  comprobante: number | null
}

interface FormData {
  tipo: string
  numero: string
  fecha: string
  descripcion: string
  descripcion_tercero: string
  valor_total: number | ''
  vigencia: number
}

const makeEmpty = (anio: number): FormData => ({
  tipo: 'FACTURA',
  numero: '',
  fecha: getTodayISO(),
  descripcion: '',
  descripcion_tercero: '',
  valor_total: '',
  vigencia: anio,
})

const CLS = {
  card:  'bg-neutral-900 border border-neutral-800 rounded-lg',
  input: 'w-full bg-[#0F0F0F] border border-neutral-800 rounded px-2.5 py-1.5 text-[13px] text-neutral-200 outline-none focus:border-orange-400 transition-colors',
  label: 'block text-[11px] font-semibold mb-1 text-neutral-500 uppercase tracking-[0.05em]',
}

const SoportesContablesPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const anio = vigenciaActual?.anio ?? new Date().getFullYear()

  const [lista, setLista] = useState<Soporte[]>([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editId, setEditId] = useState<number | null>(null)
  const [form, setForm] = useState<FormData>(makeEmpty(anio))
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState<number | null>(null)

  const cargar = async () => {
    setLoading(true)
    try {
      const { data } = await api.get(`${CONT_API}/soportes/?vigencia=${anio}`)
      setLista(Array.isArray(data) ? data : (data.results ?? []))
    } catch {
      toast.error('Error al cargar los soportes')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { cargar() }, [anio]) // eslint-disable-line react-hooks/exhaustive-deps

  const set = (field: keyof FormData, value: string | number) => {
    setForm((prev) => ({ ...prev, [field]: value }))
  }

  const openNew = () => {
    setForm(makeEmpty(anio))
    setEditId(null)
    setShowForm(true)
  }

  const openEdit = (s: Soporte) => {
    setForm({
      tipo: s.tipo,
      numero: s.numero,
      fecha: s.fecha,
      descripcion: s.descripcion,
      descripcion_tercero: s.descripcion_tercero || '',
      valor_total: parseFloat(s.valor_total) || '',
      vigencia: s.vigencia,
    })
    setEditId(s.id)
    setShowForm(true)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.numero.trim()) { toast.error('El número es obligatorio'); return }
    if (!form.descripcion.trim()) { toast.error('La descripción es obligatoria'); return }
    if (!form.fecha) { toast.error('La fecha es obligatoria'); return }
    setSaving(true)
    try {
      if (editId) {
        await api.patch(`${CONT_API}/soportes/${editId}/`, form)
        toast.success('Soporte actualizado')
      } else {
        await api.post(`${CONT_API}/soportes/`, form)
        toast.success('Soporte creado')
      }
      setShowForm(false)
      await cargar()
    } catch {
      toast.error('Error al guardar el soporte')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (id: number) => {
    if (!confirm('¿Eliminar este soporte contable?')) return
    setDeleting(id)
    try {
      await api.delete(`${CONT_API}/soportes/${id}/`)
      toast.success('Soporte eliminado')
      await cargar()
    } catch {
      toast.error('Error al eliminar el soporte')
    } finally {
      setDeleting(null)
    }
  }

  return (
    <div className="p-6 text-neutral-200 space-y-6 max-w-5xl">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="h-3 w-3 rounded-full inline-block bg-orange-400" />
            <span className="font-mono text-[10px] font-bold tracking-widest text-orange-400">
              CONTABILIDAD / SOPORTES
            </span>
          </div>
          <h1 className="text-2xl font-black text-white">
            Soportes Contables
          </h1>
          <p className="text-sm mt-1 text-neutral-500">
            Documentos fuente: facturas, contratos, nóminas y más — Vigencia {anio}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={openNew}
            className="text-xs px-4 py-1.5 rounded font-bold bg-orange-400 text-neutral-950"
          >
            + Nuevo Soporte
          </button>
          <button
            onClick={() => navigate('/dashboard/contabilidad')}
            className="text-xs px-3 py-1.5 rounded border border-neutral-800 text-neutral-500"
          >
            ← Volver
          </button>
        </div>
      </div>

      {/* Form Panel */}
      {showForm && (
        <div className={`${CLS.card} p-5`}>
          <h2 className="font-bold text-sm mb-4 text-white">
            {editId ? 'Editar Soporte' : 'Nuevo Soporte Contable'}
          </h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label htmlFor="tipo-soporte" className={CLS.label}>Tipo de Soporte</label>
                <select id="tipo-soporte" className={CLS.input} value={form.tipo} onChange={(e) => set('tipo', e.target.value)}>
                  {TIPO_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                </select>
              </div>
              <div>
                <label htmlFor="numero-soporte" className={CLS.label}>Número *</label>
                <input
                  id="numero-soporte"
                  className={CLS.input}
                  value={form.numero}
                  onChange={(e) => set('numero', e.target.value)}
                  placeholder="Ej: FAC-0001"
                />
              </div>
              <div>
                <label htmlFor="fecha-soporte" className={CLS.label}>Fecha *</label>
                <input
                  id="fecha-soporte"
                  className={CLS.input}
                  type="date"
                  value={form.fecha}
                  onChange={(e) => set('fecha', e.target.value)}
                />
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="tercero-soporte" className={CLS.label}>Nombre del Tercero</label>
                <input
                  id="tercero-soporte"
                  className={CLS.input}
                  value={form.descripcion_tercero}
                  onChange={(e) => set('descripcion_tercero', e.target.value)}
                  placeholder="Nombre del tercero / proveedor"
                />
              </div>
              <div>
                <label htmlFor="valor-soporte" className={CLS.label}>Valor Total ($)</label>
                <input
                  id="valor-soporte"
                  className={`${CLS.input} text-right`}
                  type="number"
                  min={0}
                  step="0.01"
                  value={form.valor_total}
                  onChange={(e) => set('valor_total', parseFloat(e.target.value) || '')}
                  placeholder="0"
                />
              </div>
            </div>
            <div>
              <label htmlFor="desc-soporte" className={CLS.label}>Descripción / Concepto *</label>
              <textarea
                id="desc-soporte"
                className={`${CLS.input} min-h-[80px] resize-y`}
                value={form.descripcion}
                onChange={(e) => set('descripcion', e.target.value)}
                placeholder="Descripción del documento fuente"
              />
            </div>
            <div className="flex gap-3 pt-2">
              <button
                type="submit"
                disabled={saving}
                className="px-5 py-2 rounded font-bold text-sm disabled:opacity-50 bg-orange-400 text-neutral-950"
              >
                {saving ? 'Guardando...' : editId ? 'Actualizar' : 'Crear Soporte'}
              </button>
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="px-4 py-2 rounded text-sm border border-neutral-800 text-neutral-500"
              >
                Cancelar
              </button>
            </div>
          </form>
        </div>
      )}

      {/* List */}
      {loading ? (
        <div className="flex items-center justify-center py-20">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-solid border-orange-400 border-r-transparent" />
        </div>
      ) : lista.length === 0 ? (
        <div className={`${CLS.card} p-10 text-center`}>
          <p className="text-sm text-neutral-500">
            No hay soportes contables para la vigencia {anio}.
          </p>
          <button
            onClick={openNew}
            className="mt-4 text-xs px-4 py-1.5 rounded font-bold bg-orange-400 text-neutral-950"
          >
            Crear primer soporte
          </button>
        </div>
      ) : (
        <div className={`${CLS.card} overflow-hidden`}>
          <div className="p-4 border-b border-neutral-800">
            <span className="font-mono text-[10px] font-bold tracking-widest text-neutral-500">
              {lista.length} SOPORTE{lista.length !== 1 ? 'S' : ''}
            </span>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-orange-950/5">
                {['Tipo', 'Número', 'Fecha', 'Tercero', 'Valor Total', ''].map((h) => (
                  <th
                    key={h}
                    className="px-4 py-2 text-left font-mono text-[10px] tracking-widest text-neutral-500"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {lista.map((s) => (
                <tr key={s.id} className="border-t border-neutral-800">
                  <td className="px-4 py-3">
                    <span className="text-xs px-2 py-0.5 rounded bg-orange-950/20 text-orange-400">
                      {s.tipo_display || s.tipo}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-white">
                    {s.numero}
                  </td>
                  <td className="px-4 py-3 text-xs text-neutral-500">
                    {s.fecha}
                  </td>
                  <td className="px-4 py-3 text-xs text-neutral-500">
                    {s.descripcion_tercero || '—'}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-xs text-blue-400">
                    {formatCOP(s.valor_total)}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <button
                        onClick={() => openEdit(s)}
                        className="text-xs px-2 py-1 rounded border border-neutral-800 text-orange-400"
                      >
                        Editar
                      </button>
                      <button
                        onClick={() => handleDelete(s.id)}
                        disabled={deleting === s.id}
                        className="text-xs px-2 py-1 rounded border border-red-500/30 text-red-500 disabled:opacity-50"
                      >
                        {deleting === s.id ? '...' : 'Eliminar'}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

export default SoportesContablesPage
