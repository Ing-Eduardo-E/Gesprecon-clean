/**
 * PlanCuentasPage
 * Lista, crea y edita cuentas del plan contable.
 * Usa el hook usePlanCuentas (carga automática) y PlanCuentasForm como modal overlay.
 */

import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import { toast } from 'sonner'
import { usePlanCuentas } from '../hooks'
import PlanCuentasForm from '../components/plan-cuentas/PlanCuentasForm'
import type { PlanCuentas, FormularioPlanCuentas } from '../types'

// ── Estilos dark-theme consistentes ────────────────────────────────────────────
const cs: React.CSSProperties = {
  backgroundColor: 'var(--cont-sidebar-bg, #141414)',
  borderColor: 'var(--cont-sidebar-border, #2a2a2a)',
  borderWidth: 1, borderStyle: 'solid', borderRadius: 8,
}

const KpiCard = ({ label, value, color }: { label: string; value: number | string; color: string }) => (
  <div style={{ ...cs, padding: '1rem 1.25rem' }}>
    <p className="text-[10px] font-bold tracking-widest mb-1"
      style={{ color: 'var(--cont-sidebar-text-muted, #666)', textTransform: 'uppercase' }}>{label}</p>
    <p className="text-2xl font-black" style={{ color }}>{value}</p>
  </div>
)

