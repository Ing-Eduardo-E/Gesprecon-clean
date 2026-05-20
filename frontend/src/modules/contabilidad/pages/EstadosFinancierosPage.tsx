/**
 * EstadosFinancierosPage
 * Estados Financieros RCP-CGN — generados desde el balance de comprobación.
 * GET /balance-comprobacion/estados_financieros/?vigencia=X&tipo_entidad=Y
 *
 * Secciones:
 *   - ESF: Estado de Situación Financiera (Activos / Pasivos / Patrimonio)
 *   - ERI: Estado de Resultados Integral (Ingresos / Gastos)
 *   - ECPN: Estado de Cambios en el Patrimonio Neto
 *   - EFE: Estado de Flujos de Efectivo (método directo)
 */

import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import api from '@/services/api'
import './EstadosFinancierosPage.css'

const CONT_API = '/contabilidad'

interface LineaEF {
  cuenta_id: number
  codigo: string
  denominacion: string
  clase: string
  nivel: number
  naturaleza: string
  saldo_inicial: number
  debitos: number
  creditos: number
  saldo_final: number
}

interface SituacionFinanciera {
  activos: LineaEF[]
  pasivos: LineaEF[]
  patrimonio: LineaEF[]
  total_activos: number
  total_pasivos_patrimonio: number
  cuadra: boolean
}

interface Resultados {
  ingresos: LineaEF[]
  gastos: LineaEF[]
  total_ingresos: number
  total_gastos: number
  resultado_ejercicio: number
  superavit: boolean
}

interface EstadosData {
  situacion_financiera: SituacionFinanciera
  resultados: Resultados
  comparativo?: {
    vigencia: number
    situacion_financiera: {
      activos: LineaEF[]
      pasivos: LineaEF[]
      patrimonio: LineaEF[]
      total_activos: number
      total_pasivos_patrimonio: number
    }
    resultados: {
      ingresos: LineaEF[]
      gastos: LineaEF[]
      total_ingresos: number
      total_gastos: number
      resultado_ejercicio: number
    }
  } | null
}

interface ComponenteECPN {
  codigo: string
  nombre: string
  saldo_inicial: number
  movimientos_debito: number
  movimientos_credito: number
  saldo_final: number
  variacion: number
}

interface ECPNData {
  vigencia: number
  tipo_entidad: string
  componentes: ComponenteECPN[]
  total_saldo_inicial: number
  total_saldo_final: number
  total_variacion: number
  comparativo: {
    vigencia: number
    componentes: ComponenteECPN[]
    total_saldo_inicial: number
    total_saldo_final: number
    total_variacion: number
  } | null
  metadatos: { empresa: string; nit: string; marco_normativo: string }
}

interface DetalleEFE {
  comprobante_id: number | null
  concepto: string
  monto: number
}

interface CategoriaEFE {
  nombre: string
  subtotal: number
  detalle: DetalleEFE[]
}

interface EFEData {
  vigencia: number
  tipo_entidad: string
  metodo: string
  operacion: CategoriaEFE
  inversion: CategoriaEFE
  financiacion: CategoriaEFE
  efectivo_inicio: number
  efectivo_fin: number
  variacion_efectivo: number
  flujo_total_calculado: number
  cuadra: boolean
  comparativo: {
    vigencia: number
    operacion: CategoriaEFE
    inversion: CategoriaEFE
    financiacion: CategoriaEFE
    efectivo_inicio: number
    efectivo_fin: number
    variacion_efectivo: number
  } | null
  metadatos: { empresa: string; nit: string; marco_normativo: string }
}

type Tab = 'esf' | 'eri' | 'ecpn' | 'efe'

const TAB_COLOR_MAP: Record<string, { active: string; dot: string; color: string }> = {
  esf: { active: 'ef-tab--active-blue', dot: 'ef-dot-blue', color: 'ef-color-blue' },
  eri: { active: 'ef-tab--active-green', dot: 'ef-dot-green', color: 'ef-color-green' },
  ecpn: { active: 'ef-tab--active-purple', dot: 'ef-dot-purple', color: 'ef-color-purple' },
  efe: { active: 'ef-tab--active-orange', dot: 'ef-dot-orange', color: 'ef-color-orange' },
}

