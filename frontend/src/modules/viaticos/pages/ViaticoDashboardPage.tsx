/**
 * Dashboard del módulo de Viáticos
 *
 * Panel principal con KPIs, acciones rápidas y actividad reciente.
 * Temática: Emerald / Teal — paleta de variables --viat-*
 */

import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Plane,
  Clock,
  CheckCircle2,
  DollarSign,
  AlertTriangle,
  FileText,
  MapPin,
  ClipboardList,
  BarChart3,
  ArrowRight,
  Plus,
  Settings,
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { v, viaticosColors } from '../styles/viaticos-classes'
import { useAuth } from '@/modules/autenticacion'
import type { EstadoComision } from '../types/viaticos.types'

// ─────────────────────────────────────────────────────────────────────────────
// Tipos locales
// ─────────────────────────────────────────────────────────────────────────────

type MetricColorClasses = {
  bg: string
  border: string
  icon: string
  bgIcon: string
}

type ComisionReciente = {
  id: number
  numero: string
  funcionario: string
  destino: string
  estado: EstadoComision
  fechaSalida: string
  valor: number
}

// ─────────────────────────────────────────────────────────────────────────────
// Sub-componentes
// ─────────────────────────────────────────────────────────────────────────────

function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  colorClasses,
  onClick,
}: {
  title: string
  value: string | number
  subtitle?: string
  icon: React.ElementType
  colorClasses: MetricColorClasses
  onClick?: () => void
}) {
  return (
    <Card
      onClick={onClick}
      className={`${colorClasses.bg} ${colorClasses.border} border transition-all duration-200 hover:shadow-md ${onClick ? 'cursor-pointer' : ''}`}
    >
      <CardContent className="p-4">
        <div className="flex items-center gap-3">
          <div className={`p-2.5 rounded-lg ${colorClasses.bgIcon}`}>
            <Icon className={`h-5 w-5 ${colorClasses.icon}`} />
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm text-muted-foreground">{title}</p>
            <p className="text-2xl font-bold text-viat-text">
              {typeof value === 'number' ? value.toLocaleString('es-CO') : value}
            </p>
            {subtitle && <p className="text-xs text-muted-foreground truncate">{subtitle}</p>}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function ActionCard({
  title,
  description,
  icon: Icon,
  borderColor,
  primaryLabel,
  secondaryLabel,
  onPrimary,
  onSecondary,
}: {
  title: string
  description: string
  icon: React.ElementType
  borderColor: string
  primaryLabel: string
  secondaryLabel: string
  onPrimary?: () => void
  onSecondary?: () => void
}) {
  return (
    <Card className={`transition-all duration-200 hover:shadow-lg border-l-4 ${borderColor}`}>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base text-viat-text">
          <Icon className="h-5 w-5" />
          {title}
        </CardTitle>
        <CardDescription className="text-xs">{description}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        <Button className={v.btnPrimary + ' w-full'} onClick={onPrimary}>{primaryLabel}</Button>
        <Button variant="outline" className="w-full" onClick={onSecondary}>{secondaryLabel}</Button>
      </CardContent>
    </Card>
  )
}

const ESTADO_BADGE: Record<EstadoComision, string> = {
  BORRADOR:                v.badgeBorrador,
  SOLICITADO:              v.badgeSolicitado,
  APROBADO:                v.badgeAprobado,
  EN_COMISION:             v.badgeEnComision,
  PENDIENTE_LEGALIZACION:  v.badgePendiente,
  LEGALIZADO:              v.badgeLegalizado,
  ANULADO:                 v.badgeAnulado,
}

const ESTADO_LABEL: Record<EstadoComision, string> = {
  BORRADOR: 'Borrador',
  SOLICITADO: 'Solicitado',
  APROBADO: 'Aprobado',
  EN_COMISION: 'En comisión',
  PENDIENTE_LEGALIZACION: 'Pend. legalización',
  LEGALIZADO: 'Legalizado',
  ANULADO: 'Anulado',
}

function formatCurrency(value: number) {
  return new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 2 }).format(value)
}

// ─────────────────────────────────────────────────────────────────────────────
// Componente Principal
// ─────────────────────────────────────────────────────────────────────────────

