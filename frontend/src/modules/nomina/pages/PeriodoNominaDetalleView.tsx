import React, { useState } from 'react';
import { useQueryClient, useMutation } from '@tanstack/react-query';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import { Textarea } from '@/components/ui/textarea';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu';
import { Calculator, CheckCircle, Lock, Download, Unlock, AlertTriangle, AlertCircle, Users, DollarSign, TrendingUp, Banknote, FileText, ChevronDown, User, Shield, ShieldAlert, ShieldCheck } from 'lucide-react';
import { ConfirmarPagoNominaModal } from '../components/ConfirmarPagoNominaModal';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import type { PeriodoNomina, DetalleNomina } from '../types';
import type { ComprobanteEgresoData } from '@/components/shared/comprobante-egreso/comprobante-egreso.types';
import { ComprobanteEgresoUniversal } from '@/components/shared/comprobante-egreso';
import { ImpactoContable } from '@/components/shared/impacto-contable';
import { useComprobanteEgresoPeriodo, periodoNominaQueryKeys } from '../hooks/useNominaPeriodos';
import { gespreconTheme } from '@/lib/theme';
import api from '@/services/api';
import { toast } from 'sonner';
import { getErrorMessage } from '@/utils/getErrorMessage';
import { NominaDetalleModal } from '../components/NominaDetalleModal';

// ─── Flujo de estados del período ────────────────────────────────────────────
// borrador → calculado → aprobado → pagado → cerrado
// Cada acción sólo está disponible en los estados correspondientes.

type AccionKey = 'calcular' | 'aprobar' | 'confirmarPago' | 'cerrar' | 'reabrir';
interface AccionConfig { habilitado: boolean; tooltip: string | null }

function getAccionesConfig(estado: string): Record<AccionKey, AccionConfig> {
  return {
    calcular: {
      habilitado: ['borrador', 'calculado'].includes(estado),
      tooltip: ['aprobado', 'pagado', 'cerrado'].includes(estado)
        ? 'La nómina fue aprobada — use "Reabrir Periodo" para recalcular'
        : null,
    },
    aprobar: {
      habilitado: estado === 'calculado',
      tooltip:
        estado === 'borrador'
          ? 'Calcule la nómina primero'
          : ['aprobado', 'pagado', 'cerrado'].includes(estado)
          ? 'La nómina ya fue aprobada'
          : null,
    },
    confirmarPago: {
      habilitado: estado === 'aprobado',
      tooltip:
        ['borrador', 'calculado'].includes(estado)
          ? 'Apruebe la nómina antes de confirmar el pago'
          : estado === 'pagado'
          ? 'El pago ya fue confirmado ✓'
          : estado === 'cerrado'
          ? 'El periodo está cerrado'
          : null,
    },
    cerrar: {
      habilitado: estado === 'pagado',
      tooltip:
        ['borrador', 'calculado'].includes(estado)
          ? 'Complete el flujo: calcular → aprobar → confirmar pago → cerrar'
          : estado === 'aprobado'
          ? 'Confirme el pago antes de cerrar el periodo'
          : estado === 'cerrado'
          ? 'El periodo ya está cerrado'
          : null,
    },
    reabrir: {
      habilitado: ['aprobado', 'pagado', 'cerrado'].includes(estado),
      tooltip: ['borrador', 'calculado'].includes(estado)
        ? 'Solo disponible desde estados Aprobado, Pagado o Cerrado'
        : null,
    },
  };
}

// Stepper visual del flujo del período
const PASOS_FLUJO = [
  { estado: 'borrador',   label: 'Borrador'  },
  { estado: 'calculado',  label: 'Calculado' },
  { estado: 'aprobado',   label: 'Aprobado'  },
  { estado: 'pagado',     label: 'Pagado'    },
  { estado: 'cerrado',    label: 'Cerrado'   },
] as const;

const ORDEN_ESTADO: Record<string, number> = {
  borrador: 0, calculado: 1, aprobado: 2, pagado: 3, cerrado: 4,
};

