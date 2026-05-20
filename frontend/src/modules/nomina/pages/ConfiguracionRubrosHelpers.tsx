import React from 'react';
import {
  Save, CheckCircle, AlertCircle, Users, TrendingUp, Shield, HeartPulse,
  Layers, ArrowRight, FileCheck, FilePlus, RefreshCw, ChevronRight,
  Clock, Briefcase, Grid3X3,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import type { ConfiguracionRubro, RubroOption, GrupoInfo } from './ConfiguracionRubrosTypes';
import { CC_OPTIONS, makeKey } from './ConfiguracionRubrosTypes';

export interface SeccionInfo {
  id: string;
  label: string;
  icon: React.ReactNode;
  accent: string;
  accentBg: string;
  accentText: string;
  accentBorder: string;
  grupos: GrupoInfo[];
}

export const SECCIONES: SeccionInfo[] = [
  {
    id: 'servicios',
    label: 'Servicios Personales',
    icon: <Users className="h-4 w-4" />,
    accent: 'border-blue-500',
    accentBg: 'bg-nomin-accent-copper/10 dark:bg-blue-950/40',
    accentText: 'text-nomin-accent-copper dark:text-nomin-accent-copper',
    accentBorder: 'border-nomin-accent-copper/30 dark:border-blue-800',
    grupos: [
      {
        key: 'SALARIOS',
        label: 'Sueldos y Jornales',
        description: 'Salario base',
        tag: 'Sueldo',
      },
      {
        key: 'AUX_TRANSPORTE',
        label: 'Auxilio de Transporte',
        description: 'Asignación legal de transporte',
        tag: 'Transporte',
      },
      {
        key: 'SUB_ALIMENTACION',
        label: 'Subsidio de Alimentación',
        description: 'Asignación legal de alimentación',
        tag: 'Alimentación',
      },
      {
        key: 'HORAS_EXTRAS',
        label: 'Horas Extras y Recargos',
        description: 'HE diurnas / nocturnas / festivas y recargos dominicales',
      },
    ],
  },
  {
    id: 'prestaciones',
    label: 'Prestaciones Sociales',
    icon: <TrendingUp className="h-4 w-4" />,
    accent: 'border-purple-500',
    accentBg: 'bg-purple-50 dark:bg-purple-950/40',
    accentText: 'text-purple-600 dark:text-purple-400',
    accentBorder: 'border-purple-200 dark:border-purple-800',
    grupos: [
      { key: 'CESANTIAS', label: 'Cesantías', description: 'Provisión mensual', tag: '8.33%' },
      { key: 'INT_CESANTIAS', label: 'Intereses s/ Cesantías', description: 'Provisión mensual', tag: '1% anual' },
      { key: 'PRIMA_SERVICIOS', label: 'Prima de Servicios', description: 'Provisión mensual', tag: '8.33%' },
      { key: 'PRIMA_NAVIDAD', label: 'Prima de Navidad', description: 'Provisión mensual (sector público)', tag: '8.33%' },
      { key: 'PRIMA_VAC', label: 'Prima de Vacaciones', description: 'Prima al disfrutar vacaciones' },
      { key: 'VACACIONES', label: 'Vacaciones', description: 'Provisión mensual', tag: '4.17%' },
      { key: 'BONO_SERVICIOS', label: 'Bonif. por Servicios Prestados', description: 'Decreto 1042/1978 · Provisión mensual', tag: '50%' },
      { key: 'BONO_RECREACION', label: 'Bonif. Especial por Recreación', description: 'Decreto 1045/1978 · Al disfrutar vacaciones', tag: '2 días' },
    ],
  },
  {
    id: 'seg_social',
    label: 'Seguridad Social Patronal',
    icon: <HeartPulse className="h-4 w-4" />,
    accent: 'border-emerald-500',
    accentBg: 'bg-emerald-50 dark:bg-emerald-950/40',
    accentText: 'text-emerald-600 dark:text-emerald-400',
    accentBorder: 'border-emerald-200 dark:border-emerald-800',
    grupos: [
      { key: 'SS_SALUD', label: 'Salud Patronal (EPS)', description: 'Aporte empleador', tag: '8.5%' },
      { key: 'SS_PENSION', label: 'Pensión Patronal (AFP)', description: 'Aporte empleador', tag: '12%' },
      { key: 'SS_ARL', label: 'Riesgos Laborales (ARL)', description: 'Aporte empleador según clase de riesgo' },
    ],
  },
  {
    id: 'parafiscales',
    label: 'Contribuciones Parafiscales',
    icon: <Shield className="h-4 w-4" />,
    accent: 'border-orange-500',
    accentBg: 'bg-orange-50 dark:bg-orange-950/40',
    accentText: 'text-orange-600 dark:text-orange-400',
    accentBorder: 'border-orange-200 dark:border-orange-800',
    grupos: [
      { key: 'PARA_CAJA', label: 'Caja de Compensación', description: 'Aporte empleador', tag: '4%' },
      { key: 'PARA_ICBF', label: 'ICBF', description: 'Aporte empleador', tag: '3%' },
      { key: 'PARA_SENA', label: 'SENA', description: 'Aporte empleador', tag: '0.5%' },
      { key: 'PARA_ESAP', label: 'ESAP', description: 'Escuela Superior de Administración Pública', tag: '0.5%' },
      { key: 'PARA_MEN', label: 'Min. Educación', description: 'Ministerio de Educación Nacional', tag: '1%' },
    ],
  },
];

export const TODOS_LOS_GRUPOS: GrupoInfo[] = SECCIONES.flatMap((s) => s.grupos);

// ─── Barra de progreso ────────────────────────────────────────────────────────

export function ProgressBar({ configured, total }: { configured: number; total: number }) {
  const pct = total > 0 ? Math.round((configured / total) * 100) : 0;
  const allDone = configured === total;
  const barRef = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => {
    if (barRef.current) barRef.current.style.width = `${pct}%`;
  }, [pct]);
  return (
    <div className="flex items-center gap-4">
      <div className="flex-1">
        <div className="flex justify-between items-center mb-1.5">
          <span className="text-xs font-medium text-nomina-text-secondary dark:text-nomina-text-muted">
            {configured} de {total} grupos configurados
          </span>
          <span className={`text-xs font-semibold ${allDone ? 'text-emerald-600 dark:text-emerald-400' : 'text-nomin-accent-copper dark:text-nomin-accent-copper'}`}>
            {pct}%
          </span>
        </div>
        <div className="h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
          <div
            ref={barRef}
            className={`h-full rounded-full transition-all duration-700 ease-out ${allDone
                ? 'bg-gradient-to-r from-emerald-500 to-emerald-400'
                : 'bg-gradient-to-r from-blue-600 to-indigo-500'
              }`}
          />
        </div>
      </div>
      {allDone && (
        <div className="flex items-center gap-1.5 text-emerald-600 dark:text-emerald-400 text-xs font-semibold shrink-0">
          <CheckCircle className="h-4 w-4" />
          Completo
        </div>
      )}
    </div>
  );
}

