import React from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Dialog, DialogContent, DialogDescription,
  DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import {
  Select, SelectContent, SelectItem,
  SelectTrigger, SelectValue,
} from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Plus, Calendar,
  Info, Users, TrendingUp, TrendingDown, Wallet,
  CheckCircle2, Circle, ShieldAlert,
} from 'lucide-react';
import type { PeriodoNomina } from '../types';
import { gespreconTheme, cn } from '@/lib/theme';

// ─────────────────────────────────────────────────
//  Variables de estilos (light + dark mode)
// ─────────────────────────────────────────────────

/** Estilos de la tarjeta principal de periodo */
const CARD = {
  base: 'cursor-pointer transition-all duration-200 border hover:shadow-md'
       + ' bg-white dark:bg-slate-800/90'
       + ' border-slate-200 dark:border-slate-700'
       + ' hover:border-slate-300 dark:hover:border-slate-500'
       + ' hover:-translate-y-px'
       + ' !py-0 gap-0',  // elimina py-6 y gap-6 del Card base de shadcn

  title: 'text-sm font-bold text-slate-900 dark:text-slate-50 leading-tight',
  date:  'text-xs text-slate-500 dark:text-slate-400',

  divider: 'border-t border-slate-100 dark:border-slate-700/70',

  statLabel: 'text-[10px] leading-none text-slate-500 dark:text-slate-400 uppercase tracking-wide',
  statValue: 'text-sm font-semibold text-slate-800 dark:text-slate-100',

  statGreen: 'text-sm font-semibold text-emerald-600 dark:text-emerald-400',
  statRed:   'text-sm font-semibold text-rose-500   dark:text-rose-400',
  statAmber: 'text-sm font-semibold text-amber-600  dark:text-amber-400',

  iconNeutral: 'h-3.5 w-3.5 shrink-0 text-slate-400 dark:text-slate-500',
  iconGreen:   'h-3.5 w-3.5 shrink-0 text-emerald-500 dark:text-emerald-400',
  iconRed:     'h-3.5 w-3.5 shrink-0 text-rose-400   dark:text-rose-400',
  iconAmber:   'h-3.5 w-3.5 shrink-0 text-amber-500  dark:text-amber-400',
} as const;

/** Estilos del badge de tipo de periodo */
const TIPO_BADGE = 'text-xs capitalize bg-slate-100 dark:bg-slate-700'
                 + ' text-slate-600 dark:text-slate-300'
                 + ' border-slate-200 dark:border-slate-600';

/** Estilos de los badges de documentos presupuestales */
const DOC_BADGE = {
  cdp: 'text-[10px] px-1.5 py-0'
     + ' bg-amber-50   dark:bg-amber-900/30'
     + ' text-amber-700 dark:text-amber-300'
     + ' border-amber-300 dark:border-amber-700/60',

  rp:  'text-[10px] px-1.5 py-0'
     + ' bg-purple-50   dark:bg-purple-900/30'
     + ' text-purple-700 dark:text-purple-300'
     + ' border-purple-200 dark:border-purple-700/60',

  op:  'text-[10px] px-1.5 py-0'
     + ' bg-emerald-50   dark:bg-emerald-900/30'
     + ' text-emerald-700 dark:text-emerald-300'
     + ' border-emerald-200 dark:border-emerald-700/60',
} as const;

/** Estilos de la barra de ciclo de vida */
const CICLO = {
  nodePast:   'w-3.5 h-3.5 rounded-full flex items-center justify-center border-2'
            + ' bg-green-500 border-green-500 dark:border-green-400',
  nodeActive: 'w-3.5 h-3.5 rounded-full flex items-center justify-center border-2'
            + ' bg-white dark:bg-slate-800 border-green-500 dark:border-green-400',
  nodeFuture: 'w-3.5 h-3.5 rounded-full border-2'
            + ' bg-white dark:bg-slate-700 border-slate-300 dark:border-slate-500',

  labelPast:   'text-[9px] mt-0.5 leading-none whitespace-nowrap text-green-600  dark:text-green-400',
  labelActive: 'text-[9px] mt-0.5 leading-none whitespace-nowrap font-semibold text-green-700 dark:text-green-300',
  labelFuture: 'text-[9px] mt-0.5 leading-none whitespace-nowrap text-slate-400  dark:text-slate-500',

  connPast:   'h-px flex-1 mx-0.5 mb-3 rounded bg-green-400  dark:bg-green-500/70',
  connFuture: 'h-px flex-1 mx-0.5 mb-3 rounded bg-slate-200 dark:bg-slate-600',
} as const;