function FlujoPeriodoStepper({ estadoActual }: { estadoActual: string }) {
  const pasoActual = ORDEN_ESTADO[estadoActual] ?? 0;
  return (
    <div className="flex items-center gap-0 mb-5 select-none">
      {PASOS_FLUJO.map((paso, i) => {
        const hecho    = i < pasoActual;
        const activo   = i === pasoActual;
        const pendiente = i > pasoActual;
        return (
          <React.Fragment key={paso.estado}>
            {/* Nodo */}
            <div className="flex flex-col items-center">
              <div
                className={[
                  'w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold border-2 transition-all',
                  hecho   ? 'bg-emerald-500 border-emerald-500 text-white'           : '',
                  activo  ? 'bg-nomina-accent-copper border-nomina-accent-copper text-white scale-110 shadow-md' : '',
                  pendiente ? 'bg-transparent border-gray-400 text-gray-400 dark:border-gray-600 dark:text-gray-600' : '',
                ].join(' ')}
              >
                {hecho ? '✓' : i + 1}
              </div>
              <span
                className={[
                  'text-[10px] mt-1 font-medium whitespace-nowrap',
                  hecho   ? 'text-emerald-600 dark:text-emerald-400'  : '',
                  activo  ? 'text-nomina-accent-copper font-bold'      : '',
                  pendiente ? 'text-gray-400 dark:text-gray-600'       : '',
                ].join(' ')}
              >
                {paso.label}
              </span>
            </div>
            {/* Conector */}
            {i < PASOS_FLUJO.length - 1 && (
              <div
                className={[
                  'flex-1 h-0.5 mb-4 mx-1 transition-all',
                  i < pasoActual
                    ? 'bg-emerald-500'
                    : 'bg-gray-300 dark:bg-gray-700',
                ].join(' ')}
              />
            )}
          </React.Fragment>
        );
      })}
    </div>
  );
}

// Botón con tooltip automático cuando está deshabilitado
function ActionButton({
  habilitado,
  tooltip,
  onClick,
  children,
  variant = 'outline',
  className,
  style,
  pending,
}: {
  habilitado: boolean;
  tooltip: string | null;
  onClick?: () => void;
  children: React.ReactNode;
  variant?: 'default' | 'outline' | 'ghost';
  className?: string;
  style?: React.CSSProperties;
  pending?: boolean;
}) {
  const btn = (
    <Button
      variant={variant}
      onClick={onClick}
      disabled={!habilitado || pending}
      className={[
        className,
        !habilitado ? 'opacity-40 pointer-events-none' : '',
      ].join(' ').trim()}
      style={style}
    >
      {children}
    </Button>
  );

  if (!habilitado && tooltip) {
    return (
      <Tooltip delayDuration={200}>
        <TooltipTrigger asChild>
          {/* span necesario: button disabled no dispara hover events */}
          <span className="cursor-not-allowed inline-flex">{btn}</span>
        </TooltipTrigger>
        <TooltipContent side="bottom" className="max-w-56 text-center">
          <p>{tooltip}</p>
        </TooltipContent>
      </Tooltip>
    );
  }

  return btn;
}

export interface PeriodoNominaDetalleViewProps {
  selectedPeriodo: PeriodoNomina;
  onVolver: () => void;
  detalles: DetalleNomina[] | undefined;
  isPending: boolean;
  presupuestalWarnings: string[];
  setPresupuestalWarnings: (warnings: string[]) => void;
  handleAction: (type: 'calcular' | 'aprobar' | 'cerrar' | 'reabrir') => void;
  actionType: 'calcular' | 'aprobar' | 'cerrar' | 'reabrir' | null;
  showActionDialog: boolean;
  setShowActionDialog: (open: boolean) => void;
  actionError: string | null;
  setActionError: (error: string | null) => void;
  confirmAction: (body?: Record<string, unknown>) => void;
  vigenciaAnio: number;
  actionMutationIsPending: boolean;
  getEstadoBadge: (estado: string) => React.ReactNode;
  formatCurrency: (value: number) => string;
  formatDate: (date: string) => string;
  onConfirmarPagoSuccess?: () => void;
}