const PlanCuentasPage: React.FC = () => {
  const navigate = useNavigate()

  // El hook carga automáticamente en el mount
  const { cuentas, loading, metricas, crearCuenta, actualizarCuenta } = usePlanCuentas()

  // Estado del modal
  const [showForm, setShowForm] = useState(false)
  const [cuentaEditando, setCuentaEditando] = useState<PlanCuentas | null>(null)
  const [savingForm, setSavingForm] = useState(false)

  const abrirNueva = () => { setCuentaEditando(null); setShowForm(true) }
  const abrirEditar = (c: PlanCuentas) => { setCuentaEditando(c); setShowForm(true) }
  const cerrarForm = () => { setShowForm(false); setCuentaEditando(null) }

  const handleFormSubmit = async (datos: FormularioPlanCuentas) => {
    setSavingForm(true)
    try {
      if (cuentaEditando) {
        await actualizarCuenta(String(cuentaEditando.id), datos)
        toast.success('Cuenta actualizada correctamente')
      } else {
        await crearCuenta(datos)
        toast.success('Cuenta creada correctamente')
      }
      cerrarForm()
    } catch (err: unknown) {
      const message = axios.isAxiosError(err) ? err.response?.data?.message : undefined
      toast.error(message || 'Error al guardar la cuenta')
    } finally {
      setSavingForm(false)
    }
  }

  return (
    <div style={{ padding: '1.5rem', color: 'var(--cont-sidebar-text, #e5e5e5)' }} className="space-y-5">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="h-3 w-3 rounded-full inline-block" style={{ backgroundColor: '#A78BFA' }} />
            <span className="font-mono text-[10px] font-bold tracking-widest" style={{ color: '#A78BFA' }}>
              CONTABILIDAD / PLAN DE CUENTAS
            </span>
          </div>
          <h1 className="text-2xl font-black" style={{ color: 'var(--cont-sidebar-text-active, #fff)' }}>
            Plan de Cuentas
          </h1>
          <p className="text-sm mt-1" style={{ color: 'var(--cont-sidebar-text-muted, #666)' }}>
            Catálogo de cuentas contables
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={abrirNueva}
            className="text-xs px-3 py-1.5 rounded font-bold"
            style={{ backgroundColor: '#A78BFA', color: '#0F0F0F' }}
          >
            + Nueva Cuenta
          </button>
          <button
            onClick={() => navigate('/dashboard/contabilidad')}
            className="text-xs px-3 py-1.5 rounded border"
            style={{ borderColor: 'var(--cont-sidebar-border)', color: 'var(--cont-sidebar-text-muted)' }}
          >
            ← Volver
          </button>
        </div>
      </div>

      {/* KPIs */}
      {metricas && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <KpiCard label="Total Cuentas" value={metricas.total_cuentas} color="#A78BFA" />
          <KpiCard label="Cuentas Activas" value={metricas.cuentas_activas} color="#4ADE80" />
          <KpiCard label="Niveles" value={metricas.total_niveles || 0} color="#60A5FA" />
          <KpiCard label="Con Movimiento" value={metricas.cuentas_con_movimiento || 0} color="#FB923C" />
        </div>
      )}

      {/* Tabla de cuentas */}
      <div style={cs} className="overflow-x-auto">
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="h-7 w-7 animate-spin rounded-full border-4 border-solid"
              style={{ borderColor: '#A78BFA', borderRightColor: 'transparent' }} />
          </div>
        ) : cuentas.length === 0 ? (
          <div className="p-10 text-center">
            <p className="text-sm" style={{ color: 'var(--cont-sidebar-text-muted)' }}>
              No hay cuentas registradas en el plan contable.
            </p>
            <button onClick={abrirNueva} className="mt-3 text-xs px-3 py-1.5 rounded font-bold"
              style={{ backgroundColor: '#A78BFA', color: '#0F0F0F' }}>
              + Crear primera cuenta
            </button>
          </div>
        ) : (
          <table className="w-full text-xs">
            <thead>
              <tr style={{ backgroundColor: 'rgba(167,139,250,0.05)' }}>
                {['Código', 'Nombre Cuenta', 'Clase', 'Naturaleza', 'Tipo', 'Nivel', 'Acciones'].map((h) => (
                  <th key={h} className="px-3 py-3 text-left font-mono text-[9px] tracking-widest"
                    style={{ color: 'var(--cont-sidebar-text-muted)' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {cuentas.map((c) => (
                <tr key={c.id} className="border-t"
                  style={{ borderColor: 'var(--cont-sidebar-border)' }}>
                  <td className="px-3 py-2 font-mono font-bold" style={{ color: '#A78BFA' }}>
                    {c.codigo_completo ?? c.codigo ?? c.id}
                  </td>
                  <td className="px-3 py-2" style={{ color: 'var(--cont-sidebar-text)' }}>
                    {c.nombre_cuenta ?? '—'}
                  </td>
                  <td className="px-3 py-2 font-mono" style={{ color: '#94A3B8' }}>
                    {c.clase ?? '—'}
                  </td>
                  <td className="px-3 py-2">
                    <span className="text-[10px] px-1.5 py-0.5 rounded"
                      style={{
                        backgroundColor: c.naturaleza === 'DEUDORA'
                          ? 'rgba(96,165,250,0.1)' : 'rgba(167,139,250,0.1)',
                        color: c.naturaleza === 'DEUDORA' ? '#60A5FA' : '#A78BFA',
                      }}>
                      {c.naturaleza ?? '—'}
                    </span>
                  </td>
                  <td className="px-3 py-2" style={{ color: '#94A3B8' }}>
                    {c.tipo_cuenta ?? '—'}
                  </td>
                  <td className="px-3 py-2 font-mono text-center" style={{ color: '#FB923C' }}>
                    {c.nivel ?? '—'}
                  </td>
                  <td className="px-3 py-2">
                    <button
                      onClick={() => abrirEditar(c)}
                      className="text-[10px] px-2 py-0.5 rounded border"
                      style={{ borderColor: '#A78BFA', color: '#A78BFA' }}
                    >
                      Editar
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Modal overlay con PlanCuentasForm */}
      {showForm && (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto py-8 px-4"
          style={{ backgroundColor: 'rgba(0,0,0,0.75)' }}
          onClick={(e) => { if (e.target === e.currentTarget) cerrarForm() }}
        >
          <div className="w-full max-w-3xl">
            <PlanCuentasForm
              cuenta={cuentaEditando ?? undefined}
              onSubmit={handleFormSubmit}
              onCancel={cerrarForm}
              loading={savingForm}
              cuentasPadre={cuentas}
            />
          </div>
        </div>
      )}
    </div>
  )
}

export default PlanCuentasPage