// ─── Diagrama de flujo ────────────────────────────────────────────────────────

export function FlujoDiagrama() {
  return (
    <div className="flex items-center gap-2 text-xs text-nomina-text-muted dark:text-nomina-text-muted flex-wrap">
      <div className="flex items-center gap-1.5 bg-nomin-accent-copper/10 dark:bg-blue-950/40 border border-nomin-accent-copper/30 dark:border-blue-800 rounded-lg px-3 py-1.5">
        <Users className="h-3.5 w-3.5 text-nomin-accent-copper" />
        <span className="font-medium text-nomin-accent-copper dark:text-blue-300">Calcular Nómina</span>
      </div>
      <ArrowRight className="h-3 w-3 shrink-0" />
      <div className="flex items-center gap-1.5 bg-nomin-accent-bronze/10 dark:bg-indigo-950/40 border border-nomin-accent-bronze/30 dark:border-indigo-800 rounded-lg px-3 py-1.5">
        <Layers className="h-3.5 w-3.5 text-indigo-500" />
        <span className="font-medium text-nomin-accent-bronze dark:text-indigo-300">Rubros configurados</span>
      </div>
      <ArrowRight className="h-3 w-3 shrink-0" />
      <div className="flex items-center gap-1.5 bg-nomin-accent-teal/10 dark:bg-violet-950/40 border border-violet-200 dark:border-violet-800 rounded-lg px-3 py-1.5">
        <FilePlus className="h-3.5 w-3.5 text-violet-500" />
        <span className="font-medium text-nomin-accent-teal dark:text-violet-300">CDP creado</span>
      </div>
      <ArrowRight className="h-3 w-3 shrink-0" />
      <div className="flex items-center gap-1.5 bg-nomin-accent-rose/10 dark:bg-fuchsia-950/40 border border-fuchsia-200 dark:border-fuchsia-800 rounded-lg px-3 py-1.5">
        <FileCheck className="h-3.5 w-3.5 text-fuchsia-500" />
        <span className="font-medium text-nomin-accent-rose dark:text-fuchsia-300">RP creado</span>
      </div>
    </div>
  );
}