const TABS: { id: Tab; label: string }[] = [
  { id: 'esf', label: 'Situación Financiera' },
  { id: 'eri', label: 'Resultado Integral' },
  { id: 'ecpn', label: 'Cambios Patrimonio' },
  { id: 'efe', label: 'Flujos de Efectivo' },
]

const formatCOP = (v: number) =>
  v.toLocaleString('es-CO', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

// Accent color classes for each section in the financial statements
const SECCION_COLORS: Record<string, { dot: string; color: string }> = {
  ACTIVOS: { dot: 'ef-dot-blue', color: 'ef-color-blue' },
  PASIVOS: { dot: 'ef-dot-red', color: 'ef-color-red' },
  PATRIMONIO: { dot: 'ef-dot-purple', color: 'ef-color-purple' },
  INGRESOS: { dot: 'ef-dot-green', color: 'ef-color-green' },
  GASTOS: { dot: 'ef-dot-orange', color: 'ef-color-orange' },
}

// Sub-componente para cada fila con indentación dinámica (evita style inline)
const RowEF: React.FC<{ linea: LineaEF; color: string }> = ({ linea: l, color }) => {
  const ref = React.useRef<HTMLDivElement>(null)
  React.useEffect(() => {
    if (ref.current) ref.current.style.paddingLeft = `${16 + (l.nivel - 1) * 14}px`
  }, [l.nivel])
  return (
    <div
      ref={ref}
      className="flex items-center gap-3 pr-4 py-2 border-b ef-section-row"
    >
      <span className="font-mono text-[10px] ef-text-muted">{l.codigo}</span>
      <span className="text-xs flex-1 ef-text-base">{l.denominacion}</span>
      <span className={`font-mono text-xs ${color}`}>
        {l.saldo_final !== 0 ? formatCOP(Math.abs(l.saldo_final)) : '—'}
      </span>
    </div>
  )
}

const renderSeccion = (
  titulo: string,
  lineas: LineaEF[],
  total: number,
) => {
  const s = SECCION_COLORS[titulo] ?? { dot: 'ef-dot-blue', color: 'ef-color-blue' }
  return (
    <div>
      <div className={`flex items-center gap-2 px-4 py-3 border-b ef-section-header`}>
        <span className={`h-2 w-2 rounded-full ${s.dot}`} />
        <span className={`text-xs font-bold tracking-widest font-mono ${s.color}`}>
          {titulo}
        </span>
        <span className={`ml-auto font-mono text-sm font-bold ${s.color}`}>
          {formatCOP(total)}
        </span>
      </div>
      {lineas.map((l, i) => (
        <RowEF key={i} linea={l} color={s.color} />
      ))}
      <div className="flex items-center gap-3 px-4 py-2 ef-section-total">
        <span className="text-xs font-bold flex-1 ef-text-active">
          TOTAL {titulo}
        </span>
        <span className={`font-mono text-sm font-bold ${s.color}`}>
          {formatCOP(total)}
        </span>
      </div>
    </div>
  )
}

const EstadosFinancierosPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const anio = vigenciaActual?.anio ?? new Date().getFullYear()

  const [tab, setTab] = useState<Tab>('esf')
  const [data, setData] = useState<EstadosData | null>(null)
  const [ecpnData, setEcpnData] = useState<ECPNData | null>(null)
  const [efeData, setEfeData] = useState<EFEData | null>(null)
  const [loading, setLoading] = useState(false)

  const generar = async () => {
    setLoading(true)
    setData(null)
    setEcpnData(null)
    setEfeData(null)
    try {
      // Cargar ESF/ERI + comparativo
      const resp = await api.get(
        `${CONT_API}/balance-comprobacion/estados_financieros/?vigencia=${anio}`
      )
      if (resp.data.success) {
        setData(resp.data)
      } else {
        toast.error(resp.data.message || 'Error al generar los estados financieros')
      }

      // Cargar ECPN
      const respEcpn = await api.get(
        `${CONT_API}/ecpn/generar/?vigencia=${anio}`
      )
      if (respEcpn.data.success) {
        setEcpnData(respEcpn.data)
      }

      // Cargar EFE
      const respEfe = await api.get(
        `${CONT_API}/efe/generar/?vigencia=${anio}`
      )
      if (respEfe.data.success) {
        setEfeData(respEfe.data)
      }
    } catch {
      toast.error('Error al generar los estados financieros')
    } finally {
      setLoading(false)
    }
  }

  const sf = data?.situacion_financiera
  const ri = data?.resultados

  return (
    <div className="ef-page space-y-5">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="h-3 w-3 rounded-full inline-block ef-accent-dot" />
            <span className="font-mono text-[10px] font-bold tracking-widest ef-text-green">
              CONTABILIDAD / ESTADOS FINANCIEROS
            </span>
          </div>
          <h1 className="text-2xl font-black ef-text-active">
            Estados Financieros
          </h1>
          <p className="text-sm mt-1 ef-text-muted">
            RCP-CGN — Vigencia {anio}
          </p>
        </div>
        <button
          onClick={() => navigate('/dashboard/contabilidad')}
          className="text-xs px-3 py-1.5 rounded border ef-btn-secondary"
        >
          ← Volver
        </button>
      </div>

      {/* Generar */}
      <div className="flex gap-4 items-center p-4 rounded-lg border ef-card">
        <div className="flex-1">
          <p className="text-xs ef-text-muted">
            Genera los estados financieros a partir de los asientos contabilizados en la vigencia {anio}.
          </p>
        </div>
        <button
          onClick={generar}
          disabled={loading}
          className="px-5 py-2 rounded font-bold text-sm disabled:opacity-50 ef-btn-primary"
        >
          {loading ? 'Generando...' : 'Generar Estados Financieros'}
        </button>
      </div>

      {/* Tabs */}
      <div className="flex gap-1">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`px-4 py-2 rounded text-xs font-bold transition-all ${tab === t.id ? TAB_COLOR_MAP[t.id].active : 'ef-tab'
              }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Content */}
      {!data && !loading && (
        <div className="ef-card p-10 text-center">
          <p className="text-sm ef-text-muted">
            Presiona "Generar Estados Financieros" para visualizar los estados de la vigencia {anio}.
          </p>
        </div>
      )}

      {loading && (
        <div className="flex items-center justify-center py-20">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-solid ef-spinner" />
        </div>
      )}

      {/* ESF */}
      {data && tab === 'esf' && sf && (
        <div className="ef-card overflow-hidden">
          <div className="px-4 py-3 border-b flex items-center justify-between ef-esf-header">
            <span className="font-bold text-sm ef-text-active">
              Estado de Situación Financiera (ESF)
            </span>
            <span className={`text-xs px-2 py-0.5 rounded font-bold ${sf.cuadra ? 'ef-badge-ok' : 'ef-badge-err'}`}>
              {sf.cuadra ? '✓ Cuadra' : '✗ Descuadrado'}
            </span>
          </div>
          {renderSeccion('ACTIVOS', sf.activos, sf.total_activos)}
          {renderSeccion('PASIVOS', sf.pasivos, sf.pasivos.reduce((s, l) => s + l.saldo_final, 0))}
          {renderSeccion('PATRIMONIO', sf.patrimonio, sf.patrimonio.reduce((s, l) => s + l.saldo_final, 0))}
          <div className="flex items-center gap-3 px-4 py-3 border-t ef-esf-footer">
            <span className="text-xs font-bold flex-1 ef-text-active">
              TOTAL PASIVOS + PATRIMONIO
            </span>
            <span className="font-mono text-sm font-bold ef-color-blue">
              {formatCOP(sf.total_pasivos_patrimonio)}
            </span>
          </div>
          {data.comparativo?.situacion_financiera && (
            <div className="px-4 py-2 border-t flex items-center gap-4 ef-section-header">
              <span className="text-[10px] font-mono ef-text-muted flex-1">
                COMPARATIVO {data.comparativo.vigencia}
              </span>
              <span className="text-[10px] font-mono ef-text-muted">
                Activos: {formatCOP(data.comparativo.situacion_financiera.total_activos)}
              </span>
              <span className="text-[10px] font-mono ef-text-muted">
                P+P: {formatCOP(data.comparativo.situacion_financiera.total_pasivos_patrimonio)}
              </span>
            </div>
          )}
        </div>
      )}

      {/* ERI */}
      {data && tab === 'eri' && ri && (
        <div className="ef-card overflow-hidden">
          <div className="px-4 py-3 border-b flex items-center justify-between ef-eri-header">
            <span className="font-bold text-sm ef-text-active">
              Estado de Resultado Integral (ERI)
            </span>
            <span className={`text-xs px-2 py-0.5 rounded font-bold ${ri.superavit ? 'ef-badge-ok' : 'ef-badge-err'}`}>
              {ri.superavit ? 'Superávit' : 'Déficit'}
            </span>
          </div>
          {renderSeccion('INGRESOS', ri.ingresos, ri.total_ingresos)}
          {renderSeccion('GASTOS', ri.gastos, ri.total_gastos)}
          <div className="flex items-center gap-3 px-4 py-3 border-t ef-eri-footer">
            <span className="text-xs font-bold flex-1 ef-text-active">
              RESULTADO DEL EJERCICIO
            </span>
            <span className={`font-mono text-sm font-bold ${ri.resultado_ejercicio >= 0 ? 'ef-color-green' : 'ef-color-red'}`}>
              {ri.resultado_ejercicio >= 0 ? '+' : ''}{formatCOP(ri.resultado_ejercicio)}
            </span>
          </div>
          {data.comparativo?.resultados && (
            <div className="px-4 py-2 border-t flex items-center gap-4 ef-section-header">
              <span className="text-[10px] font-mono ef-text-muted flex-1">
                COMPARATIVO {data.comparativo.vigencia}
              </span>
              <span className="text-[10px] font-mono ef-text-muted">
                Ingresos: {formatCOP(data.comparativo.resultados.total_ingresos)}
              </span>
              <span className="text-[10px] font-mono ef-text-muted">
                Gastos: {formatCOP(data.comparativo.resultados.total_gastos)}
              </span>
              <span className={`text-[10px] font-mono ${data.comparativo.resultados.resultado_ejercicio >= 0 ? 'ef-color-green' : 'ef-color-red'}`}>
                Resultado: {data.comparativo.resultados.resultado_ejercicio >= 0 ? '+' : ''}{formatCOP(data.comparativo.resultados.resultado_ejercicio)}
              </span>
            </div>
          )}
        </div>
      )}

      {/* ECPN */}
      {data && tab === 'ecpn' && ecpnData && (
        <div className="ef-card overflow-hidden">
          <div className="px-4 py-3 border-b flex items-center justify-between" style={{ borderLeftColor: 'var(--ef-purple)' }}>
            <span className="font-bold text-sm ef-text-active">
              Estado de Cambios en el Patrimonio Neto (ECPN)
            </span>
            <span className="text-xs ef-text-muted">
              {ecpnData.metadatos.marco_normativo}
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b ef-section-header">
                  <th className="px-4 py-2 text-left font-bold ef-text-active">Componente</th>
                  <th className="px-3 py-2 text-right font-bold ef-text-muted">Saldo Inicial</th>
                  <th className="px-3 py-2 text-right font-bold ef-text-muted">Débitos</th>
                  <th className="px-3 py-2 text-right font-bold ef-text-muted">Créditos</th>
                  <th className="px-3 py-2 text-right font-bold ef-text-active">Saldo Final</th>
                  <th className="px-3 py-2 text-right font-bold ef-color-purple">Variación</th>
                  {ecpnData.comparativo && (
                    <th className="px-3 py-2 text-right font-bold ef-text-muted">
                      {ecpnData.comparativo.vigencia}
                    </th>
                  )}
                </tr>
              </thead>
              <tbody>
                {ecpnData.componentes.map((c, i) => {
                  const compAnt = ecpnData.comparativo?.componentes.find(ca => ca.codigo === c.codigo)
                  return (
                    <tr key={i} className="border-b ef-section-row">
                      <td className="px-4 py-2 font-mono">
                        <span className="ef-text-muted mr-2">{c.codigo}</span>
                        <span className="ef-text-base">{c.nombre}</span>
                      </td>
                      <td className="px-3 py-2 text-right font-mono ef-text-muted">
                        {c.saldo_inicial !== 0 ? formatCOP(c.saldo_inicial) : '—'}
                      </td>
                      <td className="px-3 py-2 text-right font-mono ef-color-red">
                        {c.movimientos_debito !== 0 ? formatCOP(c.movimientos_debito) : '—'}
                      </td>
                      <td className="px-3 py-2 text-right font-mono ef-color-green">
                        {c.movimientos_credito !== 0 ? formatCOP(c.movimientos_credito) : '—'}
                      </td>
                      <td className="px-3 py-2 text-right font-mono font-bold ef-text-active">
                        {c.saldo_final !== 0 ? formatCOP(c.saldo_final) : '—'}
                      </td>
                      <td className={`px-3 py-2 text-right font-mono font-bold ${c.variacion >= 0 ? 'ef-color-green' : 'ef-color-red'}`}>
                        {c.variacion !== 0 ? `${c.variacion > 0 ? '+' : ''}${formatCOP(c.variacion)}` : '—'}
                      </td>
                      {ecpnData.comparativo && (
                        <td className="px-3 py-2 text-right font-mono ef-text-muted">
                          {compAnt && compAnt.saldo_final !== 0 ? formatCOP(compAnt.saldo_final) : '—'}
                        </td>
                      )}
                    </tr>
                  )
                })}
              </tbody>
              <tfoot>
                <tr className="border-t ef-section-total">
                  <td className="px-4 py-3 font-bold ef-text-active">TOTAL PATRIMONIO</td>
                  <td className="px-3 py-3 text-right font-mono font-bold ef-text-active">
                    {formatCOP(ecpnData.total_saldo_inicial)}
                  </td>
                  <td colSpan={2} />
                  <td className="px-3 py-3 text-right font-mono font-bold ef-color-purple">
                    {formatCOP(ecpnData.total_saldo_final)}
                  </td>
                  <td className={`px-3 py-3 text-right font-mono font-bold ${ecpnData.total_variacion >= 0 ? 'ef-color-green' : 'ef-color-red'}`}>
                    {ecpnData.total_variacion > 0 ? '+' : ''}{formatCOP(ecpnData.total_variacion)}
                  </td>
                  {ecpnData.comparativo && (
                    <td className="px-3 py-3 text-right font-mono font-bold ef-text-muted">
                      {formatCOP(ecpnData.comparativo.total_saldo_final)}
                    </td>
                  )}
                </tr>
              </tfoot>
            </table>
          </div>
        </div>
      )}

      {data && tab === 'ecpn' && !ecpnData && !loading && (
        <div className="ef-card p-8 text-center">
          <p className="text-sm ef-text-muted">No hay datos de patrimonio para esta vigencia.</p>
        </div>
      )}

      {/* EFE */}
      {data && tab === 'efe' && efeData && (
        <div className="ef-card overflow-hidden">
          <div className="px-4 py-3 border-b flex items-center justify-between">
            <span className="font-bold text-sm ef-text-active">
              Estado de Flujos de Efectivo (EFE)
            </span>
            <div className="flex items-center gap-3">
              <span className="text-xs ef-text-muted">
                Método {efeData.metodo} · {efeData.metadatos.marco_normativo}
              </span>
              <span className={`text-xs px-2 py-0.5 rounded font-bold ${efeData.cuadra ? 'ef-badge-ok' : 'ef-badge-err'}`}>
                {efeData.cuadra ? '✓ Cuadra' : '✗ Descuadrado'}
              </span>
            </div>
          </div>

          {/* Efectivo Inicial */}
          <div className="flex items-center gap-3 px-4 py-3 border-b ef-section-header">
            <span className="text-xs font-bold ef-text-active flex-1">
              EFECTIVO AL INICIO DEL PERÍODO
            </span>
            <span className="font-mono text-sm font-bold ef-color-blue">
              {formatCOP(efeData.efectivo_inicio)}
            </span>
            {efeData.comparativo && (
              <span className="font-mono text-xs ef-text-muted ml-4">
                {formatCOP(efeData.comparativo.efectivo_inicio)}
              </span>
            )}
          </div>

          {/* Categorías */}
          {(['operacion', 'inversion', 'financiacion'] as const).map((cat) => {
            const data_cat = efeData[cat]
            const cat_ant = efeData.comparativo?.[cat]
            const catColor = cat === 'operacion' ? 'ef-color-green' : cat === 'inversion' ? 'ef-color-blue' : 'ef-color-purple'
            const catDot = cat === 'operacion' ? 'ef-dot-green' : cat === 'inversion' ? 'ef-dot-blue' : 'ef-dot-purple'

            return (
              <div key={cat}>
                <div className="flex items-center gap-2 px-4 py-3 border-b ef-section-header">
                  <span className={`h-2 w-2 rounded-full ${catDot}`} />
                  <span className={`text-xs font-bold tracking-widest font-mono ${catColor}`}>
                    {data_cat.nombre.toUpperCase()}
                  </span>
                  <span className={`ml-auto font-mono text-sm font-bold ${catColor}`}>
                    {data_cat.subtotal >= 0 ? '+' : ''}{formatCOP(data_cat.subtotal)}
                  </span>
                  {cat_ant && (
                    <span className="font-mono text-xs ef-text-muted ml-4">
                      {cat_ant.subtotal >= 0 ? '+' : ''}{formatCOP(cat_ant.subtotal)}
                    </span>
                  )}
                </div>
                {data_cat.detalle.slice(0, 10).map((d, i) => (
                  <div key={i} className="flex items-center gap-3 px-4 pl-8 py-2 border-b ef-section-row">
                    <span className="text-xs flex-1 ef-text-base truncate">{d.concepto}</span>
                    <span className={`font-mono text-xs ${d.monto >= 0 ? 'ef-color-green' : 'ef-color-red'}`}>
                      {d.monto >= 0 ? '+' : ''}{formatCOP(d.monto)}
                    </span>
                  </div>
                ))}
              </div>
            )
          })}

          {/* Variación neta */}
          <div className="flex items-center gap-3 px-4 py-3 border-t border-b ef-section-total">
            <span className="text-xs font-bold flex-1 ef-text-active">
              VARIACIÓN NETA DEL EFECTIVO
            </span>
            <span className={`font-mono text-sm font-bold ${efeData.variacion_efectivo >= 0 ? 'ef-color-green' : 'ef-color-red'}`}>
              {efeData.variacion_efectivo >= 0 ? '+' : ''}{formatCOP(efeData.variacion_efectivo)}
            </span>
            {efeData.comparativo && (
              <span className="font-mono text-xs ef-text-muted ml-4">
                {efeData.comparativo.variacion_efectivo >= 0 ? '+' : ''}{formatCOP(efeData.comparativo.variacion_efectivo)}
              </span>
            )}
          </div>

          {/* Efectivo Final */}
          <div className="flex items-center gap-3 px-4 py-3 ef-esf-footer">
            <span className="text-xs font-bold flex-1 ef-text-active">
              EFECTIVO AL FINAL DEL PERÍODO
            </span>
            <span className="font-mono text-sm font-bold ef-color-blue">
              {formatCOP(efeData.efectivo_fin)}
            </span>
            {efeData.comparativo && (
              <span className="font-mono text-xs ef-text-muted ml-4">
                {formatCOP(efeData.comparativo.efectivo_fin)}
              </span>
            )}
          </div>
        </div>
      )}

      {data && tab === 'efe' && !efeData && !loading && (
        <div className="ef-card p-8 text-center">
          <p className="text-sm ef-text-muted">No hay datos de flujos de efectivo para esta vigencia.</p>
        </div>
      )}
    </div>
  )
}

export default EstadosFinancierosPage
