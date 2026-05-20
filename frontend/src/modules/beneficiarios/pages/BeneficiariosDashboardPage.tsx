/**
 * BeneficiariosDashboardPage
 * Dashboard principal del módulo de Beneficiarios
 *
 * Características:
 *  - Métricas KPI con tendencias
 *  - Estadísticas por tipo con colores distintivos
 *  - Pipeline de flujo por tipo
 *  - Gráficos de tendencia y distribución
 *  - Timeline de actividad reciente
 *  - Panel de alertas
 *  - Tabs por tipo con lista filtrada
 */
import React, { useState, useMemo } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import {
  Users,
  UserCheck,
  Briefcase,
  ShoppingBag,
  Building,
  Heart,
  Plus,
  ChevronRight,
  TrendingUp,
  Download,
  Upload,
  RefreshCw,
  Settings,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useListarBeneficiarios } from '../hooks/useBeneficiarios'
import { useBeneficiariosDashboard } from '../hooks/useBeneficiariosDashboard'
import { useBeneficiariosKPIs } from '../hooks/useBeneficiariosKPIs'
import { useBeneficiariosCharts } from '../hooks/useBeneficiariosCharts'
import {
  BeneficiariosMetricCard,
  BeneficiariosStatsCard,
  BeneficiariosPipeline,
  BeneficiariosAlertsPanel,
  BeneficiariosTrendChart,
  BeneficiariosTypeDistribution,
  BeneficiariosActivityTimeline,
  SkeletonMetricCard,
  SkeletonStatsCard,
  SkeletonPipeline,
  SkeletonAlertsPanel,
  SkeletonTrendChart,
  SkeletonTypeDistribution,
  SkeletonBeneficiariosList,
} from '../components/dashboard'
import { ListaBeneficiarios } from '../components/ListaBeneficiarios'
import { FormularioBeneficiario } from '../components/FormularioBeneficiario'
import type { Beneficiario } from '../types/beneficiarios.types'
import { TipoBeneficiario, EstadoBeneficiario } from '../types/beneficiarios.types'
import { ModalImportarExcel } from '../components/ModalImportarExcel'
import './BeneficiariosDashboardPage.css'

// Mapeo de colores para el pipeline
const COLORES_PIPELINE: Record<TipoBeneficiario, string> = {
  // Vinculados laboralmente
  [TipoBeneficiario.EMPLEADO]: 'text-blue-600 dark:text-blue-400',
  [TipoBeneficiario.PENSIONADO]: 'text-rose-600 dark:text-rose-400',
  [TipoBeneficiario.APRENDIZ]: 'text-sky-600 dark:text-sky-400',

  // Contratación externa
  [TipoBeneficiario.CONTRATISTA]: 'text-amber-600 dark:text-amber-400',
  [TipoBeneficiario.CONSORCIO_UNION_TEMPORAL]: 'text-orange-600 dark:text-orange-400',
  [TipoBeneficiario.ESAL]: 'text-yellow-600 dark:text-yellow-400',
  [TipoBeneficiario.INTERVENTOR]: 'text-lime-600 dark:text-lime-400',

  // Bienes y servicios
  [TipoBeneficiario.PROVEEDOR]: 'text-emerald-600 dark:text-emerald-400',
  [TipoBeneficiario.PERSONA_NATURAL_INDEPENDIENTE]: 'text-teal-600 dark:text-teal-400',

  // Entidades
  [TipoBeneficiario.ENTIDAD_PUBLICA]: 'text-violet-600 dark:text-violet-400',
  [TipoBeneficiario.ENTIDAD_SEGURIDAD_SOCIAL]: 'text-purple-600 dark:text-purple-400',
  [TipoBeneficiario.ENTIDAD_FINANCIERA]: 'text-indigo-600 dark:text-indigo-400',

  // Transferencias / Genéricos
  [TipoBeneficiario.BENEFICIARIO_TRANSFERENCIA]: 'text-cyan-600 dark:text-cyan-400',
  [TipoBeneficiario.TERCERO]: 'text-slate-500 dark:text-slate-400',
  [TipoBeneficiario.OTRO]: 'text-slate-600 dark:text-slate-400',
}

// ============================================================================
// CONFIGURACIÓN DE TABS
// ============================================================================

interface TabConfig {
  key: TipoBeneficiario | 'TODOS'
  label: string
  icon: React.ElementType
  description: string
}

