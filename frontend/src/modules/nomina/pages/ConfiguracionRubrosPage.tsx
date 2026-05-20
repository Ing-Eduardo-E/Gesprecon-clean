import React, { useState, useEffect, useCallback } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Save, AlertCircle, RefreshCw, Layers, Briefcase } from 'lucide-react';
import { Button } from '@/components/ui/button';
import api from '@/services/api';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import type { ConfiguracionRubro, RubroOption } from './ConfiguracionRubrosTypes';
import { CC_OPTIONS, makeKey } from './ConfiguracionRubrosTypes';
import { SECCIONES, TODOS_LOS_GRUPOS, ProgressBar, FlujoDiagrama, SeccionCard, EICEGrid } from './ConfiguracionRubrosHelpers';

const ConfiguracionRubrosPage: React.FC = () => {
  const { vigenciaActual } = useVigenciaContext();
  const { user } = useAuth();
  const isEICE = user?.empresa?.tipo === 'EICE';
  // CRÍTICO: nunca usar año del sistema. Usar 0 hace el error visible.
  const vigenciaAnio = vigenciaActual?.anio ?? 0;
  const queryClient = useQueryClient();

  const [selecciones, setSelecciones] = useState<Record<string, string>>({});
  const [savingGroups, setSavingGroups] = useState<Record<string, boolean>>({});
  const [savedGroups, setSavedGroups] = useState<Record<string, boolean>>({});
  const [errorGroups, setErrorGroups] = useState<Record<string, boolean>>({});
  const [isSavingAll, setIsSavingAll] = useState(false);

  // ─── Fetch configuraciones ──────────────────────────────────────────────────
  const { data: configuraciones, isLoading: loadingConfig } = useQuery<ConfiguracionRubro[]>({
    queryKey: ['config-rubros-nomina', vigenciaAnio],
    queryFn: async () => {
      const res = await api.get('/nomina/configuracion-rubros/', {
        params: { vigencia: vigenciaAnio, activo: true },
      });
      return Array.isArray(res.data) ? res.data : (res.data.results ?? []);
    },
  });

  useEffect(() => {
    if (!configuraciones) return;
    const inicial: Record<string, string> = {};
    configuraciones.forEach((cfg) => {
      const clave = makeKey(cfg.grupo, cfg.centro_costos);
      inicial[clave] = String(cfg.rubro);
    });
    setSelecciones(inicial);
  }, [configuraciones]);

  // ─── Fetch rubros disponibles ───────────────────────────────────────────────
  const { data: rubros = [], isLoading: loadingRubros } = useQuery<RubroOption[]>({
    queryKey: ['rubros-cuentas-finales', vigenciaAnio],
    queryFn: async () => {
      const res = await api.get('/presupuestal/rubros/cuentas-finales/', {
        params: { vigencia: vigenciaAnio, page_size: 500 },
      });
      return Array.isArray(res.data) ? res.data : (res.data.results ?? []);
    },
  });

  // ─── Guardar un grupo (con estado independiente por grupo) ─────────────────
  const guardarGrupo = useCallback(async (grupo: string, rubroIdStr?: string, cc?: string | null) => {
    const clave = makeKey(grupo, cc);
    const rubroId = Number(rubroIdStr ?? selecciones[clave]);
    if (!rubroId) return;

    setSavingGroups((p) => ({ ...p, [clave]: true }));
    setErrorGroups((p) => ({ ...p, [clave]: false }));
    setSavedGroups((p) => ({ ...p, [clave]: false }));

    try {
      const existente = configuraciones?.find((c) =>
        c.grupo === grupo && c.centro_costos === (cc ?? null)
      );
      const payload: Record<string, unknown> = {
        rubro: rubroId, activo: true,
      };
      if (cc) payload.centro_costos = cc;
      if (existente) {
        // PATCH (partial update): solo enviamos los campos que cambian
        // PUT requeriría vigencia + grupo + todos los campos → 400
        await api.patch(`/nomina/configuracion-rubros/${existente.id}/`, payload);
      } else {
        await api.post('/nomina/configuracion-rubros/', {
          vigencia: vigenciaAnio, grupo, ...payload,
        });
      }
      queryClient.invalidateQueries({ queryKey: ['config-rubros-nomina', vigenciaAnio] });
      setSavedGroups((p) => ({ ...p, [clave]: true }));
      setTimeout(() => setSavedGroups((p) => ({ ...p, [clave]: false })), 3000);
    } catch {
      setErrorGroups((p) => ({ ...p, [clave]: true }));
    } finally {
      setSavingGroups((p) => ({ ...p, [clave]: false }));
    }
  }, [configuraciones, vigenciaAnio, queryClient, selecciones]);

  const handleGuardar = useCallback((grupo: string) => {
    guardarGrupo(grupo);
  }, [guardarGrupo]);

  // Auto-save al seleccionar — PUBLICA
  const handleAutoSave = useCallback((grupo: string, rubroIdStr: string) => {
    setSelecciones((p) => ({ ...p, [grupo]: rubroIdStr }));
    guardarGrupo(grupo, rubroIdStr);
  }, [guardarGrupo]);

  // Auto-save al seleccionar — EICE (incluye cc)
  const handleAutoSaveEICE = useCallback((grupo: string, cc: string, rubroIdStr: string) => {
    const clave = makeKey(grupo, cc);
    setSelecciones((p) => ({ ...p, [clave]: rubroIdStr }));
    guardarGrupo(grupo, rubroIdStr, cc);
  }, [guardarGrupo]);

  // ─── Guardar Todo: guarda todos los ítems con selección sin guardar ─────────
  const handleGuardarTodo = useCallback(async () => {
    if (isEICE) {
      const pendientes: { grupo: string; cc: string; val: string }[] = [];
      TODOS_LOS_GRUPOS.forEach((g) => {
        CC_OPTIONS.forEach((cc) => {
          const clave = makeKey(g.key, cc.value);
          const val = selecciones[clave];
          const cfg = configuraciones?.find((c) => c.grupo === g.key && c.centro_costos === cc.value);
          if (val && (!cfg || String(cfg.rubro) !== val)) {
            pendientes.push({ grupo: g.key, cc: cc.value, val });
          }
        });
      });
      if (pendientes.length === 0) return;
      setIsSavingAll(true);
      await Promise.allSettled(pendientes.map((p) => guardarGrupo(p.grupo, p.val, p.cc)));
      setIsSavingAll(false);
    } else {
      const pendientes = TODOS_LOS_GRUPOS.filter((g) => {
        const val = selecciones[g.key];
        const cfg = configuraciones?.find((c) => c.grupo === g.key);
        return val && (!cfg || String(cfg.rubro) !== val);
      });
      if (pendientes.length === 0) return;
      setIsSavingAll(true);
      await Promise.allSettled(pendientes.map((g) => guardarGrupo(g.key)));
      setIsSavingAll(false);
    }
  }, [selecciones, configuraciones, guardarGrupo, isEICE]);

  // Contadores dinamicos segun tipo de empresa
  const totalItems = isEICE ? TODOS_LOS_GRUPOS.length * CC_OPTIONS.length : TODOS_LOS_GRUPOS.length;
  const configuredCount = isEICE
    ? (configuraciones ?? []).filter((c) => !!c.centro_costos).length
    : TODOS_LOS_GRUPOS.filter((g) => (configuraciones ?? []).some((c) => c.grupo === g.key)).length;

  const pendingCount = isEICE
    ? (() => {
      let cnt = 0;
      TODOS_LOS_GRUPOS.forEach((g) => CC_OPTIONS.forEach((cc) => {
        const clave = makeKey(g.key, cc.value);
        const val = selecciones[clave];
        const cfg = configuraciones?.find((c) => c.grupo === g.key && c.centro_costos === cc.value);
        if (val && (!cfg || String(cfg.rubro) !== val)) cnt++;
      }));
      return cnt;
    })()
    : TODOS_LOS_GRUPOS.filter((g) => {
      const val = selecciones[g.key];
      const cfg = configuraciones?.find((c) => c.grupo === g.key);
      return val && (!cfg || String(cfg.rubro) !== val);
    }).length;

  const isLoading = loadingConfig || loadingRubros;

  return (
    <div className="space-y-6 max-w-6xl">
      {/* ── Encabezado ──────────────────────────────────────────────────────── */}
      <div className="space-y-1">
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-xl flex items-center justify-center bg-gradient-to-br from-blue-600 to-indigo-600 shadow-sm">
            <Layers className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-foreground">Rubros Presupuestales</h1>
            <p className="text-sm text-muted-foreground">
              Configure el rubro que se afecta por cada concepto de nómina · Vigencia {vigenciaAnio}
            </p>
          </div>
        </div>
      </div>

      {/* ── Flujo visual ────────────────────────────────────────────────────── */}
      <div className="rounded-xl border border-slate-200 dark:border-nomina-border bg-slate-50/70 dark:bg-nomina-bg-card/50 p-4 space-y-3">
        <p className="text-xs font-semibold text-nomina-text-muted dark:text-nomina-text-muted uppercase tracking-wider">
          ¿Cómo funciona?
        </p>
        <FlujoDiagrama />
        <p className="text-[11px] text-nomina-text-muted dark:text-nomina-text-muted leading-relaxed">
          Al <strong className="text-slate-700 dark:text-nomina-text-secondary">calcular un período</strong>, el sistema crea automáticamente
          un <strong className="text-slate-700 dark:text-nomina-text-secondary">CDP + RP</strong> en el módulo presupuestal, distribuyendo el
          valor de la nómina entre los rubros aquí configurados. Solo los grupos configurados generan detalle presupuestal.
        </p>
      </div>

      {/* ── Progreso + Guardar Todo ───────────────────────────────────────────── */}
      {!isLoading && (
        <div className="rounded-xl border border-slate-200 dark:border-nomina-border bg-white dark:bg-nomina-bg-card px-5 py-4 flex items-center gap-4">
          <div className="flex-1">
            <ProgressBar configured={configuredCount} total={totalItems} />
          </div>
          {/* Botón Guardar Todo: visible cuando hay selecciones sin persistir */}
          {pendingCount > 0 && (
            <Button
              size="sm"
              onClick={handleGuardarTodo}
              disabled={isSavingAll}
              className="shrink-0 gap-1.5 bg-nomin-accent-copper hover:bg-blue-700 text-white text-xs h-8"
            >
              {isSavingAll ? (
                <RefreshCw className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Save className="h-3.5 w-3.5" />
              )}
              {isSavingAll ? 'Guardando…' : `Guardar ${pendingCount} cambio${pendingCount !== 1 ? 's' : ''}`}
            </Button>
          )}
        </div>
      )}

      {/* ── Secciones / Grid EICE ──────────────────────────────────────────── */}
      {isLoading ? (
        <div className="space-y-4">
          {SECCIONES.map((sec) => (
            <div
              key={sec.id}
              className={`h-40 rounded-xl border-l-4 ${sec.accent} border border-slate-200 dark:border-nomina-border animate-pulse bg-slate-100 dark:bg-slate-800`}
            />
          ))}
        </div>
      ) : isEICE ? (
        <EICEGrid
          configuraciones={configuraciones ?? []}
          rubros={rubros}
          selecciones={selecciones}
          savingGroups={savingGroups}
          savedGroups={savedGroups}
          errorGroups={errorGroups}
          onAutoSave={handleAutoSaveEICE}
        />
      ) : (
        <div className="space-y-4">
          {SECCIONES.map((seccion) => (
            <SeccionCard
              key={seccion.id}
              seccion={seccion}
              configuraciones={configuraciones}
              rubros={rubros}
              selecciones={selecciones}
              onSeleccionar={(grupo, v) => setSelecciones((prev) => ({ ...prev, [grupo]: v }))}
              onGuardar={handleGuardar}
              onAutoSave={handleAutoSave}
              savingGroups={savingGroups}
              savedGroups={savedGroups}
              errorGroups={errorGroups}
            />
          ))}
        </div>
      )}

      {/* ── Aviso sin configuración ──────────────────────────────────────────── */}
      {!isLoading && configuredCount === 0 && (
        <div className="rounded-xl border border-amber-200 dark:border-amber-800/50 bg-amber-50 dark:bg-amber-950/30 px-5 py-4 text-sm text-amber-800 dark:text-amber-300 flex items-start gap-2.5">
          <AlertCircle className="h-4 w-4 mt-0.5 flex-shrink-0 text-amber-500" />
          <span>
            <strong>Sin configuración activa.</strong> Sin al menos un grupo configurado, el sistema no podrá generar
            documentos presupuestales al calcular la nómina.
          </span>
        </div>
      )}

      {/* ── Notas informativas ────────────────────────────────────────────────── */}
      <div className="rounded-xl border border-slate-200 dark:border-nomina-border bg-slate-50 dark:bg-nomina-bg-card/50 px-5 py-4 space-y-2">
        <p className="text-xs font-semibold text-nomina-text-muted dark:text-nomina-text-muted uppercase tracking-wider flex items-center gap-1.5">
          <Briefcase className="h-3.5 w-3.5" />
          {isEICE ? 'Notas para EICE' : 'Notas para sector público'}
        </p>
        {isEICE ? (
          <ul className="space-y-1 text-[11px] text-nomina-text-secondary dark:text-nomina-text-muted list-disc pl-4">
            <li>Cada celda de la grilla define el rubro presupuestal para un <strong>concepto + servicio</strong>.</li>
            <li>Empleados <strong>DIRECTA</strong>: sus costos van 100% al CC asignado en su ficha.</li>
            <li>Empleados <strong>PRORRATEADA</strong> (típicamente administrativos): sus costos se distribuyen según el <strong>Prorrateo de Centro de Costos</strong> configurado en la empresa.</li>
            <li>Las celdas vacías simplemente no generan detalle en CDP/RP para ese servicio.</li>
            <li>Si un grupo no tiene empleados asignados, no se genera ningún detalle presupuestal para ese grupo.</li>
          </ul>
        ) : (
          <ul className="space-y-1 text-[11px] text-nomina-text-secondary dark:text-nomina-text-muted list-disc pl-4">
            <li>Los grupos <strong>no configurados</strong> simplemente no generan detalle en el CDP / RP (el cálculo de nómina no se ve afectado).</li>
            <li>Los porcentajes mostrados son los legales por defecto. Puede ajustarlos en <strong>Configuración → Parámetros Anuales</strong>.</li>
            <li><strong>SENA (0.5%)</strong>, <strong>ESAP (0.5%)</strong> y <strong>Min. Educación (1%)</strong> son tres aportes parafiscales diferentes del sector público, cada uno puede afectar un rubro presupuestal distinto.</li>
            <li>Solo se afectan rubros de tipo <em>cuenta final</em> con disponibilidad en la vigencia seleccionada.</li>
          </ul>
        )}
      </div>
    </div>
  );
};

export default ConfiguracionRubrosPage;
