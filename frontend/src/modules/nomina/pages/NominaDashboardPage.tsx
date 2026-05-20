/**
 * Dashboard del módulo de Nómina
 *
 * Migrado desde temp_nomina_repo al stack de Gesprecon:
 * - React Query en lugar de tRPC
 * - React Router en lugar de wouter
 * - Axios en lugar de fetch directo
 * - Tema: Azul/Índigo (diferente al módulo presupuestal)
 *
 * @see temp_nomina_repo/client/src/pages/Dashboard.tsx
 */

import { useQuery } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import {
  Users,
  Calendar,
  CheckCircle2,
  DollarSign,
  UserPlus,
  FileText,
  AlertTriangle,
  RotateCcw,
  BarChart3,
  Building2,
  Clock,
  TrendingUp,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { nominaColors, PARAMETROS_LEGALES_2025, formatCurrency } from '../styles/nomina-classes';
import { nominaDashboardService } from '../services/nominaDashboardService';
import CostoNominaChart from '../components/charts/CostoNominaChart';
import ContratacionesChart from '../components/charts/ContratacionesChart';
import TablaPorcentajesAportes from '../components/TablaPorcentajesAportes';
import OnboardingAssistant from '../components/OnboardingAssistant';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import { Skeleton } from '@/components/ui/skeleton';

// ============================================================================
// Tipos para el Dashboard
// ============================================================================

interface DashboardStats {
  totalEmpleados: number;
  empleadosActivos: number;
  periodosActivos: number;
  periodosAprobados: number;
  nominaMesActual?: number;
  costoTotalMesActual?: number;
}

interface ParametrosCardProps {
  label: string;
  value: string;
  description: string;
  icon: React.ElementType;
  colorClass: string;
}

// ============================================================================
// Componentes Auxiliares
// ============================================================================

function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  colorClasses,
  onClick,
}: {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ElementType;
  colorClasses: typeof nominaColors.empleados;
  onClick?: () => void;
}) {
  return (
    <Card
      onClick={onClick}
      className={`${colorClasses.bg} ${colorClasses.border} border transition-all duration-200 hover:shadow-md ${
        onClick ? 'cursor-pointer' : ''
      }`}
    >
      <CardContent className="p-4">
        <div className="flex items-center gap-3">
          <div className={`p-2 rounded-lg ${colorClasses.bgIcon}`}>
            <Icon className={`h-5 w-5 ${colorClasses.icon}`} />
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm text-muted-foreground">{title}</p>
            <p className={`text-2xl font-bold ${colorClasses.text}`}>
              {typeof value === 'number' ? value.toLocaleString('es-CO') : value}
            </p>
            {subtitle && (
              <p className="text-xs text-muted-foreground truncate">{subtitle}</p>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function ActionCard({
  title,
  description,
  icon: Icon,
  colorClass,
  primaryLabel,
  secondaryLabel,
  onPrimary,
  onSecondary,
}: {
  title: string;
  description: string;
  icon: React.ElementType;
  colorClass: string;
  primaryLabel: string;
  secondaryLabel: string;
  onPrimary?: () => void;
  onSecondary?: () => void;
}) {
  return (
    <Card
      className={`transition-all duration-200 hover:shadow-lg ${colorClass}`}
    >
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          <Icon className="h-5 w-5" />
          {title}
        </CardTitle>
        <CardDescription className="text-xs">{description}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        <Button
          className="w-full"
          onClick={onPrimary}
        >
          {primaryLabel}
        </Button>
        <Button
          variant="outline"
          className="w-full"
          onClick={onSecondary}
        >
          {secondaryLabel}
        </Button>
      </CardContent>
    </Card>
  );
}

function ParametrosCard({
  label,
  value,
  description,
  icon: Icon,
  colorClass,
}: ParametrosCardProps) {
  return (
    <div className={`p-3 rounded-lg bg-muted hover:bg-muted/80 transition-colors`}>
      <p className="text-xs text-muted-foreground mb-1">{label}</p>
      <div className="flex items-center gap-2">
        <Icon className={`h-4 w-4 ${colorClass}`} />
        <p className="text-lg font-bold">{value}</p>
      </div>
      <p className="text-xs text-muted-foreground mt-1">{description}</p>
    </div>
  );
}

// ============================================================================
// NominaDashboardPage - Componente Principal
// ============================================================================

export function NominaDashboardPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [currentDate, setCurrentDate] = useState(new Date());

  // Actualizar fecha cada minuto
  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentDate(new Date());
    }, 60000);
    return () => clearInterval(interval);
  }, []);

  // Consultas de datos con React Query
  const { data: stats, isLoading: loadingStats } = useQuery({
    queryKey: ['nomina', 'dashboard', 'stats'],
    queryFn: nominaDashboardService.getStats,
    staleTime: 5 * 60 * 1000, // 5 minutos
    retry: false,
  });

  const { data: costoMensual, isLoading: loadingCosto } = useQuery({
    queryKey: ['nomina', 'reportes', 'costo-mensual'],
    queryFn: nominaDashboardService.getCostoMensual,
    staleTime: 5 * 60 * 1000,
    retry: false,
  });

  const { data: contrataciones, isLoading: loadingContrataciones } = useQuery({
    queryKey: ['nomina', 'reportes', 'contrataciones-mensual'],
    queryFn: nominaDashboardService.getContratacionesMensuales,
    staleTime: 5 * 60 * 1000,
    retry: false,
  });

  const { data: empleados } = useQuery({
    queryKey: ['nomina', 'empleados', 'all'],
    queryFn: nominaDashboardService.getEmpleados,
    staleTime: 10 * 60 * 1000,
    retry: false,
  });

  const isLoading = loadingStats || loadingCosto || loadingContrataciones;

  // Saludo según hora del día
  const getGreeting = () => {
    const hour = currentDate.getHours();
    if (hour < 12) return 'Buenos días';
    if (hour < 18) return 'Buenas tardes';
    return 'Buenas noches';
  };

  const formatDate = (date: Date) => {
    return new Intl.DateTimeFormat('es-CO', {
      day: '2-digit',
      month: 'long',
      year: 'numeric',
    }).format(date);
  };

  // Datos del usuario autenticado (desde AuthContext — no localStorage)
  const userName = user
    ? `${user.first_name} ${user.last_name}`.trim() || user.email
    : 'Usuario';
  const empresaName = user?.empresa?.nombre || 'Empresa';

  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      {/* Header con saludo personalizado */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-foreground">
            {getGreeting()}, {userName.split(' ')[0]}
          </h1>
          <p className="text-muted-foreground">
            Bienvenido al panel de <span className="font-medium">{empresaName}</span>
          </p>
        </div>
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Clock className="h-4 w-4" />
          <span>{formatDate(currentDate)}</span>
        </div>
      </div>

      {/* Asistente de Onboarding (si es primera vez) */}
      <OnboardingAssistant />

      {/* Tarjetas de Métricas */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {isLoading ? (
          <>
            {[1, 2, 3, 4].map((i) => (
              <Card key={i} className="p-4">
                <div className="flex items-center gap-3">
                  <Skeleton className="h-10 w-10 rounded-lg" />
                  <div className="flex-1 space-y-2">
                    <Skeleton className="h-4 w-24" />
                    <Skeleton className="h-7 w-16" />
                  </div>
                </div>
              </Card>
            ))}
          </>
        ) : (
          <>
            <MetricCard
              title="Empleados Activos"
              value={stats?.empleadosActivos ?? 0}
              subtitle={`${stats?.totalEmpleados ?? 0} empleados totales`}
              icon={Users}
              colorClasses={nominaColors.empleados}
              onClick={() => navigate('/dashboard/nomina/empleados')}
            />

            <MetricCard
              title="Periodos Activos"
              value={stats?.periodosActivos ?? 0}
              subtitle={`${stats?.periodosAprobados ?? 0} periodos aprobados`}
              icon={Calendar}
              colorClasses={nominaColors.periodos}
              onClick={() => navigate('/dashboard/nomina/liquidacion')}
            />

            <MetricCard
              title="Estado Sistema"
              value="Operativo"
              icon={CheckCircle2}
              colorClasses={nominaColors.sistema}
            />

            <MetricCard
              title="SMLMV 2025"
              value={formatCurrency(PARAMETROS_LEGALES_2025.smlmv)}
              subtitle="Salario mínimo vigente"
              icon={DollarSign}
              colorClasses={nominaColors.smlmv}
            />
          </>
        )}
      </div>

      {/* Accesos Rápidos */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <ActionCard
          title="Gestión de Empleados"
          description="Administra la información de tu personal"
          icon={Users}
          colorClass="border-l-4 border-l-blue-500 hover:border-l-blue-600"
          primaryLabel="Registrar Nuevo Empleado"
          secondaryLabel="Ver Todos los Empleados"
          onPrimary={() => navigate('/dashboard/nomina/empleados/nuevo')}
          onSecondary={() => navigate('/dashboard/nomina/empleados')}
        />

        <ActionCard
          title="Liquidación de Nómina"
          description="Procesa la nómina de tus empleados"
          icon={FileText}
          colorClass="border-l-4 border-l-indigo-500 hover:border-l-indigo-600"
          primaryLabel="Crear Nuevo Periodo"
          secondaryLabel="Ver Periodos de Nómina"
          onPrimary={() => navigate('/dashboard/nomina/liquidacion')}
          onSecondary={() => navigate('/dashboard/nomina/liquidacion')}
        />

        <ActionCard
          title="Novedades"
          description="Registra horas extras, incapacidades y más"
          icon={AlertTriangle}
          colorClass="border-l-4 border-l-orange-500 hover:border-l-orange-600"
          primaryLabel="Registrar Novedad"
          secondaryLabel="Ver Todas las Novedades"
          onPrimary={() => navigate('/dashboard/nomina/novedades/nueva')}
          onSecondary={() => navigate('/dashboard/nomina/novedades')}
        />

        <ActionCard
          title="Retroactivos"
          description="Gestiona reajustes salariales y diferencias"
          icon={RotateCcw}
          colorClass="border-l-4 border-l-teal-500 hover:border-l-teal-600"
          primaryLabel="Nuevo Proceso Retroactivo"
          secondaryLabel="Ver Procesos Retroactivos"
          onPrimary={() => navigate('/dashboard/nomina/retroactivos/nuevo')}
          onSecondary={() => navigate('/dashboard/nomina/retroactivos')}
        />
      </div>

      {/* Gráficos */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Gráfico Costo de Nómina */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-nomin-accent-copper" />
              Costo de Nómina
            </CardTitle>
            <CardDescription>Últimos 6 periodos aprobados</CardDescription>
          </CardHeader>
          <CardContent>
            <CostoNominaChart data={costoMensual} isLoading={loadingCosto} />
          </CardContent>
        </Card>

        {/* Gráfico Contrataciones */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <UserPlus className="h-5 w-5 text-violet-500" />
              Contrataciones por Mes
            </CardTitle>
            <CardDescription>Últimos 6 meses</CardDescription>
          </CardHeader>
          <CardContent>
            <ContratacionesChart empleados={empleados} isLoading={loadingContrataciones} />
          </CardContent>
        </Card>
      </div>

      {/* Parámetros Legales y Tabla de Aportes */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Parámetros Legales 2025 */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Building2 className="h-5 w-5" />
              Parámetros Legales 2025
            </CardTitle>
            <CardDescription>
              Valores vigentes para el cálculo de nómina según normatividad laboral
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-4">
              <ParametrosCard
                label="SMLMV"
                value={formatCurrency(PARAMETROS_LEGALES_2025.smlmv)}
                description="Salario Mínimo Legal"
                icon={DollarSign}
                colorClass="text-nomin-accent-copper"
              />
              <ParametrosCard
                label="Auxilio de Transporte"
                value={formatCurrency(PARAMETROS_LEGALES_2025.auxilioTransporte)}
                description="Para salarios ≤ 2 SMLMV"
                icon={Calendar}
                colorClass="text-cyan-500"
              />
              <ParametrosCard
                label="UVT"
                value={formatCurrency(PARAMETROS_LEGALES_2025.uvt)}
                description="Unidad de Valor Tributario"
                icon={TrendingUp}
                colorClass="text-indigo-500"
              />
              <ParametrosCard
                label="Tope IBC"
                value={`${PARAMETROS_LEGALES_2025.topeIBC} SMLMV`}
                description={formatCurrency(PARAMETROS_LEGALES_2025.smlmv * 25)}
                icon={Building2}
                colorClass="text-violet-500"
              />
            </div>
          </CardContent>
        </Card>

        {/* Tabla Porcentajes de Aportes */}
        <Card>
          <CardHeader>
            <CardTitle>Porcentajes de Aportes 2025</CardTitle>
            <CardDescription>
              Distribución de aportes entre empleado y empleador
            </CardDescription>
          </CardHeader>
          <CardContent>
            <TablaPorcentajesAportes />
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default NominaDashboardPage;