/** Estilos del encabezado de página */
const PAGE = {
  title:    'text-3xl font-bold text-amber-700 dark:text-amber-400',
  subtitle: 'text-sm text-slate-500 dark:text-slate-400 mt-1',
  emptyIcon: 'h-12 w-12 mx-auto mb-3 text-slate-300 dark:text-slate-600',
  emptyTitle: 'font-medium text-slate-600 dark:text-slate-300',
  emptyDesc:  'text-sm mt-1 mb-4 text-slate-400 dark:text-slate-500',
  loadingText: 'text-slate-400 dark:text-slate-500',
} as const;

// ─────────────────────────────────────────────────
//  Tipos
// ─────────────────────────────────────────────────

type DocInfo = { numero: string; estado: string; tipo: string };
type PeriodoNominaWithDocs = PeriodoNomina & {
  cdps_info?: DocInfo[];
  rps_info?: DocInfo[];
  ops_info?: DocInfo[];
};

export type CreateFormType = {
  tipo_periodo: string;
  anio: number;
  mes: number;
  fecha_inicio: string;
  fecha_fin: string;
  fecha_pago: string;
  fecha_expedicion_documentos: string;
};

export interface PeriodoNominaListaViewProps {
  onBack?: () => void;
  periodos: { results: PeriodoNomina[] } | undefined;
  isLoading: boolean;
  onSelectPeriodo: (p: PeriodoNomina) => void;
  showCreateDialog: boolean;
  setShowCreateDialog: (open: boolean) => void;
  createForm: CreateFormType;
  setCreateForm: React.Dispatch<React.SetStateAction<CreateFormType>>;
  isCreating: boolean;
  onCreatePeriodo: () => void;
  vigenciaAnio: number;
  getEstadoBadge: (estado: string) => React.ReactNode;
  formatCurrency: (value: number) => string;
  formatDate: (date: string) => string;
}

// ─────────────────────────────────────────────────
//  Ciclo de vida del periodo
// ─────────────────────────────────────────────────

const CICLO_VIDA: Array<{ key: string; label: string }> = [
  { key: 'borrador',  label: 'Borrador'  },
  { key: 'calculado', label: 'Calculado' },
  { key: 'aprobado',  label: 'Aprobado'  },
  { key: 'pagado',    label: 'Pagado'    },
  { key: 'cerrado',   label: 'Cerrado'   },
];

/** Barra de progreso del ciclo de vida */
function CicloVidaBarra({ estado }: { estado: string }) {
  const idx = CICLO_VIDA.findIndex(e => e.key === estado);
  if (idx < 0) return null;

  return (
    <div className="flex items-center gap-0 mt-2.5">
      {CICLO_VIDA.map((etapa, i) => {
        const activo = i === idx;
        const pasado = i < idx;
        const ultimo = i === CICLO_VIDA.length - 1;
        return (
          <React.Fragment key={etapa.key}>
            <div className="flex flex-col items-center">
              <div className={cn(
                'transition-all duration-200',
                pasado  ? CICLO.nodePast   :
                activo  ? CICLO.nodeActive :
                          CICLO.nodeFuture,
              )}>
                {pasado && <CheckCircle2 className="w-2.5 h-2.5 text-white" />}
                {activo && <Circle className="w-2 h-2 text-green-500 dark:text-green-400 fill-green-500 dark:fill-green-400" />}
              </div>
              <span className={cn('transition-colors', activo ? CICLO.labelActive : pasado ? CICLO.labelPast : CICLO.labelFuture)}>
                {etapa.label}
              </span>
            </div>
            {!ultimo && (
              <div className={cn('transition-colors', i < idx ? CICLO.connPast : CICLO.connFuture)} />
            )}
          </React.Fragment>
        );
      })}
    </div>
  );
}

// ─────────────────────────────────────────────────
//  Insignias de documentos presupuestales
// ─────────────────────────────────────────────────

