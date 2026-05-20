/**
 * Asistente de Onboarding para el módulo de Nómina
 * Guía paso a paso para la configuración inicial del sistema
 *
 * Dark mode: Dimensional Layering + OLED dark — bordes visibles, elevación,
 * glow sutil en copper accent para coherencia con el tema nómina.
 */

import { useNavigate } from 'react-router-dom';
import {
  CheckCircle2,
  Building2,
  UserCheck,
  Calculator,
  Settings,
  ArrowRight,
  AlertCircle,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { useQuery } from '@tanstack/react-query';
import api from '@/services/api';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import { cn } from '@/lib/utils';

interface OnboardingStep {
  id: number;
  title: string;
  description: string;
  completed: boolean;
  action: () => void;
  icon: React.ElementType;
}

export function OnboardingAssistant() {
  const navigate = useNavigate();
  const { user } = useAuth();

  // La empresa ya está disponible desde el usuario autenticado (viene del login)
  const empresaConfigurada = !!(user?.empresa?.nit && user?.empresa?.nombre);

  // Consulta estadísticas
  const { data: stats } = useQuery({
    queryKey: ['nomina', 'dashboard', 'stats'],
    queryFn: async () => {
      const response = await api.get('/nomina/dashboard/stats/');
      return response.data;
    },
    retry: false,
  });

  // Pasos de onboarding
  const onboardingSteps: OnboardingStep[] = [
    {
      id: 1,
      title: 'Configurar empresa',
      description: user?.empresa
        ? `${user.empresa.nombre} · NIT: ${user.empresa.nit}`
        : 'Datos básicos, NIT, representante legal',
      completed: empresaConfigurada,
      action: () => navigate('/dashboard/nomina/configuracion'),
      icon: Building2,
    },
    {
      id: 2,
      title: 'Vincular empleados',
      description:
        (stats?.totalEmpleados || 0) > 0
          ? `${stats.totalEmpleados} empleado${stats.totalEmpleados > 1 ? 's' : ''} vinculado${stats.totalEmpleados > 1 ? 's' : ''} · Clic para agregar más`
          : 'Importa beneficiarios tipo Empleado a nómina',
      completed: (stats?.totalEmpleados || 0) > 0,
      action: () => navigate('/dashboard/nomina/empleados?vincular=true'),
      icon: UserCheck,
    },
    {
      id: 3,
      title: 'Configurar conceptos',
      description: 'Activa los conceptos de nómina que usarás',
      completed: true, // Los conceptos se precargan
      action: () => navigate('/dashboard/nomina/conceptos'),
      icon: Settings,
    },
    {
      id: 4,
      title: 'Crear primer periodo',
      description: 'Liquida tu primera nómina',
      completed: (stats?.periodosActivos || 0) > 0,
      action: () => navigate('/dashboard/nomina/liquidacion'),
      icon: Calculator,
    },
  ];

  const completedSteps = onboardingSteps.filter((s) => s.completed).length;
  const progress = (completedSteps / onboardingSteps.length) * 100;
  const isComplete = completedSteps === onboardingSteps.length;

  // Ocultar si ya está completo y hay datos
  const shouldShow = !isComplete || (stats?.totalEmpleados || 0) === 0;

  if (!shouldShow) {
    return null;
  }

  return (
    <Card
      className={cn(
        'border transition-all duration-300',
        // Light mode
        'border-nomin-accent-copper/30 bg-gradient-to-br from-amber-50/60 to-orange-50/40',
        // Dark mode — elevated card with copper glow
        'dark:border-nomin-accent-copper/25 dark:bg-gradient-to-br dark:from-[#1E1814] dark:to-[#1A1510]',
        'dark:shadow-[0_4px_24px_-6px_rgba(184,115,51,0.15),inset_0_1px_0_0_rgba(232,200,158,0.06)]',
      )}
    >
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2 text-foreground dark:text-nomin-accent-copper">
              <Calculator className="h-5 w-5" />
              Asistente de Configuración
            </CardTitle>
            <CardDescription className="text-nomin-accent-copper/70 dark:text-[#C8B8AC]">
              Completa estos pasos para habilitar todas las funciones
            </CardDescription>
          </div>
          <Badge
            variant="outline"
            className={cn(
              'transition-colors',
              'border-nomin-accent-copper/40 text-nomin-accent-copper',
              'dark:border-nomin-accent-copper/30 dark:text-nomin-accent-copper dark:bg-nomin-accent-copper/10',
            )}
          >
            {completedSteps}/{onboardingSteps.length} completados
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <Progress value={progress} className="h-2" />

        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
          {onboardingSteps.map((step) => (
            <div
              key={step.id}
              onClick={step.action}
              className={cn(
                'flex items-start gap-3 p-3 rounded-lg border transition-all duration-200 cursor-pointer group',
                step.completed
                  ? [
                    // Completado — Light
                    'bg-green-50/80 border-green-200 hover:border-green-400',
                    // Completado — Dark: sutil glow verde
                    'dark:bg-emerald-950/25 dark:border-emerald-700/40',
                    'dark:hover:border-emerald-500/60 dark:hover:bg-emerald-950/35',
                    'dark:shadow-[0_2px_12px_-4px_rgba(16,185,129,0.12)]',
                  ]
                  : [
                    // Pendiente — Light
                    'bg-white border-slate-200 hover:border-nomin-accent-copper/50',
                    // Pendiente — Dark: elevación + borde visible
                    'dark:bg-[#221C17] dark:border-[#4A3A32] dark:hover:border-nomin-accent-copper/50',
                    'dark:hover:bg-[#2A2219] dark:hover:shadow-[0_4px_16px_-4px_rgba(184,115,51,0.15)]',
                  ],
              )}
            >
              <div
                className={cn(
                  'mt-0.5 flex-shrink-0 transition-colors',
                  step.completed
                    ? 'text-green-600 dark:text-emerald-400'
                    : 'text-nomin-accent-copper dark:text-nomin-accent-copper',
                )}
              >
                {step.completed ? (
                  <CheckCircle2 className="h-5 w-5" />
                ) : (
                  <step.icon className="h-5 w-5" />
                )}
              </div>
              <div className="flex-1 min-w-0">
                <p
                  className={cn(
                    'font-medium text-sm transition-colors',
                    step.completed
                      ? 'text-green-700 dark:text-emerald-300'
                      : 'text-foreground dark:text-slate-100 group-hover:dark:text-nomin-accent-copper',
                  )}
                >
                  {step.title}
                </p>
                <p className="text-xs text-muted-foreground dark:text-[#8B7A6E] truncate">
                  {step.description}
                </p>
              </div>
              <ArrowRight
                className={cn(
                  'h-4 w-4 flex-shrink-0 ml-1 transition-all duration-200',
                  'group-hover:translate-x-0.5',
                  step.completed
                    ? 'text-green-400 dark:text-emerald-500'
                    : 'text-slate-300 dark:text-[#6B5C54] group-hover:text-nomin-accent-copper dark:group-hover:text-nomin-accent-copper',
                )}
              />
            </div>
          ))}
        </div>

        {progress === 100 && (
          <div
            className={cn(
              'flex items-center gap-2 p-3 rounded-lg border',
              'bg-green-50 border-green-200',
              'dark:bg-emerald-950/25 dark:border-emerald-700/40',
              'dark:shadow-[0_2px_12px_-4px_rgba(16,185,129,0.1)]',
            )}
          >
            <CheckCircle2 className="h-5 w-5 text-green-600 dark:text-emerald-400" />
            <div className="flex-1">
              <p className="font-medium text-sm text-green-700 dark:text-emerald-300">
                ¡Configuración completada!
              </p>
              <p className="text-xs text-green-600/70 dark:text-emerald-400/60">
                Ya puedes comenzar a liquidar nómina
              </p>
            </div>
          </div>
        )}

        {progress < 100 && (
          <div
            className={cn(
              'flex items-center gap-2 p-3 rounded-lg border',
              'bg-amber-50 border-amber-200',
              'dark:bg-amber-950/20 dark:border-amber-700/40',
              'dark:shadow-[0_2px_12px_-4px_rgba(245,158,11,0.1)]',
            )}
          >
            <AlertCircle className="h-5 w-5 text-amber-600 dark:text-amber-400" />
            <div className="flex-1">
              <p className="font-medium text-sm text-amber-700 dark:text-amber-300">
                Configuración pendiente
              </p>
              <p className="text-xs text-amber-600/70 dark:text-amber-400/50">
                Completa los pasos marcados para habilitar todas las funciones
              </p>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export default OnboardingAssistant;