const TAB_CONFIG: TabConfig[] = [
  {
    key: 'TODOS',
    label: 'Todos',
    icon: Users,
    description: 'Todos los beneficiarios registrados',
  },
  {
    key: TipoBeneficiario.EMPLEADO,
    label: 'Empleados',
    icon: UserCheck,
    description: 'Empleados y funcionarios de planta',
  },
  {
    key: TipoBeneficiario.PENSIONADO,
    label: 'Pensionados',
    icon: Heart,
    description: 'Pensionados que reciben pagos periódicos',
  },
  {
    key: TipoBeneficiario.APRENDIZ,
    label: 'Aprendices',
    icon: UserCheck,
    description: 'Aprendices SENA / estudiantes en práctica',
  },
  {
    key: TipoBeneficiario.CONTRATISTA,
    label: 'Contratistas',
    icon: Briefcase,
    description: 'Personas naturales y jurídicas contratadas',
  },
  {
    key: TipoBeneficiario.CONSORCIO_UNION_TEMPORAL,
    label: 'Consorcios',
    icon: Building,
    description: 'Consorcios y Uniones Temporales (Ley 80)',
  },
  {
    key: TipoBeneficiario.ESAL,
    label: 'ESAL',
    icon: Heart,
    description: 'Entidades Sin Ánimo de Lucro — convenios Art. 355',
  },
  {
    key: TipoBeneficiario.INTERVENTOR,
    label: 'Interventores',
    icon: UserCheck,
    description: 'Interventores de contratos',
  },
  {
    key: TipoBeneficiario.PROVEEDOR,
    label: 'Proveedores',
    icon: ShoppingBag,
    description: 'Proveedores de bienes y servicios',
  },
  {
    key: TipoBeneficiario.ENTIDAD_PUBLICA,
    label: 'Entidades',
    icon: Building,
    description: 'Entidades públicas y organismos de control',
  },
  {
    key: TipoBeneficiario.ENTIDAD_SEGURIDAD_SOCIAL,
    label: 'Seg. Social',
    icon: Heart,
    description: 'EPS, AFP, ARL, Cajas de Compensación, Cesantías',
  },
  {
    key: TipoBeneficiario.ENTIDAD_FINANCIERA,
    label: 'Financieras',
    icon: Building,
    description: 'Bancos, cooperativas, operadores de libranza',
  },
  {
    key: TipoBeneficiario.TERCERO,
    label: 'Terceros',
    icon: Users,
    description: 'Terceros generales — pagos misceláneos',
  },
]

// ============================================================================
// COMPONENTE PRINCIPAL
// ============================================================================

type Vista = 'dashboard' | 'crear' | 'editar'