function DocBadges({ periodo }: { periodo: PeriodoNominaWithDocs }) {
  const cdps = periodo.cdps_info ?? [];
  const rps  = periodo.rps_info  ?? [];
  const ops  = periodo.ops_info  ?? [];
  if (!cdps.length && !rps.length && !ops.length) return null;
  return (
    <div className="flex flex-wrap gap-1 mt-2">
      {cdps.map((cdp, i) => (
        <Badge key={`cdp-${i}`} variant="outline" className={DOC_BADGE.cdp}>
          CDP {cdp.numero}{cdp.tipo ? ` (${cdp.tipo})` : ''}
        </Badge>
      ))}
      {rps.map((rp, i) => (
        <Badge key={`rp-${i}`} variant="outline" className={DOC_BADGE.rp}>
          RP {rp.numero}{rp.tipo ? ` (${rp.tipo})` : ''}
        </Badge>
      ))}
      {ops.map((op, i) => (
        <Badge key={`op-${i}`} variant="outline" className={DOC_BADGE.op}>
          OP {op.numero}{op.tipo ? ` (${op.tipo})` : ''}
        </Badge>
      ))}
    </div>
  );
}

// ─────────────────────────────────────────────────
//  Tarjeta de periodo
// ─────────────────────────────────────────────────

function PeriodoCard({
  periodo, onClick, getEstadoBadge, formatCurrency, formatDate,
}: {
  periodo: PeriodoNomina;
  onClick: () => void;
  getEstadoBadge: PeriodoNominaListaViewProps['getEstadoBadge'];
  formatCurrency: PeriodoNominaListaViewProps['formatCurrency'];
  formatDate: PeriodoNominaListaViewProps['formatDate'];
}) {
  const p = periodo as PeriodoNominaWithDocs;
  return (
    <Card className={CARD.base} onClick={onClick}>
      <CardContent className="px-4 py-3">

        {/* ── Fila superior: título + badges + fecha ── */}
        <div className="flex items-center justify-between gap-3 min-w-0">
          {/* Izquierda: título y badges de estado */}
          <div className="flex items-center gap-1.5 flex-wrap min-w-0">
            <h3 className={CARD.title}>
              {periodo.mes}/{periodo.anio}
            </h3>
            {getEstadoBadge(periodo.estado)}
            <Badge variant="outline" className={TIPO_BADGE}>
              {periodo.tipo_periodo?.replace(/_/g, ' ')}
            </Badge>
            {periodo.planilla_pago_diferido && !periodo.fecha_pago_planilla && (
              <Badge
                variant="outline"
                className="text-[10px] px-1.5 py-0 bg-amber-50 dark:bg-amber-900/30 text-amber-700 dark:text-amber-300 border-amber-300 dark:border-amber-700/60 flex items-center gap-1"
                title="Planilla PILA pendiente de pago"
              >
                <ShieldAlert className="h-2.5 w-2.5" />
                PILA pendiente
              </Badge>
            )}
            <DocBadges periodo={p} />
          </div>
          {/* Derecha: rango de fechas */}
          <p className={cn(CARD.date, 'shrink-0 hidden sm:block')}>
            {formatDate(periodo.fecha_inicio)} – {formatDate(periodo.fecha_fin)}
          </p>
        </div>

        {/* Fecha en mobile (debajo del título) */}
        <p className={cn(CARD.date, 'mt-0.5 sm:hidden')}>
          {formatDate(periodo.fecha_inicio)} – {formatDate(periodo.fecha_fin)}
        </p>

        {/* ── Ciclo de vida ── */}
        <CicloVidaBarra estado={periodo.estado} />

        {/* ── Stats ── */}
        <div className={cn('grid grid-cols-4 gap-2 mt-2 pt-2', CARD.divider)}>

          <div className="flex items-center gap-1.5">
            <Users className={CARD.iconNeutral} />
            <div>
              <p className={CARD.statLabel}>Empleados</p>
              <p className={CARD.statValue}>{periodo.total_empleados ?? 0}</p>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <TrendingUp className={CARD.iconGreen} />
            <div>
              <p className={CARD.statLabel}>Devengado</p>
              <p className={CARD.statGreen}>{formatCurrency(periodo.total_devengados ?? 0)}</p>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <TrendingDown className={CARD.iconRed} />
            <div>
              <p className={CARD.statLabel}>Deducciones</p>
              <p className={CARD.statRed}>{formatCurrency(periodo.total_deducciones ?? 0)}</p>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <Wallet className={CARD.iconAmber} />
            <div>
              <p className={CARD.statLabel}>Neto a Pagar</p>
              <p className={CARD.statAmber}>{formatCurrency(periodo.total_neto_pagar ?? 0)}</p>
            </div>
          </div>

        </div>
      </CardContent>
    </Card>
  );
}

