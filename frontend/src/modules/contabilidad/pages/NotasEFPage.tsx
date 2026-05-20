/**
 * NotasEFPage
 * CRUD de notas a los estados financieros según RCP-CGN.
 * GET /notas/?vigencia=, POST /notas/, PATCH /notas/{id}/, DELETE /notas/{id}/
 */

import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import api from '@/services/api'
import './NotasEFPage.css'

const CONT_API = '/contabilidad'

const ESTADO_OPTIONS = [
  { value: 'SITUACION', label: 'Estado de Situación Financiera' },
  { value: 'RESULTADOS', label: 'Estado de Resultados / Actividad Financiera' },
  { value: 'PATRIMONIO', label: 'Estado de Cambios en el Patrimonio' },
  { value: 'FLUJO', label: 'Estado de Flujos de Efectivo' },
  { value: 'GENERAL', label: 'Nota General (aplica a todos)' },
]

interface Nota {
  id: number
  numero_nota: number
  titulo: string
  estado_financiero: string
  estado_financiero_display: string
  contenido: string
  publicada: boolean
  fecha_corte: string | null
  vigencia: number
}

interface FormData {
  numero_nota: number | ''
  titulo: string
  estado_financiero: string
  contenido: string
  publicada: boolean
  fecha_corte: string
  vigencia: number
}

const makeEmpty = (anio: number): FormData => ({
  numero_nota: '',
  titulo: '',
  estado_financiero: 'GENERAL',
  contenido: '',
  publicada: false,
  fecha_corte: '',
  vigencia: anio,
})

const NotasEFPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const anio = vigenciaActual?.anio ?? new Date().getFullYear()

  const [lista, setLista] = useState<Nota[]>([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editId, setEditId] = useState<number | null>(null)
  const [form, setForm] = useState<FormData>(makeEmpty(anio))
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState<number | null>(null)

  const cargar = async () => {
    setLoading(true)
    try {
      const { data } = await api.get(`${CONT_API}/notas/?vigencia=${anio}`)
      setLista(Array.isArray(data) ? data : (data.results ?? []))
    } catch {
      toast.error('Error al cargar las notas')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { cargar() }, [anio]) // eslint-disable-line react-hooks/exhaustive-deps

  const set = (field: keyof FormData, value: string | boolean | number) => {
    setForm((prev) => ({ ...prev, [field]: value }))
  }

  const openNew = () => {
    setForm(makeEmpty(anio))
    setEditId(null)
    setShowForm(true)
  }

  const openEdit = (n: Nota) => {
    setForm({
      numero_nota: n.numero_nota,
      titulo: n.titulo,
      estado_financiero: n.estado_financiero,
      contenido: n.contenido,
      publicada: n.publicada,
      fecha_corte: n.fecha_corte || '',
      vigencia: n.vigencia,
    })
    setEditId(n.id)
    setShowForm(true)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.numero_nota) { toast.error('El número de nota es obligatorio'); return }
    if (!form.titulo.trim()) { toast.error('El título es obligatorio'); return }
    if (!form.contenido.trim()) { toast.error('El contenido es obligatorio'); return }
    setSaving(true)
    const payload = { ...form, fecha_corte: form.fecha_corte || null }
    try {
      if (editId) {
        await api.patch(`${CONT_API}/notas/${editId}/`, payload)
        toast.success('Nota actualizada')
      } else {
        await api.post(`${CONT_API}/notas/`, payload)
        toast.success('Nota creada')
      }
      setShowForm(false)
      await cargar()
    } catch {
      toast.error('Error al guardar la nota')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (id: number) => {
    if (!confirm('¿Eliminar esta nota?')) return
    setDeleting(id)
    try {
      await api.delete(`${CONT_API}/notas/${id}/`)
      toast.success('Nota eliminada')
      await cargar()
    } catch {
      toast.error('Error al eliminar la nota')
    } finally {
      setDeleting(null)
    }
  }

  return (
    <div className="nef-page space-y-6 max-w-5xl">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="h-3 w-3 rounded-full inline-block nef-accent-dot" />
            <span className="font-mono text-[10px] font-bold tracking-widest nef-text-accent">
              CONTABILIDAD / NOTAS EF
            </span>
          </div>
          <h1 className="text-2xl font-black nef-text-active">
            Notas a los Estados Financieros
          </h1>
          <p className="text-sm mt-1 nef-text-muted">
            Revelaciones requeridas por el RCP-CGN — Vigencia {anio}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={openNew}
            className="text-xs px-4 py-1.5 rounded font-bold nef-btn-primary"
          >
            + Nueva Nota
          </button>
          <button
            onClick={() => navigate('/dashboard/contabilidad')}
            className="text-xs px-3 py-1.5 rounded border nef-btn-secondary"
          >
            ← Volver
          </button>
        </div>
      </div>

      {/* Form Panel */}
      {showForm && (
        <div className="nef-card p-5">
          <h2 className="font-bold text-sm mb-4 nef-text-active">
            {editId ? 'Editar Nota' : 'Nueva Nota a los Estados Financieros'}
          </h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label htmlFor="nef-numero" className="nef-label">Número de Nota *</label>
                <input
                  id="nef-numero"
                  title="Número de Nota"
                  className="nef-input"
                  type="number"
                  min={1}
                  value={form.numero_nota}
                  onChange={(e) => set('numero_nota', parseInt(e.target.value) || '')}
                  placeholder="1"
                />
              </div>
              <div className="sm:col-span-2">
                <label htmlFor="nef-estado" className="nef-label">Estado Financiero</label>
                <select
                  id="nef-estado"
                  title="Estado Financiero"
                  className="nef-input"
                  value={form.estado_financiero}
                  onChange={(e) => set('estado_financiero', e.target.value)}
                >
                  {ESTADO_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                </select>
              </div>
            </div>
            <div>
              <label htmlFor="nef-titulo" className="nef-label">Título *</label>
              <input
                id="nef-titulo"
                title="Título"
                className="nef-input"
                value={form.titulo}
                onChange={(e) => set('titulo', e.target.value)}
                placeholder="Título de la nota"
              />
            </div>
            <div>
              <label htmlFor="nef-contenido" className="nef-label">Contenido *</label>
              <textarea
                id="nef-contenido"
                title="Contenido"
                className="nef-input nef-textarea"
                value={form.contenido}
                onChange={(e) => set('contenido', e.target.value)}
                placeholder="Texto de la nota. Puede incluir tablas en formato Markdown"
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="nef-fecha" className="nef-label">Fecha de Corte</label>
                <input
                  id="nef-fecha"
                  title="Fecha de Corte"
                  className="nef-input"
                  type="date"
                  value={form.fecha_corte}
                  onChange={(e) => set('fecha_corte', e.target.value)}
                />
              </div>
              <div className="flex items-center gap-3 pt-5">
                <label htmlFor="nef-publicada" className="nef-label nef-label--inline">Publicada</label>
                <input
                  id="nef-publicada"
                  title="Publicada"
                  type="checkbox"
                  checked={form.publicada}
                  onChange={(e) => set('publicada', e.target.checked)}
                  className="nef-checkbox"
                />
              </div>
            </div>
            <div className="flex gap-3 pt-2">
              <button
                type="submit"
                disabled={saving}
                className="px-5 py-2 rounded font-bold text-sm disabled:opacity-50 nef-btn-primary"
              >
                {saving ? 'Guardando...' : editId ? 'Actualizar' : 'Crear Nota'}
              </button>
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="px-4 py-2 rounded text-sm border nef-btn-secondary"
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
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-solid nef-spinner" />
        </div>
      ) : lista.length === 0 ? (
        <div className="nef-card p-10 text-center">
          <p className="text-sm nef-text-muted">
            No hay notas para la vigencia {anio}.
          </p>
          <button
            onClick={openNew}
            className="mt-4 text-xs px-4 py-1.5 rounded font-bold nef-btn-primary"
          >
            Crear primera nota
          </button>
        </div>
      ) : (
        <div className="nef-card overflow-hidden">
          <div className="p-4 border-b nef-border-muted">
            <span className="font-mono text-[10px] font-bold tracking-widest nef-text-muted">
              {lista.length} NOTA{lista.length !== 1 ? 'S' : ''}
            </span>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="nef-table-header">
                {['#', 'Título', 'Estado Financiero', 'Publicada', ''].map((h) => (
                  <th
                    key={h}
                    className="px-4 py-2 text-left font-mono text-[10px] tracking-widest nef-text-muted"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {lista.map((n) => (
                <tr key={n.id} className="border-t nef-table-row">
                  <td className="px-4 py-3">
                    <span className="font-mono font-bold text-xs nef-text-accent">
                      {n.numero_nota}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-semibold text-sm nef-text-active">
                      {n.titulo}
                    </div>
                    {n.fecha_corte && (
                      <div className="text-xs mt-0.5 nef-text-muted">
                        Corte: {n.fecha_corte}
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <span className="text-xs px-2 py-0.5 rounded nef-badge">
                      {n.estado_financiero_display || n.estado_financiero}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span className={`text-xs ${n.publicada ? 'nef-text-published' : 'nef-text-draft'}`}>
                      {n.publicada ? '● Publicada' : '○ Borrador'}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <button
                        onClick={() => openEdit(n)}
                        className="text-xs px-2 py-1 rounded border nef-btn-edit"
                      >
                        Editar
                      </button>
                      <button
                        onClick={() => handleDelete(n.id)}
                        disabled={deleting === n.id}
                        className="text-xs px-2 py-1 rounded border disabled:opacity-50 nef-btn-delete"
                      >
                        {deleting === n.id ? '...' : 'Eliminar'}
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

export default NotasEFPage