export const BeneficiariosDashboardPage: React.FC = () => {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  // Permitir que módulos externos preseleccionen el tab via ?tipo=EMPLEADO
  const tipoQuery = searchParams.get('tipo')?.toUpperCase() || 'TODOS'
  const tabInicial = TAB_CONFIG.some((t) => t.key === tipoQuery) ? tipoQuery : 'TODOS'

  const [vista, setVista] = useState<Vista>('dashboard')
  const [beneficiarioSeleccionado, setBeneficiarioSeleccionado] = useState<Beneficiario | undefined>()
  const [tabActivo, setTabActivo] = useState<string>(tabInicial)
  const [tipoPreseleccionado, setTipoPreseleccionado] = useState<TipoBeneficiario | undefined>()
  const [mostrarImportacion, setMostrarImportacion] = useState(false)
  const [vistaSlider, setVistaSlider] = useState<'resumen' | 'directorio'>('resumen')

  // Queries de datos
  const { data: todosBeneficiarios = [], isLoading: isLoadingBeneficiarios } = useListarBeneficiarios({})

  // Hooks de dashboard
  const dashboardData = useBeneficiariosDashboard({})
  const kpis = useBeneficiariosKPIs()
  const chartData = useBeneficiariosCharts(12) // Últimos 12 meses

  const isLoading = isLoadingBeneficiarios || dashboardData.isLoading || kpis.isLoading || chartData.isLoading

  // Conteo por tipo
  const conteos = useMemo(() => {
    const counts: Record<string, number> = { TODOS: todosBeneficiarios.length }
    for (const b of todosBeneficiarios) {
      counts[b.tipo_beneficiario] = (counts[b.tipo_beneficiario] || 0) + 1
    }
    return counts
  }, [todosBeneficiarios])

  // Activos vs inactivos
  const stats = useMemo(() => {
    const activos = todosBeneficiarios.filter((b) => b.estado === EstadoBeneficiario.ACTIVO).length
    const inactivos = todosBeneficiarios.length - activos
    const porcentajeActivos = todosBeneficiarios.length > 0 ? (activos / todosBeneficiarios.length) * 100 : 0
    return { activos, inactivos, porcentajeActivos }
  }, [todosBeneficiarios])

  // Alertas basadas en los datos reales
  const alertas = useMemo(() => {
    const alerts = []
    const sinIdentificacion = todosBeneficiarios.filter(
      (b) => !b.numero_identificacion || b.numero_identificacion.trim() === ''
    ).length

    if (sinIdentificacion > 0) {
      alerts.push({
        id: '1',
        tipo: 'sin-documentos' as const,
        titulo: 'Documentos Pendientes',
        descripcion: `${sinIdentificacion} beneficiarios con identificación incompleta`,
        accion: {
          label: 'Revisar',
          onClick: () => setTabActivo('TODOS'),
        },
      })
    }

    const inactivosRecientes = todosBeneficiarios.filter(
      (b) => b.estado === EstadoBeneficiario.INACTIVO
    ).length

    if (inactivosRecientes > 0) {
      alerts.push({
        id: '2',
        tipo: 'bloqueados' as const,
        titulo: 'Beneficiarios Inactivos',
        descripcion: `${inactivosRecientes} beneficiarios inactivos en el sistema`,
        accion: {
          label: 'Ver Lista',
          onClick: () => setTabActivo('TODOS'),
        },
      })
    }

    return alerts
  }, [todosBeneficiarios])

  // Handlers
  const handleCrear = (tipo?: TipoBeneficiario) => {
    setTipoPreseleccionado(tipo)
    setBeneficiarioSeleccionado(undefined)
    setVista('crear')
  }

  const handleEditar = (beneficiario: Beneficiario) => {
    setBeneficiarioSeleccionado(beneficiario)
    setVista('editar')
  }

  const handleVolver = () => {
    setBeneficiarioSeleccionado(undefined)
    setTipoPreseleccionado(undefined)
    setVista('dashboard')
  }

  const handlePipelineClick = (tipo: string) => {
    setTabActivo(tipo)
  }

  const handleVerTodasAlertas = () => {
    setTabActivo('TODOS')
  }

  // ── Vista Formulario ──────────────────────────────────────────────────────

  if (vista === 'crear' || vista === 'editar') {
    return (
      <FormularioBeneficiario
        onBack={handleVolver}
        beneficiario={beneficiarioSeleccionado}
        mode={vista === 'editar' ? 'edit' : 'create'}
        tipoInicial={tipoPreseleccionado}
        onSuccess={handleVolver}
      />
    )
  }

  // ── Vista Dashboard ──────────────────────────────────────────────────────

  return (
    <div className="space-y-6">
      {/* Premium Header */}
      <header className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-white to-slate-50/50 dark:from-slate-900 dark:to-slate-800/80 p-6 md:p-8 border border-benef-border shadow-sm mb-8">
        {/* Glow effect */}
        <div className="absolute top-0 right-0 w-[500px] h-[500px] bg-benef-accent-orange/5 dark:bg-benef-accent-orange/10 rounded-full blur-3xl -mr-64 -mt-64 pointer-events-none transition-all" />

        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-3">
            <div className="flex items-center gap-4">
              <div className="p-3.5 rounded-2xl bg-gradient-to-br from-orange-100 to-orange-50 dark:from-orange-950/80 dark:to-orange-900/40 border border-orange-200/50 dark:border-orange-800/50 shadow-sm">
                <Users className="h-7 w-7 text-benef-accent-orange" />
              </div>
              <h1 className="text-3xl lg:text-4xl font-extrabold tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-slate-900 to-slate-600 dark:from-white dark:to-slate-300">
                Beneficiarios
              </h1>
            </div>
            <p className="text-base text-slate-500 dark:text-slate-400 font-medium max-w-2xl pl-[60px] lg:pl-0">
              Administración unificada de terceros, empleados, contratistas, proveedores y entidades vinculadas al sistema.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 pl-[60px] lg:pl-0">
            <Button variant="outline" size="sm" className="gap-2 bg-white/50 dark:bg-slate-800/50 backdrop-blur-sm border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 transition-all font-medium" onClick={() => dashboardData.refetch()}>
              <RefreshCw className="h-4 w-4" />
              <span className="hidden sm:inline">Actualizar</span>
            </Button>
            <Button variant="outline" size="sm" className="gap-2 bg-white/50 dark:bg-slate-800/50 backdrop-blur-sm border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 transition-all font-medium" onClick={() => setMostrarImportacion(true)}>
              <Upload className="h-4 w-4" />
              <span className="hidden sm:inline">Importar Excel</span>
            </Button>
            <Button variant="outline" size="sm" className="gap-2 bg-white/50 dark:bg-slate-800/50 backdrop-blur-sm border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 transition-all font-medium">
              <Download className="h-4 w-4" />
              <span className="hidden sm:inline">Exportar</span>
            </Button>
            <Button
              onClick={() => handleCrear(tabActivo !== 'TODOS' ? (tabActivo as TipoBeneficiario) : undefined)}
              className="shrink-0 gap-2 bg-benef-accent-orange hover:bg-orange-600 text-white shadow-md hover:shadow-xl hover:-translate-y-0.5 transition-all font-bold w-full sm:w-auto mt-2 sm:mt-0"
            >
              <Plus className="h-4 w-4" />
              Nuevo Beneficiario
            </Button>
          </div>
        </div>

        {/* Nav: Resumen / Directorio */}
        <nav className="relative z-10 mt-5 pt-4 border-t border-slate-200/50 dark:border-slate-700/50 flex items-center gap-1">
          <button
            onClick={() => setVistaSlider('resumen')}
            className={`px-4 py-1.5 rounded-full text-sm font-semibold transition-all ${
              vistaSlider === 'resumen'
                ? 'bg-benef-accent-orange text-white shadow-sm'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100/80 dark:hover:bg-slate-800/80'
            }`}
          >
            Resumen
          </button>
          <button
            onClick={() => setVistaSlider('directorio')}
            className={`px-4 py-1.5 rounded-full text-sm font-semibold transition-all flex items-center gap-1.5 ${
              vistaSlider === 'directorio'
                ? 'bg-benef-accent-orange text-white shadow-sm'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100/80 dark:hover:bg-slate-800/80'
            }`}
          >
            Directorio
            {conteos['TODOS'] > 0 && (
              <span className={`text-xs ${vistaSlider === 'directorio' ? 'opacity-80' : 'opacity-60'}`}>
                {conteos['TODOS']}
              </span>
            )}
          </button>
        </nav>
      </header>

      {vistaSlider === 'resumen' && <>
      {/* KPIs y Métricas Principales */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {isLoading ? (
          <>
            <SkeletonMetricCard />
            <SkeletonMetricCard />
            <SkeletonMetricCard />
            <SkeletonMetricCard />
          </>
        ) : (
          <>
            {/* Total de beneficiarios */}
            <BeneficiariosMetricCard
              title="Total Beneficiarios"
              value={dashboardData.kpis.total}
              indicator={{
                label: 'Registrados en el sistema',
                color: 'var(--benef-accent-orange, #f97316)',
              }}
              trend={kpis.crecimientoMes >= 0 ? 'up' : 'down'}
              borderColor="var(--color-orange-500, #f97316)"
              icon={Users}
            />

            {/* Activos */}
            <BeneficiariosMetricCard
              title="Beneficiarios Activos"
              value={stats.activos}
              progress={{
                percent: stats.porcentajeActivos,
                color: 'var(--color-green-500, #22c55e)',
                label: `${stats.porcentajeActivos.toFixed(1)}% del total`,
              }}
              trend={kpis.tendenciaCrecimiento === 'ascendente' ? 'up' : kpis.tendenciaCrecimiento === 'descendente' ? 'down' : 'neutral'}
              borderColor="var(--color-green-500, #22c55e)"
              icon={UserCheck}
            />

            {/* Nuevos este mes */}
            <BeneficiariosMetricCard
              title="Nuevos este Mes"
              value={kpis.nuevosEsteMes}
              indicator={{
                label: `vs ${kpis.crecimientoMesAnterior} del mes anterior`,
                color: 'var(--color-blue-500, #3b82f6)',
              }}
              trend={kpis.crecimientoMes >= 0 ? 'up' : 'down'}
              borderColor="var(--color-blue-500, #3b82f6)"
              icon={TrendingUp}
            />

            {/* Actividad reciente */}
            <BeneficiariosMetricCard
              title="Actividad Reciente"
              value={dashboardData.actividades.length}
              badge={{
                label: 'Últimos 30 días',
                variant: 'secondary',
              }}
              indicator={{
                label: 'Eventos registrados',
                color: 'var(--color-purple-500, #a855f7)',
              }}
              borderColor="var(--color-purple-500, #a855f7)"
              icon={Settings}
            />
          </>
        )}
      </div>

      {/* Pipeline de Flujo y Stats por Tipo */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Pipeline - ocupa 2 columnas */}
        <div className="lg:col-span-2">
          {isLoading ? (
            <SkeletonPipeline />
          ) : (
            <BeneficiariosPipeline
              pasos={[
                {
                  tipo: TipoBeneficiario.EMPLEADO,
                  icon: UserCheck,
                  label: 'Empleados',
                  value: conteos[TipoBeneficiario.EMPLEADO] || 0,
                  colorClass: COLORES_PIPELINE[TipoBeneficiario.EMPLEADO],
                },
                {
                  tipo: TipoBeneficiario.CONTRATISTA,
                  icon: Briefcase,
                  label: 'Contratistas',
                  value: conteos[TipoBeneficiario.CONTRATISTA] || 0,
                  colorClass: COLORES_PIPELINE[TipoBeneficiario.CONTRATISTA],
                },
                {
                  tipo: TipoBeneficiario.PROVEEDOR,
                  icon: ShoppingBag,
                  label: 'Proveedores',
                  value: conteos[TipoBeneficiario.PROVEEDOR] || 0,
                  colorClass: COLORES_PIPELINE[TipoBeneficiario.PROVEEDOR],
                },
                {
                  tipo: TipoBeneficiario.ENTIDAD_PUBLICA,
                  icon: Building,
                  label: 'Entidades',
                  value: conteos[TipoBeneficiario.ENTIDAD_PUBLICA] || 0,
                  colorClass: COLORES_PIPELINE[TipoBeneficiario.ENTIDAD_PUBLICA],
                },
                {
                  tipo: TipoBeneficiario.PENSIONADO,
                  icon: Heart,
                  label: 'Pensionados',
                  value: conteos[TipoBeneficiario.PENSIONADO] || 0,
                  colorClass: COLORES_PIPELINE[TipoBeneficiario.PENSIONADO],
                },
              ]}
              onClickTipo={handlePipelineClick}
            />
          )}
        </div>

        {/* Stats Cards */}
        <div className="space-y-3">
          <h3 className="pres-subtitle text-benef-text">Distribución por Tipo</h3>
          {isLoading ? (
            <>
              <SkeletonStatsCard />
              <SkeletonStatsCard />
              <SkeletonStatsCard />
            </>
          ) : (
            <>
              <BeneficiariosStatsCard
                tipo="empleados"
                conteo={conteos[TipoBeneficiario.EMPLEADO] || 0}
                total={conteos['TODOS'] || 0}
                onClick={() => setTabActivo(TipoBeneficiario.EMPLEADO)}
              />
              <BeneficiariosStatsCard
                tipo="contratistas"
                conteo={conteos[TipoBeneficiario.CONTRATISTA] || 0}
                total={conteos['TODOS'] || 0}
                onClick={() => setTabActivo(TipoBeneficiario.CONTRATISTA)}
              />
              <BeneficiariosStatsCard
                tipo="proveedores"
                conteo={conteos[TipoBeneficiario.PROVEEDOR] || 0}
                total={conteos['TODOS'] || 0}
                onClick={() => setTabActivo(TipoBeneficiario.PROVEEDOR)}
              />
            </>
          )}
        </div>
      </div>

      {/* Gráficos */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Tendencia */}
        <div>
          {isLoading ? (
            <SkeletonTrendChart />
          ) : (
            <BeneficiariosTrendChart
              datos={chartData.tendencia}
              title="Tendencia de Registros"
              showTotal={true}
              height={300}
            />
          )}
        </div>

        {/* Distribución */}
        <div>
          {isLoading ? (
            <SkeletonTypeDistribution />
          ) : (
            <BeneficiariosTypeDistribution
              datos={chartData.distribucion}
              title="Distribución por Tipo"
              height={300}
              showLegend={true}
              showPercentage={true}
            />
          )}
        </div>
      </div>

      {/* Alertas y Actividad */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Alertas */}
        <div>
          {isLoading ? (
            <SkeletonAlertsPanel />
          ) : (
            <BeneficiariosAlertsPanel
              alertas={alertas}
              title="Atención Requerida"
              onVerTodas={handleVerTodasAlertas}
            />
          )}
        </div>

        {/* Timeline de Actividad */}
        <div>
          {isLoading ? (
            <SkeletonBeneficiariosList />
          ) : (
            <BeneficiariosActivityTimeline
              actividades={dashboardData.actividades}
              title="Actividad Reciente"
              maxItems={8}
            />
          )}
        </div>
      </div>

      </>}

      {vistaSlider === 'directorio' && <>
      {/* Tabs por tipo con lista filtrada */}
      <Tabs value={tabActivo} onValueChange={setTabActivo}>
        <TabsList className="flex flex-wrap h-auto gap-1 bg-benef-bg-inset p-2 border border-benef-border">
          {TAB_CONFIG.map((tab) => (
            <TabsTrigger
              key={tab.key}
              value={tab.key}
              className="flex items-center gap-1.5 data-[state=active]:bg-benef-bg-card data-[state=active]:shadow-sm text-sm px-3 py-1.5"
            >
              <tab.icon className="h-3.5 w-3.5" />
              <span>{tab.label}</span>
              {conteos[tab.key] !== undefined && conteos[tab.key] > 0 && (
                <span className="ml-1 text-xs font-medium text-benef-text-muted">
                  ({conteos[tab.key]})
                </span>
              )}
            </TabsTrigger>
          ))}
        </TabsList>

        {TAB_CONFIG.map((tab) => (
          <TabsContent key={tab.key} value={tab.key} className="mt-4 space-y-4">
            {/* Tarjeta de contexto del tipo */}
            <div className="benef-card border border-benef-border bg-benef-bg-card">
              <div className="p-4 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-benef-bg-inset border border-benef-border">
                    <tab.icon className="h-4 w-4 text-benef-accent-orange" />
                  </div>
                  <div>
                    <p className="pres-subtitle font-semibold text-benef-text">{tab.label}</p>
                    <p className="text-xs text-benef-text-muted">{tab.description}</p>
                  </div>
                </div>
                <div className="flex gap-2">
                  {/* Acceso rápido a nómina para empleados */}
                  {tab.key === TipoBeneficiario.EMPLEADO && (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => navigate('/dashboard/nomina/empleados')}
                      className="border-benef-border text-benef-text hover:bg-benef-bg-inset text-xs"
                    >
                      Ver en Nómina
                      <ChevronRight className="h-3 w-3 ml-1" />
                    </Button>
                  )}
                  <Button
                    size="sm"
                    onClick={() =>
                      handleCrear(tab.key !== 'TODOS' ? (tab.key as TipoBeneficiario) : undefined)
                    }
                    className="text-xs bg-benef-accent-orange hover:bg-benef-accent-orange/90"
                  >
                    <Plus className="h-3 w-3 mr-1" />
                    {tab.key === 'TODOS' ? 'Nuevo' : `Nuevo ${tab.label.slice(0, -1)}`}
                  </Button>
                </div>
              </div>
            </div>

            {/* Lista filtrada */}
            <ListaBeneficiarios
              key={tab.key}
              filtroTipo={tab.key !== 'TODOS' ? (tab.key as TipoBeneficiario) : undefined}
              ocultarFiltroTipo={tab.key !== 'TODOS'}
              onEditar={handleEditar}
              onCrear={() => handleCrear(tab.key !== 'TODOS' ? (tab.key as TipoBeneficiario) : undefined)}
            />
          </TabsContent>
        ))}
      </Tabs>
      </>}

      {/* Modal de Importación Base de Excel */}
      <ModalImportarExcel
        open={mostrarImportacion}
        onClose={() => setMostrarImportacion(false)}
        onSuccess={() => {
          setMostrarImportacion(false)
          dashboardData.refetch()
        }}
      />
    </div>
  )
}

export default BeneficiariosDashboardPage