// ─────────────────────────────────────────────────
//  Panel informativo sobre apropiaciones
// ─────────────────────────────────────────────────

function PanelInfoApropiaciones() {
  return (
    <div className="rounded-md border border-blue-200 bg-blue-50 p-3 space-y-1.5">
      <p className="text-xs font-semibold text-blue-800 flex items-center gap-1">
        <Info className="h-3.5 w-3.5" />
        Documentos presupuestales generados automáticamente
      </p>
      <div className="space-y-1 text-xs text-blue-700">
        <p>
          <strong>Al calcular:</strong> CDP (ELABORADO) + RP (BORRADOR) — reserva la
          apropiación sin impacto definitivo. Se crean <em>hasta 2 pares</em> por centro de costo:
        </p>
        <ul className="ml-4 list-disc space-y-0.5">
          <li><strong>TP1 – Servicios Personales:</strong> salarios, horas extras, auxilio transporte, cesantías, primas, vacaciones.</li>
          <li><strong>TP2 – Contribuciones PILA:</strong> salud + pensión + ARL patronal, SENA, ICBF, Caja de Compensación, ESAP.</li>
        </ul>
        <p>
          <strong>Al aprobar:</strong> CDP → CERTIFICADO y RP → EXPEDIDO (afecta saldos de apropiación).
          Se generan OP (causada) + PP + Comprobante de Egreso + Comprobante PILA.
        </p>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────
//  Vista principal
// ─────────────────────────────────────────────────

export function PeriodoNominaListaView({
  periodos, isLoading, onSelectPeriodo, showCreateDialog, setShowCreateDialog,
  createForm, setCreateForm, isCreating, onCreatePeriodo,
  vigenciaAnio, getEstadoBadge, formatCurrency, formatDate,
}: PeriodoNominaListaViewProps) {
  const canCreate = !isCreating && !!createForm.fecha_inicio && !!createForm.fecha_fin;

  return (
    <div className="space-y-6">
      {/* ── Encabezado ── */}
      <div className="flex justify-between items-start gap-4">
        <div>
          <h1 className={PAGE.title}>Periodos de Nómina</h1>
          <p className={PAGE.subtitle}>
            Gestiona los periodos de liquidación · Vigencia {vigenciaAnio}
          </p>
        </div>
        <Button
          onClick={() => setShowCreateDialog(true)}
          style={{ backgroundColor: gespreconTheme.colors.primary[600], color: 'white' }}
          className="shrink-0"
        >
          <Plus className="h-4 w-4 mr-2" />
          Crear Periodo
        </Button>
      </div>

      {/* ── Lista de periodos ── */}
      <div className="grid grid-cols-1 gap-4">
        {isLoading ? (
          <Card className="border-slate-200 dark:border-slate-700 dark:bg-slate-800/60">
            <CardContent className={cn('py-10 text-center', PAGE.loadingText)}>
              <Calendar className="h-10 w-10 mx-auto mb-2 animate-pulse" />
              Cargando periodos…
            </CardContent>
          </Card>
        ) : !periodos?.results?.length ? (
          <Card className="border-dashed border-2 border-slate-300 dark:border-slate-600 dark:bg-slate-800/40">
            <CardContent className="py-12 text-center">
              <Calendar className={PAGE.emptyIcon} />
              <p className={PAGE.emptyTitle}>No hay periodos creados para {vigenciaAnio}</p>
              <p className={PAGE.emptyDesc}>
                Crea el primer periodo para comenzar la liquidación de nómina.
              </p>
              <Button
                onClick={() => setShowCreateDialog(true)}
                style={{ backgroundColor: gespreconTheme.colors.primary[600], color: 'white' }}
              >
                Crear Primer Periodo
              </Button>
            </CardContent>
          </Card>
        ) : (
          periodos.results.map((periodo) => (
            <PeriodoCard
              key={periodo.id}
              periodo={periodo}
              onClick={() => onSelectPeriodo(periodo)}
              getEstadoBadge={getEstadoBadge}
              formatCurrency={formatCurrency}
              formatDate={formatDate}
            />
          ))
        )}
      </div>

      {/* ── Dialog de creación ── */}
      <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
        <DialogContent className="max-w-xl max-h-[92vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Crear Nuevo Periodo de Nómina</DialogTitle>
            <DialogDescription>
              Complete los datos del periodo a liquidar.
              Los documentos presupuestales (CDP y RP) se generarán automáticamente al calcular.
            </DialogDescription>
          </DialogHeader>

          <div className="grid gap-4 py-2">

            {/* Panel informativo de apropiaciones */}
            <PanelInfoApropiaciones />

            {/* Tipo de periodo */}
            <div className="grid gap-1.5">
              <Label>Tipo de Periodo</Label>
              <Select
                value={createForm.tipo_periodo}
                onValueChange={(v) => setCreateForm((f) => ({ ...f, tipo_periodo: v }))}
              >
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="mensual">Mensual</SelectItem>
                  <SelectItem value="primera_quincena">Primera Quincena</SelectItem>
                  <SelectItem value="segunda_quincena">Segunda Quincena</SelectItem>
                  <SelectItem value="liquidacion">Liquidación</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Año y mes */}
            <div className="grid grid-cols-2 gap-4">
              <div className="grid gap-1.5">
                <Label>Año</Label>
                <Input
                  type="number"
                  value={vigenciaAnio}
                  readOnly
                  className="bg-muted cursor-not-allowed opacity-70"
                  title="El año está fijado por la vigencia fiscal seleccionada"
                />
              </div>
              <div className="grid gap-1.5">
                <Label>Mes</Label>
                <Select
                  value={String(createForm.mes)}
                  onValueChange={(v) => setCreateForm((f) => ({ ...f, mes: Number(v) }))}
                >
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
                      'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
                    ].map((m, i) => (
                      <SelectItem key={i + 1} value={String(i + 1)}>{m}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            {/* Fechas del periodo */}
            <div className="grid grid-cols-2 gap-4">
              <div className="grid gap-1.5">
                <Label>
                  Fecha Inicio
                  <span className="text-red-500 ml-0.5">*</span>
                </Label>
                <Input
                  type="date"
                  value={createForm.fecha_inicio}
                  onChange={(e) => setCreateForm((f) => ({ ...f, fecha_inicio: e.target.value }))}
                />
              </div>
              <div className="grid gap-1.5">
                <Label>
                  Fecha Fin
                  <span className="text-red-500 ml-0.5">*</span>
                </Label>
                <Input
                  type="date"
                  value={createForm.fecha_fin}
                  min={createForm.fecha_inicio || undefined}
                  onChange={(e) => setCreateForm((f) => ({ ...f, fecha_fin: e.target.value }))}
                />
              </div>
            </div>

            {/* Fecha de pago */}
            <div className="grid gap-1.5">
              <Label>
                Fecha de Pago
                <span className="text-muted-foreground text-xs ml-1">(opcional)</span>
              </Label>
              <Input
                type="date"
                value={createForm.fecha_pago}
                min={createForm.fecha_inicio || undefined}
                onChange={(e) => setCreateForm((f) => ({ ...f, fecha_pago: e.target.value }))}
              />
            </div>

            {/* Fecha de expedición de documentos */}
            <div className="grid gap-1.5">
              <Label>
                Fecha de Expedición de Documentos (CDP / RP)
                <span className="text-muted-foreground text-xs font-normal ml-1">(opcional)</span>
              </Label>
              <Input
                type="date"
                value={createForm.fecha_expedicion_documentos}
                onChange={(e) =>
                  setCreateForm((f) => ({ ...f, fecha_expedicion_documentos: e.target.value }))
                }
              />
              <p className="text-xs text-muted-foreground flex items-start gap-1">
                <Info className="h-3 w-3 mt-0.5 shrink-0" />
                <span>
                  Se aplicará al CDP y RP al calcular la nómina.
                  Si se omite, el sistema usará la fecha inicio del periodo.
                </span>
              </p>
            </div>


          </div>

          <DialogFooter className="gap-2 sm:gap-0">
            <Button variant="outline" onClick={() => setShowCreateDialog(false)}>
              Cancelar
            </Button>
            <Button
              disabled={!canCreate}
              onClick={() => onCreatePeriodo()}
              style={{ backgroundColor: gespreconTheme.colors.primary[600], color: 'white' }}
            >
              {isCreating ? 'Creando…' : 'Crear Periodo'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
