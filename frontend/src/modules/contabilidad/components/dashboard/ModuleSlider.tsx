/**
 * ModuleSlider — Slider de módulos para el dashboard de Contabilidad.
 * Cada tab corresponde a un módulo origen de comprobantes.
 */

import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useDashboardContabilidad, useComprobantesPendientes, useGenerarComprobante } from '../../hooks/useComprobantesModulo'
import type {
  PendientesPresupuestal,
  PendientesNomina,
  ActividadReciente,
} from '../../hooks/useComprobantesModulo'

// ── Helpers ────────────────────────────────────────────────────────

const BASE = '/dashboard/contabilidad'

function fmt(v: number) {
  return new Intl.NumberFormat('es-CO', { maximumFractionDigits: 2 }).format(v)
}

function fmtMoney(v: string | number) {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    maximumFractionDigits: 2,
  }).format(Number(v))
}

function BadgeCount({ count, color = 'purple' }: { count: number; color?: string }) {
  const colors: Record<string, string> = {
    purple: 'bg-[var(--cont-primary)] text-white',
    blue:   'bg-[var(--cont-secondary)] text-white',
    green:  'bg-[var(--cont-success)] text-white',
    orange: 'bg-[var(--cont-warning)] text-white',
    slate:  'bg-[var(--cont-neutro)] text-white',
  }
  if (count === 0) return null
  return (
    <span className={`ml-1.5 inline-flex items-center justify-center rounded-full px-1.5 py-0.5 text-[10px] font-bold ${colors[color] || colors.purple}`}>
      {count}
    </span>
  )
}

// ── Estado comprobante badge ───────────────────────────────────────

function EstadoBadge({ estado }: { estado: string }) {
  const map: Record<string, string> = {
    CONTABILIZADO: 'text-[var(--cont-success)] border-[var(--cont-success)]',
    BORRADOR:      'text-[var(--cont-warning)] border-[var(--cont-warning)]',
    ANULADO:       'text-red-400 border-red-400',
  }
  return (
    <span className={`rounded border px-1.5 py-0.5 font-mono text-[9px] font-bold ${map[estado] || 'text-[var(--cont-textMuted)] border-[var(--cont-border)]'}`}>
      {estado}
    </span>
  )
}

// ── Tabla de actividad reciente filtrada por módulo ────────────────

