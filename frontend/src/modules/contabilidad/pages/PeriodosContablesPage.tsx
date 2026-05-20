/**
 * PeriodosContablesPage
 * Gestión de períodos contables mensuales de la vigencia.
 * GET /periodos/?vigencia=X
 * POST /periodos/abrir_periodo/  → { periodo_id }
 * POST /periodos/cerrar_periodo/ → { periodo_id, notas_cierre }
 */

import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import api from '@/services/api'

const CONT_API = '/contabilidad'

interface Periodo {
  id: number
  vigencia: number
  mes: number
  estado: 'ABIERTO' | 'CERRADO' | 'PENDIENTE'
  fecha_apertura: string | null
  fecha_cierre: string | null
  notas_cierre: string | null
  nombre_mes: string
  codigo_periodo: string
  esta_abierto: boolean
  esta_cerrado: boolean
}

const ESTADO_CLS: Record<string, { badge: string; btn: string; label: string; kpi: string }> = {
  ABIERTO:   { badge: 'bg-green-950/20 text-green-400',  btn: 'bg-green-950/30 text-green-400',  label: '● Abierto',   kpi: 'text-green-400' },
  CERRADO:   { badge: 'bg-blue-950/20 text-blue-400',    btn: 'bg-blue-950/30 text-blue-400',    label: '● Cerrado',   kpi: 'text-blue-400' },
  PENDIENTE: { badge: 'bg-slate-800/40 text-slate-400',  btn: 'bg-slate-800/40 text-slate-400',  label: '○ Pendiente', kpi: 'text-slate-400' },
}

const CARD = 'bg-neutral-900 border border-neutral-800 rounded-lg'

const PeriodosContablesPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const anio = vigenciaActual?.anio ?? new Date().getFullYear()

  const [periodos, setPeriodos] = useState<Periodo[]>([])
  const [loading, setLoading] = useState(true)
  const [actuando, setActuando] = useState<number | null>(null)
  const [showCierreModal, setShowCierreModal] = useState<Periodo | null>(null)
  const [notasCierre, setNotasCierre] = useState('')

  const cargar = async () => {
    setLoading(true)
    try {
      const { data } = await api.get(`${CONT_API}/periodos/?vigencia=${anio}`)
      const lista = Array.isArray(data) ? data : (data.results ?? [])
      // Ordenar por mes
      lista.sort((a: Periodo, b: Periodo) => a.mes - b.mes)
      setPeriodos(lista)
    } catch {
      toast.error('Error al cargar los períodos contables')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { cargar() }, [anio]) // eslint-disable-line react-hooks/exhaustive-deps

  const handleAbrir = async (id: number) => {
    setActuando(id)
    try {
      await api.post(`${CONT_API}/periodos/abrir_periodo/`, { periodo_id: id })
      toast.success('Período abierto correctamente')
      await cargar()
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message
      toast.error(msg || 'Error al abrir el período')
    } finally {
      setActuando(null)
    }
  }

  const handleCerrar = async () => {
    if (!showCierreModal) return
    setActuando(showCierreModal.id)
    try {
      await api.post(`${CONT_API}/periodos/cerrar_periodo/`, {
        periodo_id: showCierreModal.id,
        notas_cierre: notasCierre,
      })
      toast.success('Período cerrado correctamente')
      setShowCierreModal(null)
      setNotasCierre('')
      await cargar()
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message
      toast.error(msg || 'Error al cerrar el período')
    } finally {
      setActuando(null)
    }
  }

  // KPIs
  const totalAbiertos = periodos.filter((p) => p.estado === 'ABIERTO').length
  const totalCerrados = periodos.filter((p) => p.estado === 'CERRADO').length
  const totalPendientes = periodos.filter((p) => p.estado === 'PENDIENTE').length

  return (
    <div className="p-6 text-neutral-200 space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="h-3 w-3 rounded-full inline-block bg-violet-400" />
            <span className="font-mono text-[10px] font-bold tracking-widest text-violet-400">
              CONTABILIDAD / PERÍODOS
            </span>
          </div>
          <h1 className="text-2xl font-black text-white">Períodos Contables</h1>
          <p className="text-sm mt-1 text-neutral-500">
            Apertura y cierre de períodos mensuales — Vigencia {anio}
          </p>
        </div>
        <button
          onClick={() => navigate('/dashboard/contabilidad')}
          className="text-xs px-3 py-1.5 rounded border border-neutral-800 text-neutral-500"
        >
          ← Volver
        </button>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-3 gap-4">
        {[
          { label: 'ABIERTOS',   value: totalAbiertos,   cls: ESTADO_CLS.ABIERTO.kpi },
          { label: 'CERRADOS',   value: totalCerrados,   cls: ESTADO_CLS.CERRADO.kpi },
          { label: 'PENDIENTES', value: totalPendientes, cls: ESTADO_CLS.PENDIENTE.kpi },
        ].map((k) => (
          <div key={k.label} className={`${CARD} p-4`}>
            <div className="font-mono text-[10px] font-bold tracking-widest mb-1 text-neutral-500">{k.label}</div>
            <div className={`text-3xl font-black ${k.cls}`}>{k.value}</div>
          </div>
        ))}
      </div>

      {/* Tabla de períodos */}
      <div className={`${CARD} overflow-hidden`}>
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="h-7 w-7 animate-spin rounded-full border-4 border-solid border-violet-400 border-r-transparent" />
          </div>
        ) : periodos.length === 0 ? (
          <div className="p-10 text-center">
            <p className="text-sm text-neutral-500">
              No hay períodos para la vigencia {anio}. Inicializa primero la contabilidad desde
              &nbsp;<em>Contabilidad Inicial</em>.
            </p>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-violet-950/5">
                {['Período', 'Estado', 'Apertura', 'Cierre', 'Acciones'].map((h) => (
                  <th key={h} className="px-4 py-3 text-left font-mono text-[10px] tracking-widest text-neutral-500">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {periodos.map((p) => {
                const ec = ESTADO_CLS[p.estado] ?? ESTADO_CLS.PENDIENTE
                const busy = actuando === p.id
                return (
                  <tr key={p.id} className="border-t border-neutral-800">
                    <td className="px-4 py-3">
                      <div className="font-bold text-sm text-white">{p.nombre_mes}</div>
                      <div className="font-mono text-[10px] text-neutral-500">{p.codigo_periodo}</div>
                    </td>
                    <td className="px-4 py-3">
                      <span className={`text-xs px-2 py-0.5 rounded font-bold ${ec.badge}`}>
                        {ec.label}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-neutral-500">{p.fecha_apertura ?? '—'}</td>
                    <td className="px-4 py-3 text-xs text-neutral-500">{p.fecha_cierre ?? '—'}</td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2">
                        {p.estado === 'PENDIENTE' && (
                          <button
                            onClick={() => handleAbrir(p.id)}
                            disabled={busy}
                            className={`text-xs px-3 py-1 rounded font-bold disabled:opacity-50 ${ec.btn}`}
                          >
                            {busy ? '...' : 'Abrir'}
                          </button>
                        )}
                        {p.estado === 'ABIERTO' && (
                          <button
                            onClick={() => { setShowCierreModal(p); setNotasCierre('') }}
                            disabled={busy}
                            className={`text-xs px-3 py-1 rounded font-bold disabled:opacity-50 ${ec.btn}`}
                          >
                            Cerrar
                          </button>
                        )}
                        {p.estado === 'CERRADO' && (
                          <span className="text-xs text-neutral-500">—</span>
                        )}
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* Modal Cierre */}
      {showCierreModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60"
          onClick={() => setShowCierreModal(null)}
        >
          <div
            className={`${CARD} p-6 space-y-4 w-full max-w-md`}
            onClick={(e) => e.stopPropagation()}
          >
            <h2 className="font-bold text-sm text-white">
              Cerrar período: {showCierreModal.nombre_mes} {showCierreModal.vigencia}
            </h2>
            <p className="text-xs text-neutral-500">
              Una vez cerrado, no se podrán registrar más comprobantes en este período.
            </p>
            <div>
              <label className="block text-[11px] font-bold tracking-widest uppercase mb-2 text-neutral-500">
                Notas de cierre (opcional)
              </label>
              <textarea
                className="w-full bg-[#0F0F0F] border border-neutral-800 rounded px-2.5 py-2 text-[13px] text-neutral-200 outline-none focus:border-blue-400 transition-colors min-h-[80px] resize-y"
                value={notasCierre}
                onChange={(e) => setNotasCierre(e.target.value)}
                placeholder="Observaciones del cierre del período..."
              />
            </div>
            <div className="flex gap-3 pt-2">
              <button
                onClick={handleCerrar}
                disabled={actuando !== null}
                className="px-5 py-2 rounded font-bold text-sm disabled:opacity-50 bg-blue-400 text-neutral-950"
              >
                {actuando !== null ? 'Cerrando...' : 'Confirmar Cierre'}
              </button>
              <button
                onClick={() => setShowCierreModal(null)}
                className="px-4 py-2 rounded text-sm border border-neutral-800 text-neutral-500"
              >
                Cancelar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default PeriodosContablesPage
