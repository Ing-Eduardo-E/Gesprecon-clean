/**
 * ContabilidadDashboardPage
 * Dashboard principal del modulo de Contabilidad Publica RCP-CGN
 */

import React from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Home } from 'lucide-react'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { ModuleSlider } from '../components/dashboard/ModuleSlider'
import { useDashboardContabilidad } from '../hooks/useComprobantesModulo'
import './ContabilidadDashboard.css'

const BASE = '/dashboard/contabilidad'

type AccentColor = 'purple' | 'blue' | 'green' | 'orange' | 'slate'

const ACCENT_CLASSES: Record<AccentColor, string> = {
  purple: 'text-[var(--cont-primary)]',
  blue:   'text-[var(--cont-secondary)]',
  green:  'text-[var(--cont-success)]',
  orange: 'text-[var(--cont-warning)]',
  slate:  'text-[var(--cont-neutro)]',
}

const DOT_CLASSES: Record<AccentColor, string> = {
  purple: 'bg-[var(--cont-primary)]',
  blue:   'bg-[var(--cont-secondary)]',
  green:  'bg-[var(--cont-success)]',
  orange: 'bg-[var(--cont-warning)]',
  slate:  'bg-[var(--cont-neutro)]',
}

interface KPICardProps {
  label: string
  value: string | number
  sub?: string
  accent?: AccentColor
}

const KPICard: React.FC<KPICardProps> = ({ label, value, sub, accent = 'purple' }) => (
  <div className="cont-kpi-card rounded-lg border p-5 flex flex-col gap-2">
    <span className="cont-kpi-label">{label}</span>
    <span className={`text-3xl font-bold ${ACCENT_CLASSES[accent]}`}>{value}</span>
    {sub && <span className="cont-kpi-sub">{sub}</span>}
  </div>
)

interface QuickLinkProps {
  label: string
  description: string
  path: string
  accent?: AccentColor
  onClick: () => void
}

const QuickLink: React.FC<QuickLinkProps> = ({
  label,
  description,
  accent = 'purple',
  onClick,
}) => (
  <button
    onClick={onClick}
    className="cont-quick-link rounded-lg border p-4 text-left transition-all hover:scale-[1.01] hover:shadow-lg"
  >
    <div className="flex items-center gap-2 mb-1">
      <span className={`inline-block h-2 w-2 rounded-full ${DOT_CLASSES[accent]}`} />
      <span className="cont-quick-link-label">{label}</span>
    </div>
    <p className="cont-quick-link-desc">{description}</p>
  </button>
)

const ContabilidadDashboardPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const { data: dashData } = useDashboardContabilidad()

  const anio = vigenciaActual?.anio ?? new Date().getFullYear()

  // KPIs desde el backend (con fallback mientras carga)
  const totalComprobantes = dashData?.metricas?.find(m => m.etiqueta === 'Total Comprobantes')?.valor ?? '-'
  const pendientes        = dashData?.metricas?.find(m => m.etiqueta === 'Pendientes')?.valor ?? '-'
  const cuadre            = dashData?.resumen_periodo_actual
    ? Math.abs((dashData.resumen_periodo_actual.saldo)) < 0.01 ? 'OK' : 'REVISAR'
    : 'OK'

  return (
    <div className="cont-dashboard-wrapper p-6 lg:p-10 space-y-8">
        {/* Header */}
        <div className="flex items-start justify-between">
          <div>
            <div className="flex items-center gap-3 mb-1">
              <span className="cont-module-dot inline-block h-3 w-3 rounded-full" />
              <span className="cont-module-badge">MODULO CONTABLE / RCP-CGN</span>
            </div>
            <h1 className="cont-dashboard-title text-3xl font-black tracking-tight">
              Contabilidad Publica
            </h1>
            <p className="cont-dashboard-subtitle text-sm mt-1">
              Regimen de Contabilidad Publica - Vigencia {anio}
            </p>
          </div>

          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate('/module-selector')}
            className="gap-2 mt-1"
          >
            <Home className="h-4 w-4" />
            <span>Módulos</span>
          </Button>
        </div>

        {/* KPIs — datos reales desde el backend */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <KPICard label="VIGENCIA ACTIVA"  value={anio}                sub="Año fiscal en curso"           accent="purple" />
          <KPICard
            label="PERIODO ACTUAL"
            value={new Date().toLocaleString('es', { month: 'short' }).toUpperCase()}
            sub={`Mes ${new Date().getMonth() + 1} de 12`}
            accent="blue"
          />
          <KPICard label="COMPROBANTES"  value={totalComprobantes}  sub="Registrados en la vigencia" accent="green" />
          <KPICard
            label="PARTIDA DOBLE"
            value={cuadre}
            sub={cuadre === 'OK' ? 'Débitos = Créditos' : `${pendientes} comprobantes pendientes`}
            accent={cuadre === 'OK' ? 'orange' : 'orange'}
          />
        </div>

        {/* Slider de módulos — corazón del Sprint 1 */}
        <div>
          <h2 className="cont-section-label mb-4">COMPROBANTES POR MÓDULO</h2>
          <ModuleSlider />
        </div>

        {/* Quick Access — accesos directos a páginas */}
        <div>
          <h2 className="cont-section-label mb-4">ACCESO RAPIDO</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            <QuickLink label="Contabilidad Inicial"    description="Apertura de la vigencia fiscal y saldos iniciales" accent="purple" path={`${BASE}/contabilidad-inicial`}   onClick={() => navigate(`${BASE}/contabilidad-inicial`)} />
            <QuickLink label="Asientos Contables"      description="Registro de comprobantes con partida doble"        accent="blue"   path={`${BASE}/asientos`}               onClick={() => navigate(`${BASE}/asientos`)} />
            <QuickLink label="Libro Diario"            description="Detalle cronologico de todos los movimientos"      accent="blue"   path={`${BASE}/libro-diario`}           onClick={() => navigate(`${BASE}/libro-diario`)} />
            <QuickLink label="Balance de Comprobacion" description="Sumas, saldos y verificacion de cuadre"            accent="green"  path={`${BASE}/balance-comprobacion`}   onClick={() => navigate(`${BASE}/balance-comprobacion`)} />
            <QuickLink label="Estados Financieros"     description="ESF, ERI, EFE y ECPN segun RCP"                    accent="green"  path={`${BASE}/estados-financieros`}    onClick={() => navigate(`${BASE}/estados-financieros`)} />
            <QuickLink label="Periodos Contables"      description="Apertura y cierre de periodos mensuales"           accent="purple" path={`${BASE}/periodos`}               onClick={() => navigate(`${BASE}/periodos`)} />
            <QuickLink label="Plan de Cuentas"         description="Catalogo contable PGC entidades publicas / EICE"   accent="orange" path={`${BASE}/plan-cuentas`}           onClick={() => navigate(`${BASE}/plan-cuentas`)} />
            <QuickLink label="Politicas Contables"     description="Bases contables y criterios de reconocimiento"     accent="slate"  path={`${BASE}/politicas`}              onClick={() => navigate(`${BASE}/politicas`)} />
            <QuickLink label="Informacion RCP"         description="Parametrizacion de la entidad y marco normativo"   accent="slate"  path={`${BASE}/informacion-rcp`}        onClick={() => navigate(`${BASE}/informacion-rcp`)} />
          </div>
        </div>

        {/* Marco normativo */}
        <div className="cont-normativo-section rounded-lg border p-5">
          <h3 className="cont-normativo-title mb-2">Marco Normativo - CGN Colombia</h3>
          <div className="cont-normativo-text grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div><div className="cont-normativo-item-title">Resolucion 533/2015</div>Marco Conceptual RCP Entidades de Gobierno</div>
            <div><div className="cont-normativo-item-title">Resolucion 414/2014</div>Marco Normativo EICE</div>
            <div><div className="cont-normativo-item-title">CHIP CGN</div>Reporte Catalogo de Informacion Publica</div>
            <div><div className="cont-normativo-item-title">XBRL / SUI</div>Estandares de reporteria financiera</div>
          </div>
        </div>
    </div>
  )
}

export default ContabilidadDashboardPage