export function PeriodoNominaDetalleView({
  selectedPeriodo, onVolver, detalles, isPending, presupuestalWarnings,
  setPresupuestalWarnings, handleAction, actionType, showActionDialog, setShowActionDialog,
  actionError, setActionError, confirmAction,
  vigenciaAnio, actionMutationIsPending: actionMutationIsPending,
  getEstadoBadge, formatCurrency, formatDate, onConfirmarPagoSuccess,
}: PeriodoNominaDetalleViewProps) {
  const queryClient = useQueryClient();
  const [detalleNominaId, setDetalleNominaId] = useState<number | null>(null);
  const [showConfirmarPagoModal, setShowConfirmarPagoModal] = useState(false);
  const [observacionesCierre, setObservacionesCierre] = useState('');
  const [showComprobante, setShowComprobante] = useState(false);
  const [comprobanteIdx, setComprobanteIdx] = useState(0);

  // ── Pagar Planilla PILA diferida ──────────────────────────────────────────
  const [showPagarPlanillaModal, setShowPagarPlanillaModal] = useState(false);
  const [planillaFechaPago, setPlanillaFechaPago] = useState('');
  const [planillaNumeroPlanilla, setPlanillaNumeroPlanilla] = useState('');
  const [planillaObservaciones, setPlanillaObservaciones] = useState('');
  const [planillaError, setPlanillaError] = useState<string | null>(null);

  const pagarPlanillaMutation = useMutation({
    mutationFn: async () => {
      const response = await api.post(
        `/nomina/periodos/${selectedPeriodo.id}/pagar-planilla/`,
        {
          fecha_pago: planillaFechaPago,
          ...(planillaNumeroPlanilla ? { numero_planilla: planillaNumeroPlanilla } : {}),
          ...(planillaObservaciones  ? { observaciones:     planillaObservaciones  } : {}),
        },
      );
      return response.data;
    },
    onSuccess: () => {
      toast.success('Planilla PILA pagada', {
        description: 'El comprobante PILA fue marcado como PAGADO correctamente.',
      });
      setShowPagarPlanillaModal(false);
      setPlanillaFechaPago('');
      setPlanillaNumeroPlanilla('');
      setPlanillaObservaciones('');
      setPlanillaError(null);
      queryClient.invalidateQueries({
        queryKey: periodoNominaQueryKeys.comprobanteEgreso(selectedPeriodo.id, 'nomina'),
      });
      onConfirmarPagoSuccess?.();
    },
    onError: (error: unknown) => {
      setPlanillaError(getErrorMessage(error));
    },
  });

  const periodoAprobadoOPagado = ['aprobado', 'pagado', 'cerrado'].includes(selectedPeriodo.estado);
  const { data: ceData } = useComprobanteEgresoPeriodo(
    selectedPeriodo.id,
    'nomina',
    periodoAprobadoOPagado,
  );
  const comprobantesDisponibles: ComprobanteEgresoData[] = ceData?.comprobantes ?? [];
  const comprobantesEmpleados = comprobantesDisponibles.filter(c => c.tipo_comprobante === 'empleado');
  const comprobantePlanilla = comprobantesDisponibles.find(c => c.tipo_comprobante === 'planilla');

  return (
    <div className="space-y-6">
        {/* Header con botón de regreso */}
        <div className="flex justify-between items-center">
          <div>
            <Button variant="ghost" onClick={() => onVolver()} className="mb-2">
              ← Volver a periodos
            </Button>
            <h1 className="text-3xl font-bold text-nomina-accent-copper dark:text-nomin-accent-copper">
              Periodo {selectedPeriodo.mes}/{selectedPeriodo.anio}
            </h1>
            <p className="text-nomina-text-secondary mt-1">
              {formatDate(selectedPeriodo.fecha_inicio)} - {formatDate(selectedPeriodo.fecha_fin)}
            </p>
          </div>
          <div className="flex gap-2">
            {getEstadoBadge(selectedPeriodo.estado)}
          </div>
        </div>

        {/* Advertencia presupuestal: se muestra si el CDP/RP no pudieron crearse */}
        {presupuestalWarnings.length > 0 && (
          <div className="rounded-lg border border-red-400 bg-red-50 p-4 text-red-800 dark:bg-red-900/20 dark:border-red-700 dark:text-red-300">
            <div className="flex items-start gap-2">
              <AlertCircle className="h-5 w-5 mt-0.5 flex-shrink-0" />
              <div className="flex-1">
                <p className="font-semibold text-sm">Saldo insuficiente en rubros presupuestales</p>
                {presupuestalWarnings.map((w, i) => (
                  <p key={i} className="text-sm mt-1">{w}</p>
                ))}
                <p className="text-xs mt-2 opacity-75">
                  El pago no puede confirmarse hasta resolver este problema.
                  Ajuste los saldos de los rubros en Presupuestal → Modificaciones
                  o corrija la configuración en Nómina → Configuración → Rubros y vuelva a calcular.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Banner: Planilla PILA pendiente de pago */}
        {selectedPeriodo.planilla_pago_diferido && !selectedPeriodo.fecha_pago_planilla && (
          <div className="rounded-lg border border-amber-400 bg-amber-50 p-4 dark:bg-amber-900/20 dark:border-amber-700">
            <div className="flex items-start gap-2">
              <ShieldAlert className="h-5 w-5 mt-0.5 flex-shrink-0 text-amber-600 dark:text-amber-400" />
              <div className="flex-1">
                <p className="font-semibold text-sm text-amber-800 dark:text-amber-300">
                  Planilla de seguridad social (PILA) pendiente de pago
                </p>
                <p className="text-xs mt-1 text-amber-700 dark:text-amber-400">
                  Al aprobar esta nómina se marcó el pago de la planilla como diferido.
                  Registre el pago cuando lo realice en el banco para mantener la trazabilidad presupuestal completa.
                </p>
              </div>
              <Button
                size="sm"
                variant="outline"
                className="border-amber-400 text-amber-700 hover:bg-amber-100 dark:border-amber-600 dark:text-amber-400 dark:hover:bg-amber-900/40 shrink-0"
                onClick={() => setShowPagarPlanillaModal(true)}
                disabled={!['aprobado', 'pagado', 'cerrado'].includes(selectedPeriodo.estado)}
              >
                <ShieldAlert className="h-3.5 w-3.5 mr-1.5" />
                Registrar pago
              </Button>
            </div>
          </div>
        )}

        {/* Banner: Planilla PILA ya pagada */}
        {selectedPeriodo.planilla_pago_diferido && selectedPeriodo.fecha_pago_planilla && (
          <div className="rounded-lg border border-emerald-300 bg-emerald-50 p-3 dark:bg-emerald-900/20 dark:border-emerald-700">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
              <p className="text-sm text-emerald-700 dark:text-emerald-300">
                Planilla PILA pagada el{' '}
                <strong>{formatDate(selectedPeriodo.fecha_pago_planilla)}</strong>
              </p>
            </div>
          </div>
        )}

        {/* Acciones del periodo */}
        <Card>
          <CardHeader>
            <CardTitle>Acciones del Periodo</CardTitle>
          </CardHeader>
          <CardContent>
            {/* Stepper de flujo */}
            <FlujoPeriodoStepper estadoActual={selectedPeriodo.estado} />

            {/* Botones de acción con lógica de habilitación por estado */}
            {(() => {
              const acc = getAccionesConfig(selectedPeriodo.estado);
              // Bloquear "Confirmar Pago" si hay advertencias presupuestales pendientes
              const tieneProblemasPresupuestales = presupuestalWarnings.length > 0;
              const confirmarPagoHabilitado = acc.confirmarPago.habilitado && !tieneProblemasPresupuestales;
              const confirmarPagoTooltip = tieneProblemasPresupuestales
                ? 'No se puede confirmar el pago: hay problemas con los rubros presupuestales. Recalcule la nómina después de corregir los saldos.'
                : acc.confirmarPago.tooltip;
              return (
                <TooltipProvider>
                  <div className="flex flex-wrap gap-3">

                    {/* 1. Calcular Nómina */}
                    <ActionButton
                      habilitado={acc.calcular.habilitado}
                      tooltip={acc.calcular.tooltip}
                      onClick={() => handleAction('calcular')}
                      variant="default"
                      pending={isPending}
                      style={acc.calcular.habilitado ? { backgroundColor: gespreconTheme.colors.primary, color: 'white' } : undefined}
                    >
                      <Calculator className="h-4 w-4 mr-2" />
                      Calcular Nómina
                    </ActionButton>

                    {/* 2. Aprobar */}
                    <ActionButton
                      habilitado={acc.aprobar.habilitado}
                      tooltip={acc.aprobar.tooltip}
                      onClick={() => handleAction('aprobar')}
                      pending={isPending}
                    >
                      <CheckCircle className="h-4 w-4 mr-2" />
                      Aprobar
                    </ActionButton>

                    {/* 3. Confirmar Pago */}
                    <ActionButton
                      habilitado={confirmarPagoHabilitado}
                      tooltip={confirmarPagoTooltip}
                      onClick={() => setShowConfirmarPagoModal(true)}
                      pending={isPending}
                      className={confirmarPagoHabilitado
                        ? 'border-green-400 text-green-700 hover:bg-green-50 dark:border-green-600 dark:text-green-400'
                        : ''}
                    >
                      <Banknote className="h-4 w-4 mr-2" />
                      Confirmar Pago
                    </ActionButton>

                    {/* 4. Cerrar Periodo */}
                    <ActionButton
                      habilitado={acc.cerrar.habilitado}
                      tooltip={acc.cerrar.tooltip}
                      onClick={() => handleAction('cerrar')}
                      pending={isPending}
                    >
                      <Lock className="h-4 w-4 mr-2" />
                      Cerrar Periodo
                    </ActionButton>

                    {/* 5. Reabrir Periodo */}
                    <ActionButton
                      habilitado={acc.reabrir.habilitado}
                      tooltip={acc.reabrir.tooltip}
                      onClick={() => handleAction('reabrir')}
                      pending={isPending}
                      className={acc.reabrir.habilitado
                        ? 'border-orange-300 text-orange-700 hover:bg-orange-50 dark:border-orange-600 dark:text-orange-400 dark:hover:bg-orange-950'
                        : ''}
                    >
                      <Unlock className="h-4 w-4 mr-2" />
                      Reabrir Periodo
                    </ActionButton>

                    {/* 6. Ver Comprobante de Egreso — solo aprobado/pagado/cerrado */}
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button
                          variant="outline"
                          disabled={!periodoAprobadoOPagado || comprobantesDisponibles.length === 0}
                        >
                          <FileText className="h-4 w-4 mr-2" />
                          Comprobantes Egreso
                          <ChevronDown className="h-4 w-4 ml-2" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end" className="w-72 max-h-80 overflow-y-auto">
                        {comprobantesEmpleados.length > 0 && (
                          <>
                            <div className="px-2 py-1.5 text-xs font-semibold text-muted-foreground">
                              Comprobantes por Empleado ({comprobantesEmpleados.length})
                            </div>
                            {comprobantesEmpleados.map((ce, idx) => (
                              <DropdownMenuItem
                                key={`emp-${idx}`}
                                onClick={() => {
                                  const realIdx = comprobantesDisponibles.indexOf(ce);
                                  setComprobanteIdx(realIdx);
                                  setShowComprobante(true);
                                }}
                                className="flex items-center gap-2 cursor-pointer"
                              >
                                <User className="h-4 w-4 text-blue-600 flex-shrink-0" />
                                <div className="flex-1 min-w-0">
                                  <div className="text-sm font-medium truncate">{ce.tercero.nombre}</div>
                                  <div className="text-xs text-muted-foreground">{ce.empleado_cargo} — #{ce.numero_comprobante}</div>
                                </div>
                              </DropdownMenuItem>
                            ))}
                          </>
                        )}
                        {comprobantePlanilla && (
                          <>
                            <DropdownMenuSeparator />
                            <div className="px-2 py-1.5 text-xs font-semibold text-muted-foreground">
                              Planilla de Seguridad Social
                            </div>
                            <DropdownMenuItem
                              onClick={() => {
                                const realIdx = comprobantesDisponibles.indexOf(comprobantePlanilla);
                                setComprobanteIdx(realIdx);
                                setShowComprobante(true);
                              }}
                              className="flex items-center gap-2 cursor-pointer"
                            >
                              <Shield className="h-4 w-4 text-emerald-600 flex-shrink-0" />
                              <div className="flex-1 min-w-0">
                                <div className="text-sm font-medium truncate">{comprobantePlanilla.tercero.nombre}</div>
                                <div className="text-xs text-muted-foreground">#{comprobantePlanilla.numero_comprobante}</div>
                              </div>
                            </DropdownMenuItem>
                          </>
                        )}
                      </DropdownMenuContent>
                    </DropdownMenu>

                    {/* 7. Exportar Reportes — siempre disponible */}
                    <Button variant="outline">
                      <Download className="h-4 w-4 mr-2" />
                      Exportar Reportes
                    </Button>

                    {/* 8. Pagar Planilla PILA — solo cuando la planilla fue diferida */}
                    {selectedPeriodo.planilla_pago_diferido && (
                      <ActionButton
                        habilitado={
                          ['aprobado', 'pagado', 'cerrado'].includes(selectedPeriodo.estado) &&
                          !selectedPeriodo.fecha_pago_planilla
                        }
                        tooltip={
                          selectedPeriodo.fecha_pago_planilla
                            ? `Planilla pagada el ${formatDate(selectedPeriodo.fecha_pago_planilla)}`
                            : !['aprobado', 'pagado', 'cerrado'].includes(selectedPeriodo.estado)
                            ? 'Disponible a partir del estado Aprobado'
                            : null
                        }
                        onClick={() => setShowPagarPlanillaModal(true)}
                        pending={pagarPlanillaMutation.isPending}
                        className={
                          !selectedPeriodo.fecha_pago_planilla
                            ? 'border-amber-400 text-amber-700 hover:bg-amber-50 dark:border-amber-600 dark:text-amber-400 dark:hover:bg-amber-950'
                            : 'border-emerald-400 text-emerald-700 hover:bg-emerald-50 dark:border-emerald-600 dark:text-emerald-400'
                        }
                      >
                        {selectedPeriodo.fecha_pago_planilla ? (
                          <ShieldCheck className="h-4 w-4 mr-2" />
                        ) : (
                          <ShieldAlert className="h-4 w-4 mr-2" />
                        )}
                        Planilla PILA
                        {!selectedPeriodo.fecha_pago_planilla && (
                          <Badge className="ml-2 text-[10px] bg-amber-100 text-amber-700 border-amber-300 dark:bg-amber-900/40 dark:text-amber-300 dark:border-amber-700">
                            Pendiente
                          </Badge>
                        )}
                      </ActionButton>
                    )}

                  </div>
                </TooltipProvider>
              );
            })()}
          </CardContent>
        </Card>

        {/* Resumen del periodo */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-nomina-text-secondary flex items-center gap-2">
                <Users className="h-4 w-4" />
                Empleados
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{selectedPeriodo.total_empleados ?? 0}</div>
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-nomina-text-secondary flex items-center gap-2">
                <TrendingUp className="h-4 w-4" />
                Total Devengado
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-nomin-accent-green">
                {formatCurrency(selectedPeriodo.total_devengados ?? 0)}
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-nomina-text-secondary flex items-center gap-2">
                <AlertCircle className="h-4 w-4" />
                Total Deducciones
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-nomin-accent-rose">
                {formatCurrency(selectedPeriodo.total_deducciones ?? 0)}
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-nomina-text-secondary flex items-center gap-2">
                <DollarSign className="h-4 w-4" />
                Neto a Pagar
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-nomina-accent-copper dark:text-nomin-accent-copper">
                {formatCurrency(selectedPeriodo.total_neto_pagar ?? 0)}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Tabla de detalles por empleado */}
        <Card>
          <CardHeader>
            <CardTitle>Detalles por Empleado</CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Empleado</TableHead>
                  <TableHead>Cargo</TableHead>
                  <TableHead className="text-right">Devengado</TableHead>
                  <TableHead className="text-right">Deducciones</TableHead>
                  <TableHead className="text-right">Neto</TableHead>
                  <TableHead>Estado</TableHead>
                  <TableHead className="text-right">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {(Array.isArray(detalles) ? detalles : detalles?.results ?? []).map((detalle: { id: number; empleado_nombre?: string; empleado_data?: { nombre_completo?: string; cargo?: string }; cargo?: string; total_devengados?: number; total_deducciones?: number; neto_pagar?: number; estado?: string }) => (
                  <TableRow key={detalle.id}>
                    <TableCell className="font-medium">
                      {detalle.empleado_nombre ?? detalle.empleado_data?.nombre_completo}
                    </TableCell>
                    <TableCell>{detalle.cargo ?? detalle.empleado_data?.cargo}</TableCell>
                    <TableCell className="text-right">
                      {formatCurrency(detalle.total_devengados ?? detalle.total_devengado ?? 0)}
                    </TableCell>
                    <TableCell className="text-right text-nomin-accent-rose">
                      {formatCurrency(detalle.total_deducciones ?? 0)}
                    </TableCell>
                    <TableCell className="text-right font-bold">
                      {formatCurrency(detalle.neto_pagar ?? 0)}
                    </TableCell>
                    <TableCell>{getEstadoBadge(detalle.estado)}</TableCell>
                    <TableCell className="text-right">
                      <Button variant="ghost" size="sm" onClick={() => setDetalleNominaId(detalle.id)}>
                        Ver Detalle
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        {/* Impacto Contable: Aportes y Provisiones */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <ImpactoContable
            referenciaModulo="NOMINA_APORTES"
            referenciaId={selectedPeriodo.id}
            titulo="Impacto Contable — Aportes"
          />
          <ImpactoContable
            referenciaModulo="NOMINA_PROVISIONES"
            referenciaId={selectedPeriodo.id}
            titulo="Impacto Contable — Provisiones"
          />
        </div>

        {/* Dialog de confirmación de acciones */}
        <Dialog open={showActionDialog} onOpenChange={(open) => { if (!open) { setActionError(null); setObservacionesCierre(''); } setShowActionDialog(open); }}>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>
                {actionType === 'calcular' && 'Calcular Nómina'}
                {actionType === 'aprobar' && 'Aprobar Nómina'}
                {actionType === 'cerrar' && 'Cerrar Periodo'}
                {actionType === 'reabrir' && 'Reabrir Periodo'}
              </DialogTitle>
              <DialogDescription>
                {actionType === 'calcular' &&
                  'Se calculará la nómina para todos los empleados activos. ¿Desea continuar?'}
                {actionType === 'aprobar' &&
                  'Se certificará el CDP, se expedirá el RP y se creará la OP. ¿Desea continuar?'}
                {actionType === 'cerrar' && selectedPeriodo.estado === 'pagado' &&
                  'El periodo ya está completamente pagado. Se sellará como cerrado de forma definitiva. ¿Desea continuar?'}
                {actionType === 'cerrar' && selectedPeriodo.estado !== 'pagado' &&
                  'Se causará la OP y se creará la PP. El periodo quedará cerrado. ¿Desea continuar?'}
                {actionType === 'reabrir' &&
                  'Se anularán los documentos presupuestales en orden inverso (PP → OP → RP → CDP) y el periodo volverá al estado Borrador. ¿Desea continuar?'}
              </DialogDescription>
            </DialogHeader>
            {actionError && (
              <p className="text-sm text-nomin-accent-rose bg-nomin-accent-rose/10 rounded px-3 py-2 border border-nomin-accent-rose/30">
                {actionError}
              </p>
            )}
            {actionType === 'cerrar' && (
              <div className="space-y-2">
                <label className="text-sm font-medium">Observaciones (opcional)</label>
                <Textarea
                  placeholder="Notas del cierre del periodo..."
                  value={observacionesCierre}
                  onChange={(e) => setObservacionesCierre(e.target.value)}
                  maxLength={500}
                  rows={3}
                />
              </div>
            )}
            <DialogFooter>
              <Button variant="outline" onClick={() => { setActionError(null); setObservacionesCierre(''); setShowActionDialog(false); }}>
                Cancelar
              </Button>
              <Button
                onClick={() => {
                  if (actionType === 'cerrar' && observacionesCierre) {
                    confirmAction({ observaciones: observacionesCierre });
                  } else {
                    confirmAction();
                  }
                }}
                disabled={isPending}
                style={{
                  backgroundColor: actionType === 'reabrir' ? '#f97316' : gespreconTheme.colors.primary,
                  color: 'white'
                }}
              >
                {isPending ? 'Procesando...' : 'Confirmar'}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Modal de detalle de nómina por empleado */}
        <NominaDetalleModal
          nominaId={detalleNominaId}
          open={detalleNominaId !== null}
          onOpenChange={(open) => { if (!open) setDetalleNominaId(null); }}
        />

        {/* Modal: Confirmar Pago de Nómina */}
        {showConfirmarPagoModal && (
          <ConfirmarPagoNominaModal
            open={showConfirmarPagoModal}
            onOpenChange={setShowConfirmarPagoModal}
            periodo={selectedPeriodo}
            onSuccess={() => {
              setShowConfirmarPagoModal(false);
              queryClient.invalidateQueries({
                queryKey: periodoNominaQueryKeys.comprobanteEgreso(selectedPeriodo.id, 'nomina'),
              });
              onConfirmarPagoSuccess?.();
            }}
          />
        )}

        {/* Modal: Pagar Planilla PILA diferida */}
        <Dialog
          open={showPagarPlanillaModal}
          onOpenChange={(open) => {
            if (!open) {
              setPlanillaError(null);
              setPlanillaFechaPago('');
              setPlanillaNumeroPlanilla('');
              setPlanillaObservaciones('');
            }
            setShowPagarPlanillaModal(open);
          }}
        >
          <DialogContent>
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <ShieldAlert className="h-5 w-5 text-amber-600" />
                Registrar pago de Planilla PILA
              </DialogTitle>
              <DialogDescription>
                Registre la fecha en que realizó el pago de la planilla de seguridad social
                (salud, pensión, ARL y parafiscales) en el banco o corresponsal.
              </DialogDescription>
            </DialogHeader>

            <div className="space-y-4">
              {/* Fecha de pago */}
              <div className="space-y-1.5">
                <Label htmlFor="pila-fecha-pago">
                  Fecha de pago <span className="text-red-500">*</span>
                </Label>
                <Input
                  id="pila-fecha-pago"
                  type="date"
                  value={planillaFechaPago}
                  onChange={(e) => setPlanillaFechaPago(e.target.value)}
                  max={new Date().toISOString().split('T')[0]}
                />
              </div>

              {/* Número de planilla (opcional) */}
              <div className="space-y-1.5">
                <Label htmlFor="pila-numero-planilla">
                  Número de planilla <span className="text-slate-400 text-xs">(opcional)</span>
                </Label>
                <Input
                  id="pila-numero-planilla"
                  type="text"
                  placeholder="Ej: 20240101234567"
                  value={planillaNumeroPlanilla}
                  onChange={(e) => setPlanillaNumeroPlanilla(e.target.value)}
                  maxLength={30}
                />
              </div>

              {/* Observaciones (opcional) */}
              <div className="space-y-1.5">
                <Label htmlFor="pila-observaciones">
                  Observaciones <span className="text-slate-400 text-xs">(opcional)</span>
                </Label>
                <Textarea
                  id="pila-observaciones"
                  placeholder="Notas adicionales sobre el pago..."
                  value={planillaObservaciones}
                  onChange={(e) => setPlanillaObservaciones(e.target.value)}
                  maxLength={500}
                  rows={3}
                />
              </div>

              {planillaError && (
                <p className="text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2 dark:bg-red-900/20 dark:border-red-700 dark:text-red-300">
                  {planillaError}
                </p>
              )}
            </div>

            <DialogFooter>
              <Button
                variant="outline"
                onClick={() => {
                  setPlanillaError(null);
                  setShowPagarPlanillaModal(false);
                }}
              >
                Cancelar
              </Button>
              <Button
                onClick={() => {
                  setPlanillaError(null);
                  if (!planillaFechaPago) {
                    setPlanillaError('La fecha de pago es obligatoria.');
                    return;
                  }
                  pagarPlanillaMutation.mutate();
                }}
                disabled={pagarPlanillaMutation.isPending || !planillaFechaPago}
                style={{ backgroundColor: gespreconTheme.colors.primary, color: 'white' }}
              >
                {pagarPlanillaMutation.isPending ? 'Registrando...' : 'Confirmar pago'}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Modal: Comprobante de Egreso */}
        {showComprobante && comprobantesDisponibles[comprobanteIdx] && (
          <ComprobanteEgresoUniversal
            data={comprobantesDisponibles[comprobanteIdx]}
            inmutable={ceData?.inmutable === true}
            onCerrar={() => setShowComprobante(false)}
          />
        )}
      </div>
  );
}