// ─── Fila de grupo ────────────────────────────────────────────────────────────

export interface GrupoRowProps {
  grupo: GrupoInfo;
  seccion: SeccionInfo;
  config?: ConfiguracionRubro;
  rubros: RubroOption[];
  valorSeleccionado: string;
  onSeleccionar: (v: string) => void;
  onGuardar: () => void;
  onAutoSave?: (v: string) => void;  // auto-save al seleccionar
  isSaving: boolean;
  isSaved: boolean;
  isError: boolean;
}

export function GrupoRow({
  grupo, seccion, config, rubros, valorSeleccionado,
  onSeleccionar, onGuardar, onAutoSave, isSaving, isSaved, isError,
}: GrupoRowProps) {
  const hasSelection = !!valorSeleccionado;
  const wasChanged = hasSelection && config && String(config.rubro) !== valorSeleccionado;
  const needsSave = !config || wasChanged;
  const rubroActual = rubros.find((r) => config && r.id === config.rubro);

  // Auto-save: al seleccionar un rubro se guarda inmediatamente
  const handleSelect = (v: string) => {
    onSeleccionar(v);
    if (onAutoSave) onAutoSave(v);
  };

  return (
    <div className={`grid grid-cols-1 sm:grid-cols-[1fr_auto] gap-3 items-center py-3 px-4 border-b border-slate-100 dark:border-nomina-border last:border-0 transition-colors ${isSaved ? 'bg-emerald-50/50 dark:bg-emerald-950/10' :
        isError ? 'bg-red-50/50 dark:bg-red-950/10' :
          'hover:bg-slate-50/50 dark:hover:bg-slate-800/20'
      }`}>
      {/* Columna izquierda: info del grupo */}
      <div className="flex items-start gap-3 min-w-0">
        <div className={`mt-0.5 h-2 w-2 rounded-full shrink-0 transition-colors ${isSaving ? 'bg-blue-400 animate-pulse' :
            isSaved ? 'bg-emerald-500' :
              config ? 'bg-emerald-500' : 'bg-amber-400'
          }`} />
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-sm font-semibold text-slate-800 dark:text-nomina-text">{grupo.label}</span>
            {grupo.tag && (
              <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${seccion.accentBg} ${seccion.accentText} border ${seccion.accentBorder}`}>
                {grupo.tag}
              </span>
            )}
          </div>
          <p className="text-[11px] text-muted-foreground mt-0.5">{grupo.description}</p>
          {/* Rubro configurado actualmente */}
          {rubroActual && !wasChanged && (
            <div className="flex items-center gap-1.5 mt-1.5">
              <ChevronRight className="h-3 w-3 text-slate-400 flex-shrink-0" />
              <span className="text-[11px] font-mono text-nomina-text-muted dark:text-nomina-text-muted">{config?.rubro_codigo}</span>
              <span className="text-[11px] text-nomina-text-secondary dark:text-nomina-text-secondary truncate">{config?.rubro_nombre}</span>
            </div>
          )}
        </div>
        {/* Badge estado */}
        {isSaving ? (
          <Badge variant="outline" className="text-[10px] px-2 py-0.5 shrink-0 text-nomin-accent-copper border-blue-300 bg-nomin-accent-copper/10 dark:text-nomin-accent-copper dark:border-blue-800 dark:bg-blue-950/30 animate-pulse">
            <RefreshCw className="h-2.5 w-2.5 mr-1 animate-spin" />
            Guardando
          </Badge>
        ) : isSaved || (config && !wasChanged) ? (
          <Badge className="text-[10px] px-2 py-0.5 shrink-0 border font-medium bg-emerald-100 text-emerald-700 border-emerald-200 dark:bg-emerald-900/50 dark:text-emerald-300 dark:border-emerald-800">
            <CheckCircle className="h-3 w-3 mr-1" />
            OK
          </Badge>
        ) : isError ? (
          <Badge variant="outline" className="text-[10px] px-2 py-0.5 shrink-0 text-red-600 border-red-300 bg-red-50 dark:text-red-400 dark:border-red-800 dark:bg-red-950/30">
            <AlertCircle className="h-2.5 w-2.5 mr-1" />
            Error
          </Badge>
        ) : (
          <Badge variant="outline" className="text-[10px] px-2 py-0.5 shrink-0 text-amber-600 border-amber-300 bg-amber-50 dark:text-amber-400 dark:border-amber-800 dark:bg-amber-950/30">
            <Clock className="h-2.5 w-2.5 mr-1" />
            {wasChanged ? 'Sin guardar' : 'Pendiente'}
          </Badge>
        )}
      </div>

      {/* Columna derecha: selector + botón de respaldo */}
      <div className="flex items-center gap-2">
        <Select value={valorSeleccionado} onValueChange={handleSelect} disabled={isSaving}>
          <SelectTrigger className={`h-8 text-xs w-[260px] transition-colors ${isSaving ? 'opacity-60' :
              wasChanged ? 'border-amber-400 ring-1 ring-amber-300' : ''
            }`}>
            <SelectValue placeholder="— Seleccione rubro —" />
          </SelectTrigger>
          <SelectContent className="max-h-64">
            {rubros.map((r) => (
              <SelectItem key={r.id} value={String(r.id)} className="text-xs">
                <span className="font-mono text-nomina-text-muted mr-1">{r.codigo_completo}</span>
                {' — '}
                <span className="text-slate-700 dark:text-nomina-text-secondary">{r.nombre}</span>
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {/* Botón de respaldo: visible solo si el auto-save falló o si hay cambio sin guardar */}
        {(needsSave || isError) && !isSaving && hasSelection && (
          <Button
            size="sm"
            variant="default"
            onClick={onGuardar}
            className="h-8 text-xs gap-1.5 shrink-0 bg-nomin-accent-copper hover:bg-blue-700 text-white"
          >
            <Save className="h-3 w-3" />
            {isError ? 'Reintentar' : 'Guardar'}
          </Button>
        )}
      </div>
    </div>
  );
}

// ─── Tarjeta de sección ───────────────────────────────────────────────────────

export interface SeccionCardProps {
  seccion: SeccionInfo;
  configuraciones?: ConfiguracionRubro[];
  rubros: RubroOption[];
  selecciones: Record<string, string>;
  onSeleccionar: (grupo: string, v: string) => void;
  onGuardar: (grupo: string) => void;
  onAutoSave: (grupo: string, v: string) => void;
  savingGroups: Record<string, boolean>;
  savedGroups: Record<string, boolean>;
  errorGroups: Record<string, boolean>;
}

export function SeccionCard({
  seccion, configuraciones, rubros, selecciones,
  onSeleccionar, onGuardar, onAutoSave, savingGroups, savedGroups, errorGroups,
}: SeccionCardProps) {
  // Sección configurada = no hay cambios pendientes y todos tienen config
  const configuredInSection = seccion.grupos.filter(
    (g) => {
      const cfg = configuraciones?.some((c) => c.grupo === g.key);
      const saving = savingGroups[g.key];
      const saved = savedGroups[g.key];
      return cfg || saving || saved;
    }
  ).length;
  const sectionDone = configuredInSection === seccion.grupos.length;

  return (
    <div className={`rounded-xl border border-l-4 ${seccion.accent} border-slate-200 dark:border-nomina-border bg-white dark:bg-nomina-bg-card overflow-hidden shadow-sm`}>
      {/* Cabecera de sección */}
      <div className={`flex items-center justify-between px-4 py-3 ${seccion.accentBg} border-b ${seccion.accentBorder}`}>
        <div className="flex items-center gap-2.5">
          <span className={seccion.accentText}>{seccion.icon}</span>
          <span className={`text-sm font-semibold ${seccion.accentText}`}>{seccion.label}</span>
        </div>
        <div className="flex items-center gap-2">
          {sectionDone && <CheckCircle className={`h-3.5 w-3.5 ${seccion.accentText}`} />}
          <span className={`text-xs font-medium ${seccion.accentText}`}>
            {configuredInSection}/{seccion.grupos.length} configurados
          </span>
        </div>
      </div>

      {/* Filas de grupos */}
      <div>
        {seccion.grupos.map((grupo) => {
          const config = configuraciones?.find((c) => c.grupo === grupo.key);
          const valorActual = selecciones[grupo.key] ?? (config ? String(config.rubro) : '');
          return (
            <GrupoRow
              key={grupo.key}
              grupo={grupo}
              seccion={seccion}
              config={config}
              rubros={rubros}
              valorSeleccionado={valorActual}
              onSeleccionar={(v) => onSeleccionar(grupo.key, v)}
              onGuardar={() => onGuardar(grupo.key)}
              onAutoSave={(v) => onAutoSave(grupo.key, v)}
              isSaving={savingGroups[grupo.key] ?? false}
              isSaved={savedGroups[grupo.key] ?? false}
              isError={errorGroups[grupo.key] ?? false}
            />
          );
        })}
      </div>
    </div>
  );
}

// ─── Grid EICE ───────────────────────────────────────────────────────────────

export interface EICECellProps {
  grupo: GrupoInfo;
  cc: CcValue;
  config?: ConfiguracionRubro;
  rubros: RubroOption[];
  valorSeleccionado: string;
  onSelect: (v: string) => void;
  saving: boolean;
  saved: boolean;
  error: boolean;
}

export function EICECell({
  config, rubros, valorSeleccionado, onSelect, saving, saved, error,
}: EICECellProps) {
  const estado = saving ? 'saving' : saved || (config && !valorSeleccionado) ? 'ok' : error ? 'error' : config ? 'ok' : 'pending';
  return (
    <div className="flex flex-col gap-1 items-stretch">
      <Select value={valorSeleccionado} onValueChange={onSelect} disabled={saving}>
        <SelectTrigger className={`h-7 text-[10px] transition-colors ${saving ? 'opacity-60' : estado === 'error' ? 'border-red-400' : ''
          }`}>
          <SelectValue placeholder="— rubro —" />
        </SelectTrigger>
        <SelectContent className="max-h-64">
          {rubros.map((r) => (
            <SelectItem key={r.id} value={String(r.id)} className="text-xs">
              <span className="font-mono text-nomina-text-muted mr-1">{r.codigo_completo}</span>
              {' — '}<span className="text-slate-700 dark:text-nomina-text-secondary">{r.nombre}</span>
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <div className="flex items-center gap-1 min-h-[14px]">
        {saving && <RefreshCw className="h-2.5 w-2.5 animate-spin text-nomin-accent-copper" />}
        {estado === 'ok' && !saving && <CheckCircle className="h-2.5 w-2.5 text-emerald-500" />}
        {estado === 'error' && <AlertCircle className="h-2.5 w-2.5 text-red-500" />}
        {estado === 'pending' && <Clock className="h-2.5 w-2.5 text-amber-500" />}
        {config && !saving && (
          <span className="text-[9px] font-mono text-slate-400 truncate max-w-[90px]">{config.rubro_codigo}</span>
        )}
      </div>
    </div>
  );
}

export interface EICEGridProps {
  configuraciones: ConfiguracionRubro[];
  rubros: RubroOption[];
  selecciones: Record<string, string>;
  savingGroups: Record<string, boolean>;
  savedGroups: Record<string, boolean>;
  errorGroups: Record<string, boolean>;
  onAutoSave: (grupo: string, cc: string, rubroId: string) => void;
}

export function EICEGrid({
  configuraciones, rubros, selecciones, savingGroups, savedGroups, errorGroups, onAutoSave,
}: EICEGridProps) {
  return (
    <div className="rounded-xl border border-nomin-accent-bronze/30 dark:border-indigo-800 bg-white dark:bg-nomina-bg-card overflow-hidden shadow-sm">
      {/* Cabecera */}
      <div className="flex items-center gap-2.5 px-4 py-3 bg-nomin-accent-bronze/10 dark:bg-indigo-950/40 border-b border-nomin-accent-bronze/30 dark:border-indigo-800">
        <Grid3X3 className="h-4 w-4 text-nomin-accent-bronze dark:text-indigo-400" />
        <span className="text-sm font-semibold text-nomin-accent-bronze dark:text-indigo-300">
          Configuración EICE — Rubros por Centro de Costos
        </span>
        <span className="ml-auto text-xs text-indigo-500">
          Asigne un rubro presupuestal por cada concepto y servicio
        </span>
      </div>
      {/* Tabla */}
      <div className="overflow-x-auto">
        <table className="w-full text-xs border-collapse">
          <thead>
            <tr className="bg-slate-50 dark:bg-slate-800 border-b border-slate-200 dark:border-nomina-border">
              <th className="text-left px-4 py-2 font-semibold text-nomina-text-secondary dark:text-nomina-text-secondary w-48">Concepto de Nómina</th>
              {CC_OPTIONS.map((cc) => (
                <th key={cc.value} className="px-3 py-2 font-semibold text-nomina-text-secondary dark:text-nomina-text-secondary text-center min-w-[180px]">
                  <div className="flex flex-col items-center gap-0.5">
                    <span className="font-mono text-nomin-accent-bronze dark:text-indigo-400">{cc.value}</span>
                    <span className="font-normal text-nomina-text-muted">{cc.label}</span>
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {SECCIONES.map((seccion) => (
              <React.Fragment key={seccion.id}>
                {/* Fila de sección */}
                <tr className={`${seccion.accentBg} border-b ${seccion.accentBorder}`}>
                  <td colSpan={5} className={`px-4 py-1.5 text-[10px] font-bold ${seccion.accentText} uppercase tracking-wider flex items-center gap-1.5`}>
                    {seccion.icon}
                    {seccion.label}
                  </td>
                </tr>
                {/* Filas de grupos */}
                {seccion.grupos.map((grupo, idx) => (
                  <tr
                    key={grupo.key}
                    className={`border-b border-slate-100 dark:border-nomina-border transition-colors hover:bg-slate-50/40 dark:hover:bg-slate-800/20 ${idx % 2 === 0 ? '' : 'bg-slate-50/30 dark:bg-nomina-bg-card/30'
                      }`}
                  >
                    {/* Nombre del grupo */}
                    <td className="px-4 py-2 align-top">
                      <div className="font-medium text-slate-700 dark:text-nomina-text">{grupo.label}</div>
                      {grupo.tag && (
                        <span className={`text-[9px] font-mono ${seccion.accentText} opacity-80`}>{grupo.tag}</span>
                      )}
                    </td>
                    {/* Celdas por CC */}
                    {CC_OPTIONS.map((cc) => {
                      const clave = makeKey(grupo.key, cc.value);
                      const config = configuraciones.find(
                        (c) => c.grupo === grupo.key && c.centro_costos === cc.value
                      );
                      const valorSel = selecciones[clave] ?? (config ? String(config.rubro) : '');
                      return (
                        <td key={cc.value} className="px-3 py-2 align-top">
                          <EICECell
                            grupo={grupo}
                            cc={cc.value}
                            config={config}
                            rubros={rubros}
                            valorSeleccionado={valorSel}
                            onSelect={(v) => onAutoSave(grupo.key, cc.value, v)}
                            saving={savingGroups[clave] ?? false}
                            saved={savedGroups[clave] ?? false}
                            error={errorGroups[clave] ?? false}
                          />
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ─── Componente principal ─────────────────────────────────────────────────────

