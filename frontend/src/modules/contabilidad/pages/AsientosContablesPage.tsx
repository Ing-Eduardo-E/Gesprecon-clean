/**
 * AsientosContablesPage
 * Lista de comprobantes contables de la vigencia + formulario de nuevo asiento (partida doble).
 * POST /comprobantes/crear_completo/ — creación atómica de comprobante + asientos.
 */

import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import api from '@/services/api'
import { SelectorCuentaContable } from '../components/SelectorCuentaContable'
import type { PlanCuentas } from '../types/plan-cuentas.types'
import './AsientosContablesPage.css'
import { getTodayISO } from '@/utils/dateUtils'

const CONT_API = '/contabilidad'

const formatCOP = (v: number | string) => {
  const n = typeof v === 'string' ? parseFloat(v) : v
  if (isNaN(n)) return '$0'
  return n.toLocaleString('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 })
}

interface TipoComp {
  id: number
  codigo: string
  nombre: string
}

interface Comprobante {
  id: number
  numero: number
  fecha: string
  concepto: string
  estado: string
  total_debito: string
  total_credito: string
  diferencia: string
  tipo_detalle?: { nombre: string; codigo: string }
  vigencia: number | null
}

interface Linea {
  cuenta: PlanCuentas | null
  descripcion: string
  debito: number
  credito: number
}

const makeLinea = (): Linea => ({ cuenta: null, descripcion: '', debito: 0, credito: 0 })

const ESTADO_CLS: Record<string, string> = {
  BORRADOR:      'bg-slate-800/40 text-slate-400',
  CONTABILIZADO: 'bg-green-950/20 text-green-400',
  ANULADO:       'bg-red-950/20 text-red-500',
}

const AsientosContablesPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const anio = vigenciaActual?.anio ?? new Date().getFullYear()

  const [lista, setLista] = useState<Comprobante[]>([])
  const [loading, setLoading] = useState(true)
  const [tipos, setTipos] = useState<TipoComp[]>([])
  const [showForm, setShowForm] = useState(false)
  const [saving, setSaving] = useState(false)

  // Form state
  const [tipo, setTipo] = useState<number | ''>('' )
  const [fecha, setFecha] = useState(getTodayISO())
  const [concepto, setConcepto] = useState('')
  const [lineas, setLineas] = useState<Linea[]>([makeLinea(), makeLinea()])

  const totalD = lineas.reduce((s, l) => s + (l.debito || 0), 0)
  const totalC = lineas.reduce((s, l) => s + (l.credito || 0), 0)
  const cuadrado = Math.abs(totalD - totalC) < 0.01

  const cargar = async () => {
    setLoading(true)
    try {
      const { data } = await api.get(`${CONT_API}/comprobantes/?vigencia=${anio}`)
      setLista(Array.isArray(data) ? data : (data.results ?? []))
    } catch {
      toast.error('Error al cargar los comprobantes')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    cargar()
    api.get(`${CONT_API}/tipos-comprobante/`).then(({ data }) => {
      setTipos(Array.isArray(data) ? data : (data.results ?? []))
    }).catch(() => {})
  }, [anio]) // eslint-disable-line react-hooks/exhaustive-deps

  const openNew = () => {
    setTipo(tipos[0]?.id ?? '')
    setFecha(getTodayISO())
    setConcepto('')
    setLineas([makeLinea(), makeLinea()])
    setShowForm(true)
  }

  const setLinea = (idx: number, patch: Partial<Linea>) => {
    setLineas((prev) => prev.map((l, i) => (i === idx ? { ...l, ...patch } : l)))
  }

  const addLinea = () => setLineas((prev) => [...prev, makeLinea()])

  const removeLinea = (idx: number) => {
    if (lineas.length <= 2) return
    setLineas((prev) => prev.filter((_, i) => i !== idx))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!tipo) { toast.error('Selecciona el tipo de comprobante'); return }
    if (!concepto.trim()) { toast.error('El concepto es obligatorio'); return }
    if (!cuadrado) { toast.error('Los débitos deben ser iguales a los créditos'); return }
    const sinCuenta = lineas.filter((l) => !l.cuenta)
    if (sinCuenta.length > 0) { toast.error('Todas las líneas deben tener cuenta'); return }
    setSaving(true)
    try {
      await api.post(`${CONT_API}/comprobantes/crear_completo/`, {
        tipo,
        fecha,
        concepto,
        vigencia: anio,
        lineas: lineas.map((l) => ({
          cuenta_id: l.cuenta!.id,
          debito: l.debito,
          credito: l.credito,
          descripcion: l.descripcion,
        })),
      })
      toast.success('Comprobante contable creado correctamente')
      setShowForm(false)
      await cargar()
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message
      toast.error(msg || 'Error al crear el comprobante')
    } finally {
      setSaving(false)
    }
  }



  return (
    <div className="ac-page space-y-6 max-w-6xl">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="h-3 w-3 rounded-full inline-block ac-bg-accent" />
            <span className="font-mono text-[10px] font-bold tracking-widest ac-text-accent">
              CONTABILIDAD / ASIENTOS
            </span>
          </div>
          <h1 className="text-2xl font-black ac-text-active">
            Asientos Contables
          </h1>
          <p className="text-sm mt-1 ac-text-muted">
            Comprobantes contables de la vigencia {anio} — Partida doble
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={openNew}
            className="text-xs px-4 py-1.5 rounded font-bold ac-btn-primary"
          >
            + Nuevo Asiento
          </button>
          <button
            onClick={() => navigate('/dashboard/contabilidad')}
            className="text-xs px-3 py-1.5 rounded border ac-btn-secondary"
          >
            ← Volver
          </button>
        </div>
      </div>

      {/* Nuevo Asiento Form */}
      {showForm && (
        <div className="ac-card p-5">
          <h2 className="font-bold text-sm mb-4 ac-text-active">
            Nuevo Comprobante Contable
          </h2>
          <form onSubmit={handleSubmit} className="space-y-5">
            {/* Encabezado */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label htmlFor="tipoComp" className="ac-label">Tipo de Comprobante *</label>
                <select
                  id="tipoComp"
                  title="Tipo de Comprobante"
                  className="ac-input"
                  value={tipo}
                  onChange={(e) => setTipo(parseInt(e.target.value) || '')}
                >
                  <option value="">Seleccionar...</option>
                  {tipos.map((t) => (
                    <option key={t.id} value={t.id}>{t.codigo} — {t.nombre}</option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="fechaComp" className="ac-label">Fecha *</label>
                <input
                  id="fechaComp"
                  title="Fecha"
                  className="ac-input"
                  type="date"
                  value={fecha}
                  onChange={(e) => setFecha(e.target.value)}
                />
              </div>
              <div>
                <label htmlFor="conceptoComp" className="ac-label">Concepto / Descripción *</label>
                <input
                  id="conceptoComp"
                  title="Concepto"
                  className="ac-input"
                  value={concepto}
                  onChange={(e) => setConcepto(e.target.value)}
                  placeholder="Descripción del comprobante"
                />
              </div>
            </div>

            {/* Líneas de Asiento */}
            <div className="ac-card overflow-hidden">
              <div className="p-3 border-b ac-border-muted">
                <span className="font-mono text-[10px] font-bold tracking-widest ac-text-muted">
                  LÍNEAS DEL ASIENTO
                </span>
              </div>
              <table className="w-full text-sm">
                <thead>
                  <tr className="ac-table-header">
                    {['Cuenta Contable', 'Descripción', 'Débito ($)', 'Crédito ($)', ''].map((h) => (
                      <th
                        key={h}
                        className="px-3 py-2 text-left font-mono text-[10px] tracking-widest ac-text-muted"
                      >
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {lineas.map((l, idx) => (
                    <tr key={idx} className="border-t ac-table-row">
                      <td className="px-3 py-2 min-w-[260px]">
                        <SelectorCuentaContable
                          value={l.cuenta}
                          onChange={(c) => setLinea(idx, { cuenta: c })}
                          soloMovimiento={true}
                          placeholder="Buscar cuenta..."
                        />
                      </td>
                      <td className="px-3 py-2">
                        <input
                          title={`Descripción línea ${idx+1}`}
                          className="ac-input"
                          value={l.descripcion}
                          onChange={(e) => setLinea(idx, { descripcion: e.target.value })}
                          placeholder="Detalle"
                        />
                      </td>
                      <td className="px-3 py-2">
                        <input
                          title={`Débito línea ${idx+1}`}
                          className="ac-input text-right"
                          type="number"
                          min={0}
                          step="0.01"
                          value={l.debito || ''}
                          onChange={(e) => setLinea(idx, { debito: parseFloat(e.target.value) || 0 })}
                          placeholder="0"
                        />
                      </td>
                      <td className="px-3 py-2">
                        <input
                          title={`Crédito línea ${idx+1}`}
                          className="ac-input text-right"
                          type="number"
                          min={0}
                          step="0.01"
                          value={l.credito || ''}
                          onChange={(e) => setLinea(idx, { credito: parseFloat(e.target.value) || 0 })}
                          placeholder="0"
                        />
                      </td>
                      <td className="px-3 py-2">
                        {lineas.length > 2 && (
                          <button
                            type="button"
                            onClick={() => removeLinea(idx)}
                            className="text-xs px-2 py-1 rounded ac-remove-btn"
                          >
                            ×
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr className="border-t ac-table-row ac-table-header">
                    <td className="px-3 py-2 text-xs ac-text-accent" colSpan={2}>TOTALES</td>
                    <td className="px-3 py-2 text-right font-mono text-xs ac-text-deb">
                      {formatCOP(totalD)}
                    </td>
                    <td
                      className={`px-3 py-2 text-right font-mono text-xs ${cuadrado ? 'ac-text-ok' : 'ac-text-err'}`}
                    >
                      {formatCOP(totalC)}
                    </td>
                    <td />
                  </tr>
                  <tr>
                    <td colSpan={5} className="px-3 py-2">
                      <div className="flex items-center justify-between">
                        <button
                          type="button"
                          onClick={addLinea}
                          className="text-xs px-3 py-1 rounded border ac-add-btn"
                        >
                          + Agregar línea
                        </button>
                        {cuadrado ? (
                          <span className="text-xs ac-text-ok">✓ Partida doble cuadrada</span>
                        ) : (
                          <span className="text-xs ac-text-err">
                            ✗ Diferencia: {formatCOP(Math.abs(totalD - totalC))}
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                </tfoot>
              </table>
            </div>

            <div className="flex gap-3">
              <button
                type="submit"
                disabled={saving || !cuadrado}
                className={`px-6 py-2.5 rounded font-bold text-sm disabled:opacity-50 ${cuadrado ? 'ac-bg-accent text-[#1A1A1A]' : 'bg-[var(--cont-sidebar-border)] text-[#1A1A1A]'}`}
              >
                {saving ? 'Guardando...' : 'Crear Comprobante'}
              </button>
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="px-4 py-2.5 rounded text-sm border ac-btn-secondary"
              >
                Cancelar
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Lista de Comprobantes */}
      {loading ? (
        <div className="flex items-center justify-center py-20">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-solid ac-spinner" />
        </div>
      ) : lista.length === 0 ? (
        <div className="ac-card p-10 text-center">
          <p className="text-sm ac-text-muted">
            No hay comprobantes contables para la vigencia {anio}.
          </p>
          <button
            onClick={openNew}
            className="mt-4 text-xs px-4 py-1.5 rounded font-bold ac-btn-primary"
          >
            Crear primer asiento
          </button>
        </div>
      ) : (
        <div className="ac-card overflow-hidden">
          <div className="p-4 border-b ac-border-muted">
            <span className="font-mono text-[10px] font-bold tracking-widest ac-text-muted">
              {lista.length} COMPROBANTE{lista.length !== 1 ? 'S' : ''}
            </span>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="ac-table-header">
                {['N°', 'Fecha', 'Tipo', 'Concepto', 'Débito', 'Crédito', 'Estado'].map((h) => (
                  <th
                    key={h}
                    className="px-4 py-2 text-left font-mono text-[10px] tracking-widest ac-text-muted"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {lista.map((c) => {
                const d = parseFloat(c.total_debito) || 0
                const cr = parseFloat(c.total_credito) || 0
                const ok = Math.abs(d - cr) < 0.01
                return (
                  <tr key={c.id} className="border-t ac-table-row">
                    <td className="px-4 py-3">
                      <span className="font-mono font-bold text-xs ac-text-accent">
                        #{c.numero}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs font-mono ac-text-muted">
                      {c.fecha}
                    </td>
                    <td className="px-4 py-3 text-xs ac-text-muted">
                      {c.tipo_detalle?.codigo ?? '—'}
                    </td>
                    <td className="px-4 py-3 text-xs max-w-xs truncate ac-text-active">
                      {c.concepto}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-xs ac-text-deb">
                      {formatCOP(c.total_debito)}
                    </td>
                    <td className={`px-4 py-3 text-right font-mono text-xs ${ok ? 'ac-text-ok' : 'ac-text-err'}`}>
                      {formatCOP(c.total_credito)}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`text-xs px-2 py-0.5 rounded font-bold ${ESTADO_CLS[c.estado] ?? ESTADO_CLS.BORRADOR}`}>
                        {c.estado}
                      </span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

export default AsientosContablesPage