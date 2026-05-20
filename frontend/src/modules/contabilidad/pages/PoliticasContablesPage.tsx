/**
 * PoliticasContablesPage
 * CRUD de políticas contables según RCP-CGN.
 * GET /politicas/?vigencia=, POST /politicas/, PATCH /politicas/{id}/, DELETE /politicas/{id}/
 */

import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import api from '@/services/api'
import './PoliticasContablesPage.css'

const CONT_API = '/contabilidad'

const TIPO_OPTIONS = [
  { value: 'RECONOCIMIENTO', label: 'Reconocimiento' },
  { value: 'MEDICION', label: 'Medición' },
  { value: 'REVELACION', label: 'Revelación y Presentación' },
  { value: 'BAJA_CUENTAS', label: 'Baja en Cuentas' },
  { value: 'ESTIMACION', label: 'Cambio en Estimaciones Contables' },
  { value: 'OTRO', label: 'Otro' },
]

const CATEGORIA_OPTIONS = [
  { value: 'ACTIVOS', label: 'Activos' },
  { value: 'PASIVOS', label: 'Pasivos' },
  { value: 'PATRIMONIO', label: 'Patrimonio / Activo Neto' },
  { value: 'INGRESOS', label: 'Ingresos' },
  { value: 'GASTOS', label: 'Gastos y Costos' },
  { value: 'EFECTIVO', label: 'Efectivo y Equivalentes' },
  { value: 'INVENTARIOS', label: 'Inventarios' },
  { value: 'PPE', label: 'Propiedad Planta y Equipo' },
  { value: 'INTANGIBLES', label: 'Activos Intangibles' },
  { value: 'PRESTACIONES', label: 'Prestaciones Sociales' },
  { value: 'INGRESOS_TRIBUTARIOS', label: 'Ingresos Tributarios' },
  { value: 'TRANSFERENCIAS', label: 'Transferencias' },
  { value: 'DEUDA_PUBLICA', label: 'Deuda Pública' },
  { value: 'OTRO', label: 'Otro Tema Contable' },
]

interface Politica {
  id: number
  tipo: string
  tipo_display: string
  categoria: string
  categoria_display: string
  titulo: string
  contenido: string
  referencia_normativa: string
  activa: boolean
  version: number
  vigencia: number
}

interface FormData {
  tipo: string
  categoria: string
  titulo: string
  contenido: string
  referencia_normativa: string
  activa: boolean
  vigencia: number
}

const makeEmpty = (anio: number): FormData => ({
  tipo: 'RECONOCIMIENTO',
  categoria: 'ACTIVOS',
  titulo: '',
  contenido: '',
  referencia_normativa: '',
  activa: true,
  vigencia: anio,
})

const PoliticasContablesPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const anio = vigenciaActual?.anio ?? new Date().getFullYear()

  const [lista, setLista] = useState<Politica[]>([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editId, setEditId] = useState<number | null>(null)
  const [form, setForm] = useState<FormData>(makeEmpty(anio))
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState<number | null>(null)

  const cargar = async () => {
    setLoading(true)
    try {
      const { data } = await api.get(`${CONT_API}/politicas/?vigencia=${anio}`)
      setLista(Array.isArray(data) ? data : (data.results ?? []))
    } catch {
      toast.error('Error al cargar las políticas contables')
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

  const openEdit = (p: Politica) => {
    setForm({
      tipo: p.tipo,
      categoria: p.categoria,
      titulo: p.titulo,
      contenido: p.contenido,
      referencia_normativa: p.referencia_normativa || '',
      activa: p.activa,
      vigencia: p.vigencia,
    })
    setEditId(p.id)
    setShowForm(true)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.titulo.trim()) { toast.error('El título es obligatorio'); return }
    if (!form.contenido.trim()) { toast.error('El contenido es obligatorio'); return }
    setSaving(true)
    try {
      if (editId) {
        await api.patch(`${CONT_API}/politicas/${editId}/`, form)
        toast.success('Política actualizada')
      } else {
        await api.post(`${CONT_API}/politicas/`, form)
        toast.success('Política creada')
      }
      setShowForm(false)
      await cargar()
    } catch {
      toast.error('Error al guardar la política')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (id: number) => {
    if (!confirm('¿Eliminar esta política contable?')) return
    setDeleting(id)
    try {
      await api.delete(`${CONT_API}/politicas/${id}/`)
      toast.success('Política eliminada')
      await cargar()
    } catch {
      toast.error('Error al eliminar la política')
    } finally {
      setDeleting(null)
    }
  }

  return (
    <div className="pc-page space-y-6 max-w-5xl">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="h-3 w-3 rounded-full inline-block pc-accent-dot" />
            <span className="font-mono text-[10px] font-bold tracking-widest pc-text-slate">
              CONTABILIDAD / POLÍTICAS
            </span>
          </div>
          <h1 className="text-2xl font-black pc-text-active">
            Políticas Contables
          </h1>
          <p className="text-sm mt-1 pc-text-muted">
            Bases contables, criterios de reconocimiento y revelación según RCP-CGN — Vigencia {anio}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={openNew}
            className="text-xs px-4 py-1.5 rounded font-bold pc-btn-primary"
          >
            + Nueva Política
          </button>
          <button
            onClick={() => navigate('/dashboard/contabilidad')}
            className="text-xs px-3 py-1.5 rounded border pc-btn-secondary"
          >
            ← Volver
          </button>
        </div>
      </div>

      {/* Form Panel */}
      {showForm && (
        <div className="pc-card p-5">
          <h2 className="font-bold text-sm mb-4 pc-text-active">
            {editId ? 'Editar Política Contable' : 'Nueva Política Contable'}
          </h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="pc-tipo" className="pc-label">Tipo</label>
                <select
                  id="pc-tipo"
                  title="Tipo de Política"
                  className="pc-input"
                  value={form.tipo}
                  onChange={(e) => set('tipo', e.target.value)}
                >
                  {TIPO_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                </select>
              </div>
              <div>
                <label htmlFor="pc-categoria" className="pc-label">Categoría</label>
                <select
                  id="pc-categoria"
                  title="Categoría"
                  className="pc-input"
                  value={form.categoria}
                  onChange={(e) => set('categoria', e.target.value)}
                >
                  {CATEGORIA_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                </select>
              </div>
            </div>
            <div>
              <label htmlFor="pc-titulo" className="pc-label">Título *</label>
              <input
                id="pc-titulo"
                title="Título"
                className="pc-input"
                value={form.titulo}
                onChange={(e) => set('titulo', e.target.value)}
                placeholder="Título de la política contable"
              />
            </div>
            <div>
              <label htmlFor="pc-contenido" className="pc-label">Contenido *</label>
              <textarea
                id="pc-contenido"
                title="Contenido"
                className="pc-input pc-textarea"
                value={form.contenido}
                onChange={(e) => set('contenido', e.target.value)}
                placeholder="Descripción detallada de los criterios y prácticas contables"
              />
            </div>
            <div>
              <label htmlFor="pc-referencia" className="pc-label">Referencia Normativa</label>
              <input
                id="pc-referencia"
                title="Referencia Normativa"
                className="pc-input"
                value={form.referencia_normativa}
                onChange={(e) => set('referencia_normativa', e.target.value)}
                placeholder="Ej: Norma de PPE — Marco Normativo Entidades de Gobierno"
              />
            </div>
            <div className="flex items-center gap-3">
              <label htmlFor="pc-activa" className="pc-label pc-label--inline">Activa</label>
              <input
                id="pc-activa"
                title="Activa"
                type="checkbox"
                checked={form.activa}
                onChange={(e) => set('activa', e.target.checked)}
                className="pc-checkbox"
              />
            </div>
            <div className="flex gap-3 pt-2">
              <button
                type="submit"
                disabled={saving}
                className="px-5 py-2 rounded font-bold text-sm disabled:opacity-50 pc-btn-primary"
              >
                {saving ? 'Guardando...' : editId ? 'Actualizar' : 'Crear Política'}
              </button>
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="px-4 py-2 rounded text-sm border pc-btn-secondary"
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
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-solid pc-spinner" />
        </div>
      ) : lista.length === 0 ? (
        <div className="pc-card p-10 text-center">
          <p className="text-sm pc-text-muted">
            No hay políticas contables para la vigencia {anio}.
          </p>
          <button
            onClick={openNew}
            className="mt-4 text-xs px-4 py-1.5 rounded font-bold pc-btn-primary"
          >
            Crear primera política
          </button>
        </div>
      ) : (
        <div className="pc-card overflow-hidden">
          <div className="p-4 border-b pc-border-muted">
            <span className="font-mono text-[10px] font-bold tracking-widest pc-text-muted">
              {lista.length} POLÍTICA{lista.length !== 1 ? 'S' : ''}
            </span>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="pc-table-header">
                {['Título', 'Tipo', 'Categoría', 'Activa', ''].map((h) => (
                  <th
                    key={h}
                    className="px-4 py-2 text-left font-mono text-[10px] tracking-widest pc-text-muted"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {lista.map((p) => (
                <tr key={p.id} className="border-t pc-table-row">
                  <td className="px-4 py-3">
                    <div className="font-semibold text-sm pc-text-active">
                      {p.titulo}
                    </div>
                    {p.referencia_normativa && (
                      <div className="text-xs mt-0.5 pc-text-muted">
                        {p.referencia_normativa}
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <span className="text-xs px-2 py-0.5 rounded pc-badge">
                      {p.tipo_display || p.tipo}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs pc-text-muted">
                    {p.categoria_display || p.categoria}
                  </td>
                  <td className="px-4 py-3">
                    <span className={`text-xs ${p.activa ? 'pc-text-ok' : 'pc-text-err'}`}>
                      {p.activa ? '● Activa' : '○ Inactiva'}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <button
                        onClick={() => openEdit(p)}
                        className="text-xs px-2 py-1 rounded border pc-btn-edit"
                      >
                        Editar
                      </button>
                      <button
                        onClick={() => handleDelete(p.id)}
                        disabled={deleting === p.id}
                        className="text-xs px-2 py-1 rounded border disabled:opacity-50 pc-btn-delete"
                      >
                        {deleting === p.id ? '...' : 'Eliminar'}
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

export default PoliticasContablesPage