export function ViaticoDashboardPage() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [currentDate, setCurrentDate] = useState(new Date())

  useEffect(() => {
    const interval = setInterval(() => setCurrentDate(new Date()), 60000)
    return () => clearInterval(interval)
  }, [])

  // ── Datos estáticos de prueba (se reemplazarán con React Query) ──

  const isLoading = false

  const stats = {
    comisionesActivas: 0,
    pendientesLegalizacion: 0,
    comisionesVencidas: 0,
    valorTotal: 0,
  }

  const comisionesRecientes: ComisionReciente[] = []

  // ── Saludo ──
  const getGreeting = () => {
    const hour = currentDate.getHours()
    if (hour < 12) return 'Buenos días'
    if (hour < 18) return 'Buenas tardes'
    return 'Buenas noches'
  }

  const formatDate = (date: Date) =>
    new Intl.DateTimeFormat('es-CO', { day: '2-digit', month: 'long', year: 'numeric' }).format(date)

  const userName = user
    ? `${user.first_name} ${user.last_name}`.trim() || user.email
    : 'Usuario'

  // ── Render ──
  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      {/* ── Header ──────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-viat-text">
            {getGreeting()}, {userName.split(' ')[0]}
          </h1>
          <p className="text-viat-text-secondary text-sm mt-1">
            Gestión de comisiones de servicio y viáticos
          </p>
        </div>
        <div className="flex items-center gap-2 text-sm text-viat-text-muted">
          <Clock className="h-4 w-4" />
          <span>{formatDate(currentDate)}</span>
        </div>
      </div>

      {/* ── Metric Cards ────────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {isLoading ? (
          Array.from({ length: 4 }).map((_, i) => (
            <Card key={i} className="p-4">
              <div className="flex items-center gap-3">
                <Skeleton className="h-10 w-10 rounded-lg" />
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-4 w-24" />
                  <Skeleton className="h-7 w-16" />
                </div>
              </div>
            </Card>
          ))
        ) : (
          <>
            <MetricCard
              title="Comisiones Activas"
              value={stats.comisionesActivas}
              subtitle="En curso actualmente"
              icon={Plane}
              colorClasses={viaticosColors.comisiones}
              onClick={() => navigate('/dashboard/viaticos/comisiones')}
            />
            <MetricCard
              title="Pend. Legalización"
              value={stats.pendientesLegalizacion}
              subtitle="Requieren documentos"
              icon={ClipboardList}
              colorClasses={viaticosColors.pendientes}
            />
            <MetricCard
              title="Vencidas"
              value={stats.comisionesVencidas}
              subtitle="Legalización vencida"
              icon={AlertTriangle}
              colorClasses={viaticosColors.vencidas}
            />
            <MetricCard
              title="Presupuesto Asignado"
              value={formatCurrency(stats.valorTotal)}
              subtitle="Vigencia actual"
              icon={DollarSign}
              colorClasses={viaticosColors.presupuesto}
            />
          </>
        )}
      </div>

      {/* ── Acciones Rápidas ────────────────────────────── */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <ActionCard
          title="Nueva Comisión"
          description="Crear una solicitud de comisión de servicio con viáticos"
          icon={Plane}
          borderColor="border-l-emerald-500 hover:border-l-emerald-600"
          primaryLabel="Crear Comisión"
          secondaryLabel="Ver Todas"
          onPrimary={() => navigate('/dashboard/viaticos/comisiones/nueva')}
          onSecondary={() => navigate('/dashboard/viaticos/comisiones')}
        />
        <ActionCard
          title="Escala de Viáticos"
          description="Configurar tarifas según escala salarial y tipo de destino"
          icon={BarChart3}
          borderColor="border-l-teal-500 hover:border-l-teal-600"
          primaryLabel="Gestionar Escala"
          secondaryLabel="Ver Rangos"
          onPrimary={() => navigate('/dashboard/viaticos/escala')}
          onSecondary={() => navigate('/dashboard/viaticos/escala')}
        />
        <ActionCard
          title="Configuración"
          description="Parámetros generales del módulo de viáticos"
          icon={Settings}
          borderColor="border-l-sky-500 hover:border-l-sky-600"
          primaryLabel="Configurar"
          secondaryLabel="Ver Parámetros"
          onPrimary={() => navigate('/dashboard/viaticos/configuracion')}
          onSecondary={() => navigate('/dashboard/viaticos/configuracion')}
        />
      </div>

      {/* ── Flujo de Estados ────────────────────────────── */}
      <Card className={v.card}>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-viat-text">
            <FileText className="h-5 w-5 text-viat-accent-emerald" />
            Flujo de Comisiones
          </CardTitle>
          <CardDescription>Proceso desde solicitud hasta legalización</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {(
              [
                { label: 'Borrador', cls: v.badgeBorrador },
                { label: 'Solicitado', cls: v.badgeSolicitado },
                { label: 'Aprobado', cls: v.badgeAprobado },
                { label: 'En Comisión', cls: v.badgeEnComision },
                { label: 'Pend. Legalización', cls: v.badgePendiente },
                { label: 'Legalizado', cls: v.badgeLegalizado },
              ] as const
            ).map((step, idx, arr) => (
              <div key={step.label} className="flex items-center gap-2">
                <span className={step.cls}>{step.label}</span>
                {idx < arr.length - 1 && <ArrowRight className="h-3 w-3 text-viat-text-muted" />}
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* ── Comisiones Recientes ────────────────────────── */}
      <Card className={v.card}>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2 text-viat-text">
              <MapPin className="h-5 w-5 text-viat-accent-teal" />
              Comisiones Recientes
            </CardTitle>
            <CardDescription>Últimas comisiones de servicio registradas</CardDescription>
          </div>
          <Button
            variant="outline"
            size="sm"
            className="hidden sm:flex"
            onClick={() => navigate('/dashboard/viaticos/comisiones')}
          >
            Ver Todas <ArrowRight className="ml-1 h-3.5 w-3.5" />
          </Button>
        </CardHeader>
        <CardContent>
          {comisionesRecientes.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-center">
              <div className="h-16 w-16 rounded-full bg-emerald-100 dark:bg-emerald-900/30 flex items-center justify-center mb-4">
                <Plane className="h-8 w-8 text-emerald-500 dark:text-emerald-400" />
              </div>
              <p className="text-viat-text font-medium">No hay comisiones registradas</p>
              <p className="text-viat-text-muted text-sm mt-1 max-w-xs">
                Crea tu primera comisión de servicio para comenzar a gestionar los viáticos de tu entidad.
              </p>
              <Button
                className={v.btnPrimary + ' mt-4'}
                onClick={() => navigate('/dashboard/viaticos/comisiones/nueva')}
              >
                <Plus className="h-4 w-4 mr-1.5" />
                Nueva Comisión
              </Button>
            </div>
          ) : (
            <div className="overflow-x-auto -mx-6 px-6">
              <table className="w-full text-sm">
                <thead className={v.tableHeader}>
                  <tr>
                    <th className={`${v.tableHead} text-left py-2.5 px-3`}>N°</th>
                    <th className={`${v.tableHead} text-left py-2.5 px-3`}>Funcionario</th>
                    <th className={`${v.tableHead} text-left py-2.5 px-3 hidden md:table-cell`}>Destino</th>
                    <th className={`${v.tableHead} text-left py-2.5 px-3 hidden lg:table-cell`}>F. Salida</th>
                    <th className={`${v.tableHead} text-right py-2.5 px-3`}>Valor</th>
                    <th className={`${v.tableHead} text-center py-2.5 px-3`}>Estado</th>
                  </tr>
                </thead>
                <tbody>
                  {comisionesRecientes.map((c) => (
                    <tr
                      key={c.id}
                      className={`${v.tableRow} cursor-pointer`}
                      onClick={() => navigate(`/dashboard/viaticos/comisiones/${c.id}`)}
                    >
                      <td className={`${v.tableCell} py-2.5 px-3 font-mono`}>{c.numero}</td>
                      <td className={`${v.tableCell} py-2.5 px-3`}>{c.funcionario}</td>
                      <td className={`${v.tableCell} py-2.5 px-3 hidden md:table-cell`}>{c.destino}</td>
                      <td className={`${v.tableCell} py-2.5 px-3 hidden lg:table-cell`}>{c.fechaSalida}</td>
                      <td className={`${v.tableCell} py-2.5 px-3 text-right font-medium`}>
                        {formatCurrency(c.valor)}
                      </td>
                      <td className="py-2.5 px-3 text-center">
                        <span className={ESTADO_BADGE[c.estado]}>{ESTADO_LABEL[c.estado]}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* ── Info Normativa ──────────────────────────────── */}
      <div className={`${v.alertInfo} p-4 flex items-start gap-3`}>
        <CheckCircle2 className={`h-5 w-5 ${v.alertInfoIcon} shrink-0 mt-0.5`} />
        <div>
          <p className="text-sm font-medium">Normativa aplicable</p>
          <p className="text-xs mt-1 opacity-80">
            Las comisiones de servicio y viáticos se rigen por el Decreto 1042 de 1978 y el Decreto 1950 de 1973.
            Los montos se determinan según la escala salarial del funcionario y el tipo de destino.
          </p>
        </div>
      </div>
    </div>
  )
}

export default ViaticoDashboardPage