function TablaActividad({
  items,
  emptyMsg,
}: {
  items: ActividadReciente[]
  emptyMsg: string
}) {
  const navigate = useNavigate()
  if (!items.length) {
    return (
      <p className="py-6 text-center font-mono text-[11px] text-[var(--cont-textMuted)]">
        {emptyMsg}
      </p>
    )
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-[var(--cont-border)]">
            <th className="py-2 pr-4 text-left font-mono text-[9px] font-bold tracking-widest text-[var(--cont-textMuted)]">COMPROBANTE</th>
            <th className="py-2 pr-4 text-left font-mono text-[9px] font-bold tracking-widest text-[var(--cont-textMuted)]">FECHA</th>
            <th className="py-2 pr-4 text-left font-mono text-[9px] font-bold tracking-widest text-[var(--cont-textMuted)]">CONCEPTO</th>
            <th className="py-2 text-left font-mono text-[9px] font-bold tracking-widest text-[var(--cont-textMuted)]">ESTADO</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr
              key={item.id}
              className="cursor-pointer border-b border-[var(--cont-borderLight)] transition-colors hover:bg-[var(--cont-sidebar)]"
              onClick={() => navigate(`${BASE}/asientos?id=${item.id}`)}
            >
              <td className="py-2 pr-4 font-mono text-[11px] font-bold text-[var(--cont-primary)]">
                {item.tipo__codigo}-{item.numero}
              </td>
              <td className="py-2 pr-4 text-[11px] text-[var(--cont-textMuted)]">{item.fecha}</td>
              <td className="py-2 pr-4 max-w-[220px] truncate text-[11px] text-[var(--cont-sidebarText)]">
                {item.concepto}
              </td>
              <td className="py-2">
                <EstadoBadge estado={item.estado} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// ── PanelPlaceholder ──────────────────────────────────────────────

function PanelPlaceholder({ titulo, desc }: { titulo: string; desc: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-10 text-center">
      <p className="font-mono text-[10px] font-bold tracking-widest text-[var(--cont-textMuted)]">{titulo}</p>
      <p className="mt-2 text-[11px] text-[var(--cont-textMuted)]">{desc}</p>
      <span className="mt-3 rounded border border-[var(--cont-border)] px-3 py-1 font-mono text-[9px] text-[var(--cont-textMuted)]">
        PRÓXIMAMENTE
      </span>
    </div>
  )
}

// ── PendientesTable ───────────────────────────────────────────────

function PendientesTable({ pendientes }: { pendientes: PendientesPresupuestal }) {
  const { mutate: generar, isPending } = useGenerarComprobante()

  return (
    <div className="rounded-lg border border-[var(--cont-warning)] bg-[var(--cont-warning)]/5 p-3 space-y-3">
      <p className="font-mono text-[9px] font-bold tracking-widest text-[var(--cont-warning)]">
        PENDIENTES SIN COMPROBANTE
      </p>
      {pendientes.detalle_ops.length > 0 && (
        <div>
          <p className="mb-1 font-mono text-[9px] text-[var(--cont-textMuted)]">OBLIGACIONES PRESUPUESTALES</p>
          <div className="overflow-x-auto">
            <table className="w-full text-[11px]">
              <thead>
                <tr className="border-b border-[var(--cont-border)] text-[var(--cont-textMuted)] font-mono text-[9px]">
                  <th className="py-1 text-left">OP</th>
                  <th className="py-1 text-left">FECHA</th>
                  <th className="py-1 text-right">VALOR</th>
                  <th className="py-1 text-right"></th>
                </tr>
              </thead>
              <tbody>
                {pendientes.detalle_ops.map((op) => (
                  <tr key={op.id} className="border-b border-[var(--cont-border)]/50">
                    <td className="py-1.5 font-mono text-[var(--cont-sidebarText)]">{op.numero_op}</td>
                    <td className="py-1.5 text-[var(--cont-textMuted)]">{op.fecha_causacion}</td>
                    <td className="py-1.5 text-right font-mono text-[var(--cont-sidebarText)]">{fmtMoney(op.valor_op)}</td>
                    <td className="py-1.5 text-right">
                      <button
                        disabled={isPending}
                        onClick={() => generar({ tipo_documento: 'OP', referencia_id: op.id })}
                        className="rounded px-2 py-0.5 font-mono text-[9px] font-bold text-white disabled:opacity-50 transition-colors"
                        style={{ backgroundColor: 'var(--cont-primary)' }}
                      >
                        {isPending ? '...' : 'GENERAR'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      {pendientes.detalle_pps.length > 0 && (
        <div>
          <p className="mb-1 font-mono text-[9px] text-[var(--cont-textMuted)]">PAGOS PRESUPUESTALES</p>
          <div className="overflow-x-auto">
            <table className="w-full text-[11px]">
              <thead>
                <tr className="border-b border-[var(--cont-border)] text-[var(--cont-textMuted)] font-mono text-[9px]">
                  <th className="py-1 text-left">PP</th>
                  <th className="py-1 text-left">FECHA</th>
                  <th className="py-1 text-right">VALOR</th>
                  <th className="py-1 text-right"></th>
                </tr>
              </thead>
              <tbody>
                {pendientes.detalle_pps.map((pp) => (
                  <tr key={pp.id} className="border-b border-[var(--cont-border)]/50">
                    <td className="py-1.5 font-mono text-[var(--cont-sidebarText)]">{pp.numero_pp}</td>
                    <td className="py-1.5 text-[var(--cont-textMuted)]">{pp.fecha_expedicion}</td>
                    <td className="py-1.5 text-right font-mono text-[var(--cont-sidebarText)]">{fmtMoney(pp.valor_pago)}</td>
                    <td className="py-1.5 text-right">
                      <button
                        disabled={isPending}
                        onClick={() => generar({ tipo_documento: 'PP', referencia_id: pp.id })}
                        className="rounded px-2 py-0.5 font-mono text-[9px] font-bold text-white disabled:opacity-50 transition-colors"
                        style={{ backgroundColor: 'var(--cont-secondary)' }}
                      >
                        {isPending ? '...' : 'GENERAR'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}

// ── Panel Presupuestal ────────────────────────────────────────────

function PanelPresupuestal({ pendientes }: { pendientes: PendientesPresupuestal | undefined }) {
  const navigate = useNavigate()
  const { data: dashboard } = useDashboardContabilidad()
  const pres = dashboard?.por_modulo?.presupuestal
  const recientes = (dashboard?.actividades_recientes ?? []).filter(
    (a) => a.referencia_modulo?.startsWith('PRESUPUESTO')
  )

  return (
    <div className="space-y-4">
      {/* Contadores */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'CAUSACIONES OP', valor: pres?.causaciones_op ?? 0, color: 'var(--cont-primary)' },
          { label: 'EGRESOS PP',     valor: pres?.egresos_pp ?? 0,     color: 'var(--cont-secondary)' },
          { label: 'ING. RECONOCIDOS', valor: pres?.ingresos_rec ?? 0, color: 'var(--cont-success)' },
          { label: 'ING. RECAUDADOS',  valor: pres?.ingresos_rca ?? 0, color: 'var(--cont-warning)' },
        ].map((item) => (
          <div key={item.label} className="rounded-lg border border-[var(--cont-border)] bg-[var(--cont-sidebar)] p-3">
            <p className="font-mono text-[9px] font-bold tracking-widest text-[var(--cont-textMuted)]">{item.label}</p>
            <p className="mt-1 text-2xl font-black" style={{ color: item.color }}>{fmt(item.valor)}</p>
          </div>
        ))}
      </div>

      {/* Pendientes */}
      {pendientes && (pendientes.ops_sin_comprobante > 0 || pendientes.pps_sin_comprobante > 0) && (
        <PendientesTable pendientes={pendientes} />
      )}

      {/* Actividad reciente */}
      <div>
        <div className="mb-2 flex items-center justify-between">
          <p className="font-mono text-[9px] font-bold tracking-widest text-[var(--cont-textMuted)]">COMPROBANTES RECIENTES</p>
          <button
            className="font-mono text-[9px] font-bold text-[var(--cont-primary)] hover:underline"
            onClick={() => navigate(`${BASE}/asientos?modulo=presupuestal`)}
          >
            VER TODOS →
          </button>
        </div>
        <TablaActividad items={recientes.slice(0, 5)} emptyMsg="Sin comprobantes presupuestales en esta vigencia" />
      </div>
    </div>
  )
}

// ── NominaTable ───────────────────────────────────────────────────

function NominaTable({ periodos }: { periodos: Array<{ id: number; nombre: string; fecha_inicio: string; fecha_fin: string }> }) {
  const { mutate: generar, isPending } = useGenerarComprobante()
  return (
    <div className="mt-2 overflow-x-auto">
      <table className="w-full text-[11px]">
        <thead>
          <tr className="border-b border-[var(--cont-border)] text-[var(--cont-textMuted)] font-mono text-[9px]">
            <th className="py-1 text-left">PERÍODO</th>
            <th className="py-1 text-left">INICIO</th>
            <th className="py-1 text-left">FIN</th>
            <th className="py-1 text-right"></th>
          </tr>
        </thead>
        <tbody>
          {periodos.map((p) => (
            <tr key={p.id} className="border-b border-[var(--cont-border)]/50">
              <td className="py-1.5 font-mono text-[var(--cont-sidebarText)]">{p.nombre}</td>
              <td className="py-1.5 text-[var(--cont-textMuted)]">{p.fecha_inicio}</td>
              <td className="py-1.5 text-[var(--cont-textMuted)]">{p.fecha_fin}</td>
              <td className="py-1.5 text-right">
                <button
                  disabled={isPending}
                  onClick={() => generar({ tipo_documento: 'NOMINA_PERIODO', referencia_id: p.id })}
                  className="rounded px-2 py-0.5 font-mono text-[9px] font-bold text-white disabled:opacity-50 transition-colors"
                  style={{ backgroundColor: 'var(--cont-secondary)' }}
                >
                  {isPending ? '...' : 'GENERAR'}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// ── Panel Nómina ──────────────────────────────────────────────────

function PanelNomina({ pendientes }: { pendientes: PendientesNomina | undefined }) {
  const navigate = useNavigate()
  const { data: dashboard } = useDashboardContabilidad()
  const nom = dashboard?.por_modulo?.nomina
  const recientes = (dashboard?.actividades_recientes ?? []).filter(
    (a) => a.referencia_modulo?.startsWith('NOMINA')
  )

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-3 gap-3">
        {[
          { label: 'CAUSACIONES NÓMINA', valor: nom?.causaciones ?? 0, color: 'var(--cont-secondary)' },
          { label: 'EGRESOS NÓMINA',     valor: nom?.egresos ?? 0,     color: 'var(--cont-primary)' },
          { label: 'COMPROBANTES PILA',  valor: nom?.pila ?? 0,        color: 'var(--cont-success)' },
        ].map((item) => (
          <div key={item.label} className="rounded-lg border border-[var(--cont-border)] bg-[var(--cont-sidebar)] p-3">
            <p className="font-mono text-[9px] font-bold tracking-widest text-[var(--cont-textMuted)]">{item.label}</p>
            <p className="mt-1 text-2xl font-black" style={{ color: item.color }}>{fmt(item.valor)}</p>
          </div>
        ))}
      </div>

      {pendientes && pendientes.periodos_sin_comprobante > 0 && (
        <div className="rounded-lg border border-[var(--cont-warning)] bg-[var(--cont-warning)]/5 p-3">
          <p className="font-mono text-[9px] font-bold tracking-widest text-[var(--cont-warning)]">PENDIENTES</p>
          <p className="mt-1 text-xs text-[var(--cont-sidebarText)]">
            Periodos aprobados sin comprobante: <strong className="text-[var(--cont-warning)]">{pendientes.periodos_sin_comprobante}</strong>
          </p>
          {pendientes.detalle.length > 0 && (
            <NominaTable periodos={pendientes.detalle} />
          )}
        </div>
      )}

      <div>
        <div className="mb-2 flex items-center justify-between">
          <p className="font-mono text-[9px] font-bold tracking-widest text-[var(--cont-textMuted)]">COMPROBANTES RECIENTES</p>
          <button
            className="font-mono text-[9px] font-bold text-[var(--cont-secondary)] hover:underline"
            onClick={() => navigate(`${BASE}/comprobantes-nomina`)}
          >
            VER TODOS →
          </button>
        </div>
        <TablaActividad items={recientes.slice(0, 5)} emptyMsg="Sin comprobantes de nómina en esta vigencia" />
      </div>
    </div>
  )
}

// ── Panel Libros y Reportes ───────────────────────────────────────

function PanelLibros() {
  const navigate = useNavigate()
  const LINKS = [
    { label: 'LIBRO DIARIO',           desc: 'Registro cronológico de movimientos', path: `${BASE}/libro-diario`,         color: 'var(--cont-primary)' },
    { label: 'LIBRO MAYOR',            desc: 'Saldos por cuenta contable',          path: `${BASE}/libro-mayor`,          color: 'var(--cont-secondary)' },
    { label: 'BALANCE COMPROBACIÓN',   desc: 'Verificación de partida doble',       path: `${BASE}/balance-comprobacion`, color: 'var(--cont-success)' },
    { label: 'ESTADOS FINANCIEROS',    desc: 'ESF, ERI, EFE, ECPN — RCP',          path: `${BASE}/estados-financieros`,  color: 'var(--cont-warning)' },
    { label: 'NOTAS A LOS EF',         desc: 'Revelaciones NICSP',                  path: `${BASE}/notas`,               color: 'var(--cont-primary)' },
    { label: 'EXPORTACIÓN REPORTES',   desc: 'CHIP, SIA, SUI — CGN',               path: `${BASE}/exportacion-reportes`, color: 'var(--cont-secondary)' },
  ]
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
      {LINKS.map((link) => (
        <button
          key={link.path}
          onClick={() => navigate(link.path)}
          className="rounded-lg border border-[var(--cont-border)] bg-[var(--cont-sidebar)] p-4 text-left transition-all hover:scale-[1.01] hover:shadow-md"
        >
          <div className="mb-1 flex items-center gap-2">
            <span className="inline-block h-2 w-2 rounded-full" style={{ backgroundColor: link.color }} />
            <span className="font-mono text-[10px] font-bold tracking-widest" style={{ color: link.color }}>
              {link.label}
            </span>
          </div>
          <p className="text-[11px] text-[var(--cont-textMuted)]">{link.desc}</p>
        </button>
      ))}
    </div>
  )
}

// ── Panel Ingresos ────────────────────────────────────────────────

function PanelIngresos() {
  const navigate = useNavigate()
  const { data: dashboard } = useDashboardContabilidad()
  const pres = dashboard?.por_modulo?.presupuestal
  const recientes = (dashboard?.actividades_recientes ?? []).filter(
    (a) => a.referencia_modulo?.startsWith('PRESUPUESTO_INGRESO')
  )

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3">
        {[
          { label: 'RECONOCIMIENTOS',   valor: pres?.ingresos_rec ?? 0, color: 'var(--cont-success)' },
          { label: 'RECAUDOS EN BANCO', valor: pres?.ingresos_rca ?? 0, color: 'var(--cont-primary)' },
        ].map((item) => (
          <div key={item.label} className="rounded-lg border border-[var(--cont-border)] bg-[var(--cont-sidebar)] p-3">
            <p className="font-mono text-[9px] font-bold tracking-widest text-[var(--cont-textMuted)]">{item.label}</p>
            <p className="mt-1 text-2xl font-black" style={{ color: item.color }}>{fmt(item.valor)}</p>
          </div>
        ))}
      </div>

      <div>
        <div className="mb-2 flex items-center justify-between">
          <p className="font-mono text-[9px] font-bold tracking-widest text-[var(--cont-textMuted)]">RECIBOS DE CAJA RECIENTES</p>
          <button
            className="font-mono text-[9px] font-bold text-[var(--cont-success)] hover:underline"
            onClick={() => navigate(`${BASE}/asientos?modulo=ingresos`)}
          >
            VER TODOS →
          </button>
        </div>
        <TablaActividad items={recientes.slice(0, 5)} emptyMsg="Sin recibos de caja en esta vigencia" />
      </div>
    </div>
  )
}

// ── Definición de tabs ────────────────────────────────────────────

type TabKey = 'presupuestal' | 'nomina' | 'ingresos' | 'libros' | 'contratacion' | 'comercial'

interface Tab {
  key: TabKey
  label: string
  color: string
}

const TABS: Tab[] = [
  { key: 'presupuestal', label: 'PRESUPUESTAL',     color: 'var(--cont-primary)' },
  { key: 'nomina',       label: 'NÓMINA',            color: 'var(--cont-secondary)' },
  { key: 'ingresos',     label: 'INGRESOS',          color: 'var(--cont-success)' },
  { key: 'libros',       label: 'LIBROS Y REPORTES', color: 'var(--cont-warning)' },
  { key: 'contratacion', label: 'CONTRATACIÓN',      color: 'var(--cont-neutro)' },
  { key: 'comercial',    label: 'COMERCIAL',         color: 'var(--cont-neutro)' },
]

// ── ModuleSlider ──────────────────────────────────────────────────

export const ModuleSlider: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabKey>('presupuestal')
  const { data: dashboard, isLoading } = useDashboardContabilidad()
  const { data: pendientes } = useComprobantesPendientes()

  const pendientesPresupuestal = pendientes?.presupuestal && !('error' in pendientes.presupuestal)
    ? (pendientes.presupuestal as PendientesPresupuestal)
    : undefined

  const pendientesNomina = pendientes?.nomina && !('error' in pendientes.nomina)
    ? (pendientes.nomina as PendientesNomina)
    : undefined

  // Badges de pendientes por tab
  const badgePres = (pendientesPresupuestal?.ops_sin_comprobante ?? 0) +
                    (pendientesPresupuestal?.pps_sin_comprobante ?? 0)
  const badgeNom  = pendientesNomina?.periodos_sin_comprobante ?? 0

  const badges: Record<TabKey, number> = {
    presupuestal: badgePres,
    nomina:       badgeNom,
    ingresos:     0,
    libros:       0,
    contratacion: 0,
    comercial:    0,
  }

  return (
    <div className="rounded-lg border border-[var(--cont-border)] overflow-hidden">
      {/* Tab Bar */}
      <div className="flex overflow-x-auto border-b border-[var(--cont-border)] bg-[var(--cont-sidebar)]">
        {TABS.map((tab) => {
          const isActive = activeTab === tab.key
          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`flex shrink-0 items-center gap-1.5 px-5 py-3 font-mono text-[10px] font-bold tracking-widest transition-colors ${
                isActive
                  ? 'border-b-2 text-[var(--cont-textActive)]'
                  : 'text-[var(--cont-textMuted)] hover:text-[var(--cont-sidebarText)]'
              }`}
              style={isActive ? { borderBottomColor: tab.color, color: tab.color } : {}}
            >
              {tab.label}
              {badges[tab.key] > 0 && (
                <BadgeCount count={badges[tab.key]} color={tab.key === 'nomina' ? 'blue' : 'orange'} />
              )}
            </button>
          )
        })}
      </div>

      {/* Panel Content */}
      <div className="p-5">
        {isLoading ? (
          <div className="flex h-32 items-center justify-center">
            <span className="font-mono text-[11px] text-[var(--cont-textMuted)]">CARGANDO...</span>
          </div>
        ) : (
          <>
            {activeTab === 'presupuestal' && (
              <PanelPresupuestal pendientes={pendientesPresupuestal} />
            )}
            {activeTab === 'nomina' && (
              <PanelNomina pendientes={pendientesNomina} />
            )}
            {activeTab === 'ingresos' && (
              <PanelIngresos />
            )}
            {activeTab === 'libros' && (
              <PanelLibros />
            )}
            {activeTab === 'contratacion' && (
              <PanelPlaceholder titulo="CONTRATACIÓN" desc="Comprobantes de gastos contractuales — Ley 80/1993" />
            )}
            {activeTab === 'comercial' && (
              <PanelPlaceholder titulo="COMERCIAL" desc="Comprobantes de facturación y recaudos" />
            )}
          </>
        )}
      </div>
    </div>
  )
}

export default ModuleSlider
