import React, { useState, useMemo, useId } from 'react';
import { Plus, Trash2, RotateCcw, Calculator, Users, Info, ChevronDown, ChevronUp, Loader2, Percent, Download, AlertCircle, CalendarDays, CalendarRange } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table';
import {
  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,
} from '@/components/ui/tooltip';
import { Switch } from '@/components/ui/switch';
import { Separator } from '@/components/ui/separator';
import { liquidarEmpleado, calcularTotalesConsolidados } from '../services/calculoAportesService';
import {
  calcularPrestacionesEmpleado, calcularTotalesPrestaciones,
  type ParametrosLegales, type DatosEmpleadoPrestaciones, type PrestacionesEmpleado,
} from '../services/calculoPrestacionesService';
import { empleadoService } from '../services/empleadoService';
import { parametrosAnualesService } from '../services/catalogosService';
import type { NivelRiesgoARL } from '../types/aportes.types';
import {
  fmt, parseSalario, formatInput, DeltaBadge,
  CONCEPTOS_LABELS, PRESTACIONES_LABELS, NIVELES_ARL, nextId, FILA_VACIA,
} from './SimuladorHelpers';
import type { EmpleadoFila, Config } from './SimuladorHelpers';

const SimuladorProyeccionPage: React.FC = () => {
  const prefixId = useId();

  const [config, setConfig] = useState<Config>({
    tipoEntidad: 'PUBLICA',
    nivelRiesgoARL: 1,
    modoComparacion: false,
  });

  const [filas, setFilas] = useState<EmpleadoFila[]>([FILA_VACIA()]);
  const [expandidos, setExpandidos] = useState<Set<string>>(new Set());
  const [incrementoPct, setIncrementoPct] = useState('');
  const [vistaAnual, setVistaAnual] = useState(false);

  // ── Empleados activos desde la API ───────────────────────────────────────

  const { data: empleadosAPI, isLoading: cargandoEmpleados, isError: errorEmpleados, refetch: recargarEmpleados } = useQuery({
    queryKey: ['empleados', 'simulador-activos'],
    queryFn: () => empleadoService.listar({ estado: 'activo', page_size: 999 }),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    retry: 1,
  });

  // ── Parámetros anuales vigentes (SMLMV, auxilios, bonificación) ─────────

  const { data: parametrosAPI } = useQuery({
    queryKey: ['parametros-anuales', 'vigentes'],
    queryFn: () => parametrosAnualesService.obtenerVigentes(),
    staleTime: 30 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const parametrosLegales = useMemo<ParametrosLegales | null>(() => {
    if (!parametrosAPI) return null;
    return {
      smlmv: Number(parametrosAPI.smlmv) || 0,
      auxilioTransporte: Number(parametrosAPI.auxilio_transporte) || 0,
      subsidioAlimentacion: Number(parametrosAPI.subsidio_alimentacion) || 0,
      auxilioConectividad: Number(parametrosAPI.auxilio_conectividad_digital) || 0,
      umbralBonificacionServicios: Number(parametrosAPI.umbral_bonificacion_servicios) || 0,
      porcentajeBonificacionBajo: Number(parametrosAPI.porcentaje_bonificacion_bajo) || 0.50,
      porcentajeBonificacionAlto: Number(parametrosAPI.porcentaje_bonificacion_alto) || 0.35,
    };
  }, [parametrosAPI]);

  const totalEmpleadosDisponibles = empleadosAPI?.results?.length ?? 0;

  // ── Calcular resultados ──────────────────────────────────────────────────

  const configLiq = useMemo(() => ({
    esEntidadPublica: config.tipoEntidad === 'PUBLICA',
    nivelRiesgoARL: config.nivelRiesgoARL,
  }), [config.tipoEntidad, config.nivelRiesgoARL]);

  const empleadosProyectados = useMemo(() =>
    filas
      .filter(f => f.nombre.trim() && parseSalario(f.ibcProyectado) > 0)
      .map((f, i) => ({ id: i + 1, ibc: parseSalario(f.ibcProyectado), nivelRiesgoARL: config.nivelRiesgoARL })),
    [filas, config.nivelRiesgoARL],
  );

  const empleadosActuales = useMemo(() =>
    filas
      .filter(f => f.nombre.trim() && parseSalario(f.ibcActual) > 0)
      .map((f, i) => ({ id: i + 1, ibc: parseSalario(f.ibcActual), nivelRiesgoARL: config.nivelRiesgoARL })),
    [filas, config.nivelRiesgoARL],
  );

  const liquidacionesProyectadas = useMemo(() =>
    filas
      .filter(f => parseSalario(f.ibcProyectado) > 0)
      .map((f, idx) => ({
        fila: f,
        liq: liquidarEmpleado({ id: idx + 1, ibc: parseSalario(f.ibcProyectado) }, configLiq),
      })),
    [filas, configLiq],
  );

  const liquidacionesActuales = useMemo(() =>
    config.modoComparacion
      ? filas
          .filter(f => parseSalario(f.ibcActual) > 0)
          .map((f, idx) => ({
            fila: f,
            liq: liquidarEmpleado({ id: idx + 1, ibc: parseSalario(f.ibcActual) }, configLiq),
          }))
      : [],
    [filas, configLiq, config.modoComparacion],
  );

  const totalesProyectados = useMemo(
    () => empleadosProyectados.length > 0 ? calcularTotalesConsolidados(empleadosProyectados, configLiq) : null,
    [empleadosProyectados, configLiq],
  );

  const totalesActuales = useMemo(
    () => config.modoComparacion && empleadosActuales.length > 0
      ? calcularTotalesConsolidados(empleadosActuales, configLiq)
      : null,
    [empleadosActuales, configLiq, config.modoComparacion],
  );

  // ── Prestaciones sociales por empleado ──────────────────────────────────

  /** Map _id → PrestacionesEmpleado para vista expandida y consolidado */
  const prestacionesPorEmpleado = useMemo(() => {
    if (!parametrosLegales) return new Map<string, PrestacionesEmpleado>();
    const mapa = new Map<string, PrestacionesEmpleado>();
    for (const fila of filas) {
      const ibc = parseSalario(fila.ibcProyectado);
      if (ibc <= 0 || !fila.nombre.trim()) continue;
      const datos: DatosEmpleadoPrestaciones = {
        salarioBase: ibc,
        tieneSubsidioTransporte: fila.subsidioTransporte,
        tieneSubsidioAlimentacion: fila.subsidioAlimentacion,
        tieneAuxilioConectividad: fila.auxilioConectividad,
        esSalarioIntegral: fila.esSalarioIntegral,
      };
      mapa.set(fila._id, calcularPrestacionesEmpleado(datos, parametrosLegales));
    }
    return mapa;
  }, [filas, parametrosLegales]);

  const prestacionesPorEmpleadoActual = useMemo(() => {
    if (!parametrosLegales || !config.modoComparacion) return new Map<string, PrestacionesEmpleado>();
    const mapa = new Map<string, PrestacionesEmpleado>();
    for (const fila of filas) {
      const ibc = parseSalario(fila.ibcActual);
      if (ibc <= 0 || !fila.nombre.trim()) continue;
      const datos: DatosEmpleadoPrestaciones = {
        salarioBase: ibc,
        tieneSubsidioTransporte: fila.subsidioTransporte,
        tieneSubsidioAlimentacion: fila.subsidioAlimentacion,
        tieneAuxilioConectividad: fila.auxilioConectividad,
        esSalarioIntegral: fila.esSalarioIntegral,
      };
      mapa.set(fila._id, calcularPrestacionesEmpleado(datos, parametrosLegales));
    }
    return mapa;
  }, [filas, parametrosLegales, config.modoComparacion]);

  /** Consolidado de prestaciones (proyectado) */
  const totalesPrestacionesProy = useMemo(() => {
    if (!parametrosLegales) return null;
    const empleadosValidos = filas
      .filter(f => f.nombre.trim() && parseSalario(f.ibcProyectado) > 0)
      .map(f => ({
        salarioBase: parseSalario(f.ibcProyectado),
        tieneSubsidioTransporte: f.subsidioTransporte,
        tieneSubsidioAlimentacion: f.subsidioAlimentacion,
        tieneAuxilioConectividad: f.auxilioConectividad,
        esSalarioIntegral: f.esSalarioIntegral,
      }));
    return empleadosValidos.length > 0 ? calcularTotalesPrestaciones(empleadosValidos, parametrosLegales) : null;
  }, [filas, parametrosLegales]);

  /** Consolidado de prestaciones (actual — modo comparación) */
  const totalesPrestacionesActual = useMemo(() => {
    if (!parametrosLegales || !config.modoComparacion) return null;
    const empleadosValidos = filas
      .filter(f => f.nombre.trim() && parseSalario(f.ibcActual) > 0)
      .map(f => ({
        salarioBase: parseSalario(f.ibcActual),
        tieneSubsidioTransporte: f.subsidioTransporte,
        tieneSubsidioAlimentacion: f.subsidioAlimentacion,
        tieneAuxilioConectividad: f.auxilioConectividad,
        esSalarioIntegral: f.esSalarioIntegral,
      }));
    return empleadosValidos.length > 0 ? calcularTotalesPrestaciones(empleadosValidos, parametrosLegales) : null;
  }, [filas, parametrosLegales, config.modoComparacion]);

  // ── Manipular filas ─────────────────────────────────────────────────────

  const agregarFila = () => setFilas(prev => [...prev, FILA_VACIA()]);

  const eliminarFila = (id: string) => setFilas(prev => prev.filter(f => f._id !== id));

  const actualizarFila = (id: string, campo: keyof EmpleadoFila, valor: string) => {
    setFilas(prev => prev.map(f => {
      if (f._id !== id) return f;
      if (campo === 'ibcActual' || campo === 'ibcProyectado') {
        return { ...f, [campo]: formatInput(valor) };
      }
      return { ...f, [campo]: valor };
    }));
  };

  const toggleExpandido = (id: string) => {
    setExpandidos(prev => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  };

  const limpiar = () => {
    setFilas([FILA_VACIA()]);
    setExpandidos(new Set());
    setIncrementoPct('');
  };

  const cargarEmpleadosVinculados = () => {
    const lista = empleadosAPI?.results;
    if (!lista?.length) return;

    const nuevas: EmpleadoFila[] = lista.map(emp => ({
      _id: nextId(),
      nombre: emp.nombre_completo,
      cargo: emp.cargo || '',
      ibcActual: formatInput(String(Math.round(Number(emp.salario_base) || 0))),
      ibcProyectado: '',
      empleadoId: emp.id,
      subsidioTransporte: emp.subsidio_transporte ?? true,
      subsidioAlimentacion: emp.subsidio_alimentacion ?? false,
      auxilioConectividad: emp.auxilio_conectividad ?? false,
      esSalarioIntegral: emp.es_salario_integral ?? false,
    }));

    setFilas(nuevas);
    setExpandidos(new Set());
    setConfig(c => ({ ...c, modoComparacion: true }));
  };

  const aplicarIncremento = () => {
    const pct = parseFloat(incrementoPct.replace(',', '.'));
    if (isNaN(pct) || pct <= 0) return;

    setFilas(prev => prev.map(f => {
      const ibcBase = parseSalario(f.ibcActual);
      if (ibcBase <= 0) return f;
      const nuevo = Math.round(ibcBase * (1 + pct / 100));
      return { ...f, ibcProyectado: formatInput(String(nuevo)) };
    }));
  };

  const hayResultados = totalesProyectados !== null;

  // ── Render ──────────────────────────────────────────────────────────────

  return (
    <TooltipProvider>
      <div className="space-y-6">

        {/* Encabezado */}
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-bold text-nomin-accent-copper dark:dark:text-nomin-accent-copper flex items-center gap-2">
              <Calculator className="h-8 w-8" />
              Simulador de Proyección de Nómina
            </h1>
            <p className="text-gray-500 mt-1 text-sm">
              Proyecte el impacto en costos PILA y prestaciones sociales antes de aplicar incrementos salariales.
              Los resultados son ilustrativos — no se guardan en la base de datos.
            </p>
          </div>
          <div className="flex items-center gap-2">
            {/* Toggle mensual / anual */}
            <div className="flex rounded-md border overflow-hidden">
              <button
                onClick={() => setVistaAnual(false)}
                className={`px-3 py-1.5 text-xs font-medium transition-colors flex items-center gap-1 ${
                  !vistaAnual
                    ? 'bg-nomin-accent-copper text-white'
                    : 'bg-white dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-50'
                }`}
              >
                <CalendarDays className="h-3.5 w-3.5" />
                Mensual
              </button>
              <button
                onClick={() => setVistaAnual(true)}
                className={`px-3 py-1.5 text-xs font-medium transition-colors flex items-center gap-1 ${
                  vistaAnual
                    ? 'bg-nomin-accent-copper text-white'
                    : 'bg-white dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-50'
                }`}
              >
                <CalendarRange className="h-3.5 w-3.5" />
                Anual
              </button>
            </div>
            <Button variant="outline" size="sm" onClick={limpiar} className="flex items-center gap-1.5">
              <RotateCcw className="h-4 w-4" />
              Limpiar
            </Button>
          </div>
        </div>

        {/* Configuración */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Configuración</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap items-end gap-6">

              {/* Tipo entidad */}
              <div className="grid gap-1.5">
                <Label htmlFor={`${prefixId}-tipo`}>Tipo de Entidad</Label>
                <div className="flex rounded-md border overflow-hidden">
                  {(['PUBLICA', 'PRIVADA'] as const).map(t => (
                    <button
                      key={t}
                      onClick={() => setConfig(c => ({ ...c, tipoEntidad: t }))}
                      className={`px-4 py-1.5 text-sm font-medium transition-colors ${
                        config.tipoEntidad === t
                          ? 'bg-nomin-accent-copper text-white'
                          : 'bg-white dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-50'
                      }`}
                    >
                      {t === 'PUBLICA' ? 'Pública' : 'Privada'}
                    </button>
                  ))}
                </div>
              </div>

              {/* Nivel ARL */}
              <div className="grid gap-1.5">
                <Label htmlFor={`${prefixId}-arl`}>Nivel de Riesgo ARL</Label>
                <Select
                  value={String(config.nivelRiesgoARL)}
                  onValueChange={v => setConfig(c => ({ ...c, nivelRiesgoARL: Number(v) as NivelRiesgoARL }))}
                >
                  <SelectTrigger className="w-52" id={`${prefixId}-arl`}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {NIVELES_ARL.map(n => (
                      <SelectItem key={n.value} value={String(n.value)}>{n.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {/* Modo comparación */}
              <div className="flex items-center gap-2 pb-1">
                <Switch
                  id={`${prefixId}-comp`}
                  checked={config.modoComparacion}
                  onCheckedChange={v => setConfig(c => ({ ...c, modoComparacion: v }))}
                />
                <Label htmlFor={`${prefixId}-comp`} className="cursor-pointer">
                  Modo comparación (actual vs proyectado)
                </Label>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Info className="h-4 w-4 text-gray-400 cursor-help" />
                  </TooltipTrigger>
                  <TooltipContent className="max-w-xs">
                    Ingresa el salario actual y el proyectado para ver la diferencia en costos.
                  </TooltipContent>
                </Tooltip>
              </div>

            </div>

            {/* Nota entidad pública */}
            {config.tipoEntidad === 'PUBLICA' && (
              <p className="text-xs text-nomin-accent-copper mt-3 bg-nomin-accent-copper/10 dark:bg-nomin-accent-copper/10 rounded px-3 py-1.5">
                Entidad pública: aplica SENA 0.5% + ICBF 3% + ESAP 0.5% + Min. Educación 1%
              </p>
            )}
            {config.tipoEntidad === 'PRIVADA' && (
              <p className="text-xs text-gray-500 mt-3 bg-gray-50 dark:bg-gray-900 rounded px-3 py-1.5">
                Entidad privada: SENA 2% + ICBF 3% (sin ESAP ni Min. Educación)
              </p>
            )}
          </CardContent>
        </Card>

        {/* Tabla de empleados */}
        <Card>
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-base flex items-center gap-2">
                  <Users className="h-4 w-4" /> Empleados
                </CardTitle>
                <CardDescription>
                  Cargue la planta activa o agregue empleados manualmente para proyectar costos.
                </CardDescription>
              </div>
              <div className="flex items-center gap-2">
                {errorEmpleados ? (
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => recargarEmpleados()}
                        className="flex items-center gap-1.5 border-red-300 text-red-600 hover:bg-red-50"
                      >
                        <AlertCircle className="h-4 w-4" />
                        Reintentar
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>
                      No se pudo cargar la planta. Verifique que el servidor esté activo.
                    </TooltipContent>
                  </Tooltip>
                ) : (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={cargarEmpleadosVinculados}
                    disabled={cargandoEmpleados || totalEmpleadosDisponibles === 0}
                    className="flex items-center gap-1.5"
                  >
                    {cargandoEmpleados
                      ? <Loader2 className="h-4 w-4 animate-spin" />
                      : <Download className="h-4 w-4" />
                    }
                    {cargandoEmpleados ? 'Cargando...' : 'Cargar planta'}
                    {totalEmpleadosDisponibles > 0 && (
                      <Badge variant="secondary" className="ml-1 text-xs">{totalEmpleadosDisponibles}</Badge>
                    )}
                  </Button>
                )}
                <Button size="sm" onClick={agregarFila} className="flex items-center gap-1.5 bg-nomin-accent-copper hover:bg-blue-700 text-white">
                  <Plus className="h-4 w-4" />
                  Agregar manual
                </Button>
              </div>
            </div>

            {/* Barra de incremento porcentual */}
            {config.modoComparacion && filas.some(f => parseSalario(f.ibcActual) > 0) && (
              <div className="mt-3 flex items-center gap-2 bg-gray-50 dark:bg-gray-900 rounded-md px-3 py-2">
                <Percent className="h-4 w-4 text-gray-400" />
                <span className="text-xs text-gray-500 whitespace-nowrap">Incremento masivo:</span>
                <Input
                  type="text"
                  placeholder="Ej: 5.5"
                  value={incrementoPct}
                  onChange={e => setIncrementoPct(e.target.value)}
                  className="h-7 text-sm w-20"
                  onKeyDown={e => e.key === 'Enter' && aplicarIncremento()}
                />
                <span className="text-xs text-gray-400">%</span>
                <Button size="sm" variant="secondary" onClick={aplicarIncremento} className="h-7 text-xs">
                  Aplicar
                </Button>
                <span className="text-[10px] text-gray-400 ml-2">
                  Calcula IBC Proyectado = IBC Actual × (1 + %)
                </span>
              </div>
            )}
          </CardHeader>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="pl-6">Empleado / Cargo</TableHead>
                  {config.modoComparacion && <TableHead className="text-right">IBC Actual</TableHead>}
                  <TableHead className="text-right">
                    {config.modoComparacion ? 'IBC Proyectado' : 'IBC / Salario'}
                  </TableHead>
                  <TableHead className="text-right">Costo empleador</TableHead>
                  {config.modoComparacion && <TableHead className="text-right">Diferencia</TableHead>}
                  <TableHead className="w-20"></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filas.map((fila) => {
                  const ibcP = parseSalario(fila.ibcProyectado);
                  const ibcA = parseSalario(fila.ibcActual);
                  const liqP = ibcP > 0 ? liquidarEmpleado({ id: 0, ibc: ibcP }, configLiq) : null;
                  const liqA = config.modoComparacion && ibcA > 0
                    ? liquidarEmpleado({ id: 0, ibc: ibcA }, configLiq)
                    : null;
                  const costoA = liqA?.totalEmpleador ?? 0;
                  const costoP = liqP?.totalEmpleador ?? 0;
                  const isExpandido = expandidos.has(fila._id);

                  return (
                    <React.Fragment key={fila._id}>
                      <TableRow className="group">
                        {/* Nombre / Cargo */}
                        <TableCell className="pl-6">
                          {fila.empleadoId !== null ? (
                            <div className="flex flex-col">
                              <span className="text-sm font-medium truncate max-w-[200px]">{fila.nombre}</span>
                              {fila.cargo && (
                                <span className="text-[11px] text-gray-400 truncate max-w-[200px]">{fila.cargo}</span>
                              )}
                            </div>
                          ) : (
                            <Input
                              placeholder="Nombre del empleado"
                              value={fila.nombre}
                              onChange={e => actualizarFila(fila._id, 'nombre', e.target.value)}
                              className="h-8 text-sm w-48"
                            />
                          )}
                        </TableCell>

                        {/* IBC Actual (solo modo comparación) */}
                        {config.modoComparacion && (
                          <TableCell className="text-right">
                            {fila.empleadoId !== null ? (
                              <span className="text-sm tabular-nums text-gray-700 dark:text-gray-300">
                                {fila.ibcActual ? `$ ${fila.ibcActual}` : '—'}
                              </span>
                            ) : (
                              <Input
                                placeholder="$ Actual"
                                value={fila.ibcActual}
                                onChange={e => actualizarFila(fila._id, 'ibcActual', e.target.value)}
                                className="h-8 text-sm text-right w-36 ml-auto"
                              />
                            )}
                          </TableCell>
                        )}

                        {/* IBC Proyectado */}
                        <TableCell className="text-right">
                          <Input
                            placeholder={config.modoComparacion ? '$ Proyectado' : '$ Salario / IBC'}
                            value={fila.ibcProyectado}
                            onChange={e => actualizarFila(fila._id, 'ibcProyectado', e.target.value)}
                            className="h-8 text-sm text-right w-36 ml-auto"
                          />
                        </TableCell>

                        {/* Costo empleador proyectado */}
                        <TableCell className="text-right font-medium tabular-nums">
                          {costoP > 0 ? (
                            <button
                              onClick={() => toggleExpandido(fila._id)}
                              className="flex items-center gap-1 ml-auto text-nomin-accent-copper hover:text-blue-800"
                            >
                              <span>{fmt(costoP)}</span>
                              {isExpandido ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                            </button>
                          ) : (
                            <span className="text-gray-300">—</span>
                          )}
                        </TableCell>

                        {/* Delta */}
                        {config.modoComparacion && (
                          <TableCell className="text-right">
                            {costoP > 0 && costoA > 0
                              ? <DeltaBadge actual={costoA} proyectado={costoP} />
                              : <span className="text-gray-300 text-xs">—</span>
                            }
                          </TableCell>
                        )}

                        {/* Eliminar */}
                        <TableCell>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-7 w-7 opacity-0 group-hover:opacity-100 text-red-400 hover:text-red-600 hover:bg-red-50"
                            onClick={() => eliminarFila(fila._id)}
                            disabled={filas.length === 1}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </TableCell>
                      </TableRow>

                      {/* Fila expandida — desglose por concepto */}
                      {isExpandido && liqP && (() => {
                        const prestEmp = prestacionesPorEmpleado.get(fila._id);
                        return (
                        <TableRow className="bg-nomin-accent-copper/10/40 dark:bg-nomin-accent-copper/10/20">
                          <TableCell colSpan={config.modoComparacion ? 6 : 5} className="py-3 px-6">
                            <div className="grid grid-cols-2 gap-x-8 gap-y-1 text-xs">
                              {/* Seguridad Social */}
                              <div className="col-span-2 font-semibold text-gray-500 mb-1 uppercase tracking-wide text-[10px]">
                                Aportes PILA {vistaAnual ? '(Anual)' : '(Mensual)'}
                              </div>
                              <div className="flex justify-between">
                                <span className="text-gray-600">Salud empleador (8.5%)</span>
                                <span className="font-mono">{fmt(vistaAnual ? liqP.salud.valorEmpleador * 12 : liqP.salud.valorEmpleador)}</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-gray-600">Salud empleado (4%)</span>
                                <span className="font-mono text-orange-600">−{fmt(vistaAnual ? liqP.salud.valorEmpleado * 12 : liqP.salud.valorEmpleado)}</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-gray-600">Pensión empleador (12%)</span>
                                <span className="font-mono">{fmt(vistaAnual ? liqP.pension.valorEmpleador * 12 : liqP.pension.valorEmpleador)}</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-gray-600">Pensión empleado (4%)</span>
                                <span className="font-mono text-orange-600">−{fmt(vistaAnual ? liqP.pension.valorEmpleado * 12 : liqP.pension.valorEmpleado)}</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-gray-600">ARL</span>
                                <span className="font-mono">{fmt(vistaAnual ? liqP.arl * 12 : liqP.arl)}</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-gray-600">Caja Compensación (4%)</span>
                                <span className="font-mono">{fmt(vistaAnual ? liqP.ccf * 12 : liqP.ccf)}</span>
                              </div>

                              {/* Parafiscales */}
                              <div className="col-span-2 font-semibold text-gray-500 mt-2 mb-1 uppercase tracking-wide text-[10px]">
                                Parafiscales
                              </div>
                              <div className="flex justify-between">
                                <span className="text-gray-600">SENA</span>
                                <span className="font-mono">{fmt(vistaAnual ? liqP.parafiscales.sena * 12 : liqP.parafiscales.sena)}</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-gray-600">ICBF</span>
                                <span className="font-mono">{fmt(vistaAnual ? liqP.parafiscales.icbf * 12 : liqP.parafiscales.icbf)}</span>
                              </div>
                              {liqP.parafiscales.esap !== undefined && (
                                <div className="flex justify-between">
                                  <span className="text-gray-600">ESAP</span>
                                  <span className="font-mono">{fmt(vistaAnual ? liqP.parafiscales.esap * 12 : liqP.parafiscales.esap)}</span>
                                </div>
                              )}
                              {liqP.parafiscales.minedu !== undefined && (
                                <div className="flex justify-between">
                                  <span className="text-gray-600">Min. Educación</span>
                                  <span className="font-mono">{fmt(vistaAnual ? liqP.parafiscales.minedu * 12 : liqP.parafiscales.minedu)}</span>
                                </div>
                              )}

                              {/* Subtotal PILA */}
                              <div className="col-span-2 mt-2 pt-2 border-t border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40 flex justify-between font-semibold text-sm">
                                <span>Subtotal costo PILA {vistaAnual ? '(anual)' : '(mensual)'}</span>
                                <span className="font-mono">{fmt(vistaAnual ? liqP.totalEmpleador * 12 : liqP.totalEmpleador)}</span>
                              </div>

                              {/* PRESTACIONES SOCIALES */}
                              {prestEmp && !fila.esSalarioIntegral && (
                                <>
                                  <div className="col-span-2 font-semibold text-gray-500 mt-3 mb-1 uppercase tracking-wide text-[10px]">
                                    Prestaciones Sociales {vistaAnual ? '(Anual)' : '(Provisión Mensual)'}
                                    {prestEmp.doceavas.esNivelAlto
                                      ? <Badge variant="outline" className="ml-2 text-[9px] py-0">Bonif. 35%</Badge>
                                      : <Badge variant="outline" className="ml-2 text-[9px] py-0">Bonif. 50%</Badge>
                                    }
                                  </div>
                                  {Object.entries(PRESTACIONES_LABELS).map(([key, label]) => {
                                    const val = prestEmp[key as keyof PrestacionesEmpleado] as number;
                                    const displayed = vistaAnual ? val : Math.round(val / 12);
                                    return (
                                      <div key={key} className="flex justify-between">
                                        <span className="text-gray-600">{label}</span>
                                        <span className="font-mono">{fmt(displayed)}</span>
                                      </div>
                                    );
                                  })}
                                  <div className="col-span-2 mt-1 pt-1 border-t border-dashed border-gray-300 flex justify-between font-semibold text-sm">
                                    <span>Subtotal prestaciones {vistaAnual ? '(anual)' : '(mensual)'}</span>
                                    <span className="font-mono">{fmt(vistaAnual ? prestEmp.totalAnual : prestEmp.provisionMensual)}</span>
                                  </div>
                                </>
                              )}

                              {/* Gran total empleado */}
                              <div className="col-span-2 mt-2 pt-2 border-t-2 border-nomin-accent-copper/50 flex justify-between font-bold text-sm">
                                <span>Costo total empleador {vistaAnual ? '(anual)' : '(mensual)'}</span>
                                <span className="text-nomina-text dark:dark:text-nomin-accent-copper font-mono">
                                  {fmt(
                                    (vistaAnual ? liqP.totalEmpleador * 12 : liqP.totalEmpleador) +
                                    (prestEmp ? (vistaAnual ? prestEmp.totalAnual : prestEmp.provisionMensual) : 0)
                                  )}
                                </span>
                              </div>
                              <div className="col-span-2 flex justify-between text-gray-500">
                                <span>Deducciones empleado (Salud + Pensión)</span>
                                <span className="font-mono text-orange-600">−{fmt(vistaAnual ? liqP.totalEmpleado * 12 : liqP.totalEmpleado)}</span>
                              </div>
                            </div>
                          </TableCell>
                        </TableRow>
                        );
                      })()}
                    </React.Fragment>
                  );
                })}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        {/* ═══ CARDS DE RESUMEN ═══ */}
        {hayResultados && totalesProyectados && (
          <div className="space-y-6">

            {/* ─── Card 1: Resumen Consolidado PILA ─── */}
            <Card className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40">
              <CardHeader className="pb-3">
                <CardTitle className="text-base text-nomina-text dark:dark:text-nomin-accent-copper">
                  Resumen Consolidado PILA {vistaAnual ? '(Anual)' : '(Mensual)'}
                </CardTitle>
                <CardDescription>
                  {empleadosProyectados.length} empleado(s) · Algoritmo estándar PILA (ASOPAGOS / SOI)
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Concepto</TableHead>
                      {config.modoComparacion && totalesActuales && (
                        <TableHead className="text-right">Actual</TableHead>
                      )}
                      <TableHead className="text-right">
                        {config.modoComparacion ? 'Proyectado' : 'Total'}
                      </TableHead>
                      {config.modoComparacion && totalesActuales && (
                        <TableHead className="text-right">Diferencia</TableHead>
                      )}
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {Object.entries(CONCEPTOS_LABELS)
                      .filter(([k]) => {
                        if (k === 'esap' || k === 'minedu') return config.tipoEntidad === 'PUBLICA';
                        return true;
                      })
                      .map(([key, label]) => {
                        const rawP = (totalesProyectados[key as keyof typeof totalesProyectados] ?? 0) as number;
                        const rawA = (totalesActuales?.[key as keyof typeof totalesActuales] ?? 0) as number;
                        const valP = vistaAnual ? rawP * 12 : rawP;
                        const valA = vistaAnual ? rawA * 12 : rawA;
                        return (
                          <TableRow key={key}>
                            <TableCell className="text-sm">{label}</TableCell>
                            {config.modoComparacion && totalesActuales && (
                              <TableCell className="text-right tabular-nums text-sm">{fmt(valA)}</TableCell>
                            )}
                            <TableCell className="text-right tabular-nums font-medium text-sm">{fmt(valP)}</TableCell>
                            {config.modoComparacion && totalesActuales && (
                              <TableCell className="text-right">
                                <DeltaBadge actual={valA} proyectado={valP} />
                              </TableCell>
                            )}
                          </TableRow>
                        );
                      })}
                  </TableBody>
                </Table>

                <Separator className="my-4" />

                <div className="flex items-center justify-between px-1">
                  {config.modoComparacion && totalesActuales ? (
                    <div className="flex items-center gap-8 w-full justify-end">
                      <div className="text-right">
                        <p className="text-xs text-gray-500 mb-0.5">Actual {vistaAnual ? '(anual)' : '(mensual)'}</p>
                        <p className="text-xl font-bold tabular-nums">{fmt(vistaAnual ? totalesActuales.total * 12 : totalesActuales.total)}</p>
                      </div>
                      <div className="text-right">
                        <p className="text-xs text-gray-500 mb-0.5">Proyectado {vistaAnual ? '(anual)' : '(mensual)'}</p>
                        <p className="text-xl font-bold tabular-nums text-nomina-text dark:dark:text-nomin-accent-copper">
                          {fmt(vistaAnual ? totalesProyectados.total * 12 : totalesProyectados.total)}
                        </p>
                      </div>
                      <div className="text-right pl-4 border-l">
                        <p className="text-xs text-gray-500 mb-0.5">Incremento</p>
                        <DeltaBadge
                          actual={vistaAnual ? totalesActuales.total * 12 : totalesActuales.total}
                          proyectado={vistaAnual ? totalesProyectados.total * 12 : totalesProyectados.total}
                        />
                      </div>
                    </div>
                  ) : (
                    <div className="flex items-center justify-between w-full">
                      <p className="text-xs text-gray-500">
                        Redondeo estándar PILA: ceil(IBC × tasa / 100) × 100 por empleado
                      </p>
                      <div className="text-right">
                        <p className="text-xs text-gray-500 mb-0.5">Total Planilla PILA {vistaAnual ? '(anual)' : '(mensual)'}</p>
                        <p className="text-2xl font-bold tabular-nums text-nomina-text dark:dark:text-nomin-accent-copper">
                          {fmt(vistaAnual ? totalesProyectados.total * 12 : totalesProyectados.total)}
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>

            {/* ─── Card 2: Resumen Consolidado Prestaciones ─── */}
            {totalesPrestacionesProy && parametrosLegales && (
              <Card className="border-emerald-300/50 dark:border-emerald-700/40">
                <CardHeader className="pb-3">
                  <CardTitle className="text-base text-emerald-700 dark:text-emerald-400">
                    Resumen Consolidado Prestaciones Sociales {vistaAnual ? '(Anual)' : '(Provisión Mensual)'}
                  </CardTitle>
                  <CardDescription>
                    Decreto Ley 1045/1978 · Doceavas en cascada · SMLMV {fmt(parametrosLegales.smlmv)}
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Concepto</TableHead>
                        {config.modoComparacion && totalesPrestacionesActual && (
                          <TableHead className="text-right">Actual</TableHead>
                        )}
                        <TableHead className="text-right">
                          {config.modoComparacion ? 'Proyectado' : 'Total'}
                        </TableHead>
                        {config.modoComparacion && totalesPrestacionesActual && (
                          <TableHead className="text-right">Diferencia</TableHead>
                        )}
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {Object.entries(PRESTACIONES_LABELS).map(([key, label]) => {
                        const rawP = (totalesPrestacionesProy[key as keyof typeof totalesPrestacionesProy] ?? 0) as number;
                        const rawA = (totalesPrestacionesActual?.[key as keyof typeof totalesPrestacionesActual] ?? 0) as number;
                        const valP = vistaAnual ? rawP : Math.round(rawP / 12);
                        const valA = vistaAnual ? rawA : Math.round(rawA / 12);
                        return (
                          <TableRow key={key}>
                            <TableCell className="text-sm">{label}</TableCell>
                            {config.modoComparacion && totalesPrestacionesActual && (
                              <TableCell className="text-right tabular-nums text-sm">{fmt(valA)}</TableCell>
                            )}
                            <TableCell className="text-right tabular-nums font-medium text-sm">{fmt(valP)}</TableCell>
                            {config.modoComparacion && totalesPrestacionesActual && (
                              <TableCell className="text-right">
                                <DeltaBadge actual={valA} proyectado={valP} />
                              </TableCell>
                            )}
                          </TableRow>
                        );
                      })}
                    </TableBody>
                  </Table>

                  <Separator className="my-4" />

                  <div className="flex items-center justify-between px-1">
                    {config.modoComparacion && totalesPrestacionesActual ? (
                      <div className="flex items-center gap-8 w-full justify-end">
                        <div className="text-right">
                          <p className="text-xs text-gray-500 mb-0.5">Actual {vistaAnual ? '(anual)' : '(mensual)'}</p>
                          <p className="text-xl font-bold tabular-nums">
                            {fmt(vistaAnual ? totalesPrestacionesActual.totalAnual : totalesPrestacionesActual.provisionMensual)}
                          </p>
                        </div>
                        <div className="text-right">
                          <p className="text-xs text-gray-500 mb-0.5">Proyectado {vistaAnual ? '(anual)' : '(mensual)'}</p>
                          <p className="text-xl font-bold tabular-nums text-emerald-700 dark:text-emerald-400">
                            {fmt(vistaAnual ? totalesPrestacionesProy.totalAnual : totalesPrestacionesProy.provisionMensual)}
                          </p>
                        </div>
                        <div className="text-right pl-4 border-l">
                          <p className="text-xs text-gray-500 mb-0.5">Incremento</p>
                          <DeltaBadge
                            actual={vistaAnual ? totalesPrestacionesActual.totalAnual : totalesPrestacionesActual.provisionMensual}
                            proyectado={vistaAnual ? totalesPrestacionesProy.totalAnual : totalesPrestacionesProy.provisionMensual}
                          />
                        </div>
                      </div>
                    ) : (
                      <div className="flex items-center justify-between w-full">
                        <p className="text-xs text-gray-500">
                          Cascada: Bonif. Servicios → Prima Servicios → Prima Vacaciones → Prima Navidad → Cesantías
                        </p>
                        <div className="text-right">
                          <p className="text-xs text-gray-500 mb-0.5">Total Prestaciones {vistaAnual ? '(anual)' : '(mensual)'}</p>
                          <p className="text-2xl font-bold tabular-nums text-emerald-700 dark:text-emerald-400">
                            {fmt(vistaAnual ? totalesPrestacionesProy.totalAnual : totalesPrestacionesProy.provisionMensual)}
                          </p>
                        </div>
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* ─── Card 3: Gran Total Costo Empleador ─── */}
            <Card className="border-2 border-nomin-accent-copper/50 dark:border-nomin-accent-copper/40 bg-gradient-to-r from-nomin-accent-copper/5 to-transparent">
              <CardContent className="py-5">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-semibold text-gray-700 dark:text-gray-200">
                      Costo Total Empleador {vistaAnual ? '(Anual)' : '(Mensual)'}
                    </p>
                    <p className="text-[11px] text-gray-400 mt-0.5">
                      PILA + Prestaciones Sociales · {empleadosProyectados.length} empleado(s)
                    </p>
                  </div>
                  {config.modoComparacion && totalesActuales ? (() => {
                    const pilaActual = vistaAnual ? (totalesActuales?.total ?? 0) * 12 : (totalesActuales?.total ?? 0);
                    const prestActual = totalesPrestacionesActual
                      ? (vistaAnual ? totalesPrestacionesActual.totalAnual : totalesPrestacionesActual.provisionMensual)
                      : 0;
                    const totalActual = pilaActual + prestActual;

                    const pilaProy = vistaAnual ? totalesProyectados.total * 12 : totalesProyectados.total;
                    const prestProy = totalesPrestacionesProy
                      ? (vistaAnual ? totalesPrestacionesProy.totalAnual : totalesPrestacionesProy.provisionMensual)
                      : 0;
                    const totalProy = pilaProy + prestProy;

                    return (
                      <div className="flex items-center gap-8">
                        <div className="text-right">
                          <p className="text-xs text-gray-500 mb-0.5">Actual</p>
                          <p className="text-xl font-bold tabular-nums">{fmt(totalActual)}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-xs text-gray-500 mb-0.5">Proyectado</p>
                          <p className="text-2xl font-extrabold tabular-nums text-nomin-accent-copper">
                            {fmt(totalProy)}
                          </p>
                        </div>
                        <div className="text-right pl-4 border-l">
                          <p className="text-xs text-gray-500 mb-0.5">Incremento</p>
                          <DeltaBadge actual={totalActual} proyectado={totalProy} />
                        </div>
                      </div>
                    );
                  })() : (
                    <div className="text-right">
                      <p className="text-3xl font-extrabold tabular-nums text-nomin-accent-copper">
                        {fmt(
                          (vistaAnual ? totalesProyectados.total * 12 : totalesProyectados.total) +
                          (totalesPrestacionesProy
                            ? (vistaAnual ? totalesPrestacionesProy.totalAnual : totalesPrestacionesProy.provisionMensual)
                            : 0)
                        )}
                      </p>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Nota aclaratoria */}
            <p className="text-[11px] text-gray-400 bg-gray-50 dark:bg-gray-900 rounded px-3 py-2">
              Estos valores son proyecciones calculadas en el navegador. No se almacenan en la base de datos
              ni afectan la nómina vigente. Para liquidar, use el módulo de Periodos de Nómina.
              Las prestaciones aplican Decreto Ley 1045/1978 para entidades públicas colombianas.
            </p>

          </div>
        )}

        {/* Estado vacío */}
        {!hayResultados && (
          <div className="text-center py-10 text-gray-400">
            <Calculator className="h-12 w-12 mx-auto mb-3 opacity-30" />
            <p className="text-sm">Ingrese al menos un empleado con su IBC para ver la proyección</p>
          </div>
        )}

      </div>
    </TooltipProvider>
  );
};

export default SimuladorProyeccionPage;
