import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { isAxiosError } from 'axios';
import {
  Calculator,
  ChevronRight,
  ChevronLeft,
  CheckCircle,
  FileText,
  Loader2,
  AlertTriangle,
  List,
  Plus,
  ArrowLeft,
  Play,
  Trash2,
  XCircle,
  Eye,
  RotateCcw,
  Edit2,
  Receipt,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Checkbox } from '@/components/ui/checkbox';
import { Badge } from '@/components/ui/badge';
import { Textarea } from '@/components/ui/textarea';
import { retroactivoService } from '../services/prestacionesService';
import { useParametrosAnualesQuery } from '../hooks/useCatalogosNomina';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';
import { EmpleadoSelector } from '../components/EmpleadoSelector';
import { RetroactivoDetalleModal } from '../components/RetroactivoDetalleModal';
import type {
  SimulacionRetroactivo,
  SimulacionRetroactivoCreateData,
  LiquidarRetroactivoResponse,
  TipoAumento,
  ReajustePrestaciones,
  LiquidarReajusteResponse,
} from '../types';
import type { EmpleadoListItem } from '../types/empleado.types';
import { TIPOS_AUMENTO } from '../types';
import { formatISODate, getTodayISO } from '@/utils/dateUtils';

const STEPS = ['Parámetros', 'Simulación', 'Aprobación', 'Liquidación'] as const;

const NOMBRES_PARAMETROS: Record<string, string> = {
  auxilio_transporte: 'Auxilio de Transporte',
  subsidio_alimentacion: 'Subsidio de Alimentación',
  auxilio_conectividad_digital: 'Auxilio de Conectividad Digital',
  smlmv: 'SMLMV',
};

const formatCurrency = (value: number | undefined | null) =>
  new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value || 0);

type AjusteAuxilio = { activo: boolean; usarMismoPorcentaje: boolean; porcentajeEspecifico: string };

/**
 * Extrae un mensaje legible de un error Axios con respuesta DRF.
 * DRF puede devolver: { detail: '...' }, { field: ['msg'] }, { non_field_errors: ['msg'] }
 */
function extractApiError(err: unknown, fallback = 'Error desconocido'): string {
  if (!isAxiosError(err) || !err.response?.data) {
    return err instanceof Error ? err.message : fallback;
  }
  const data = err.response.data as Record<string, unknown>;
  if (typeof data.detail === 'string') return data.detail;
  if (Array.isArray(data.non_field_errors)) return data.non_field_errors.join(' ');
  // Aplanar errores de campo: { campo: ['msg1'] } → "campo: msg1; ..."
  const partes = Object.entries(data)
    .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : String(v)}`)
    .join(' | ');
  return partes || fallback;
}

const ESTADO_CONFIG: Record<string, { label: string; className: string }> = {
  borrador:   { label: 'Borrador',   className: 'bg-gray-500/20 text-gray-400' },
  simulando:  { label: 'Simulando',  className: 'bg-blue-500/20 text-blue-400' },
  simulado:   { label: 'Simulado',   className: 'bg-blue-500/20 text-blue-300' },
  revision:   { label: 'Revisión',   className: 'bg-yellow-500/20 text-yellow-400' },
  aprobado:   { label: 'Aprobado',   className: 'bg-amber-500/20 text-amber-400' },
  aplicando:  { label: 'Aplicando',  className: 'bg-purple-500/20 text-purple-400' },
  aplicado:   { label: 'Aplicado',   className: 'bg-green-500/20 text-green-400' },
  cancelado:  { label: 'Cancelado',  className: 'bg-red-500/20 text-red-400' },
  error:      { label: 'Error',      className: 'bg-red-700/20 text-red-500' },
};

// Panel de Reajuste de Prestaciones Sociales
// ─────────────────────────────────────────────────────────────────────────────

interface ReajustePrestacionesPanelProps {
  simulacion: SimulacionRetroactivo;
  reajuste: ReajustePrestaciones | null;
  resultado: LiquidarReajusteResponse | null;
  fechaLiquidacion: string;
  onFechaChange: (v: string) => void;
  isCalculando: boolean;
  isLiquidando: boolean;
  onCalcular: () => void;
  onLiquidar: () => void;
  onVolver: () => void;
}

// Etiquetas legibles para tipos de período colectivo
const LABEL_TIPO_PERIODO: Record<string, string> = {
  prima_servicios: 'Prima de Servicios',
  prima_navidad: 'Prima de Navidad',
  cesantias: 'Cesantías',
  intereses_cesantias: 'Intereses sobre Cesantías',
  vacaciones: 'Vacaciones',
};

// Devuelve el campo de reajuste con valor > 0 de una liquidación colectiva
function resumirReajusteColectivo(liq: ReajustePrestacionLiquidacion): string {
  const campos: [string, string][] = [
    ['reajuste_prima_servicios', 'Prima Servicios'],
    ['reajuste_prima_navidad', 'Prima Navidad'],
    ['reajuste_cesantias', 'Cesantías'],
    ['reajuste_intereses_cesantias', 'Int. Cesantías'],
    ['reajuste_vacaciones', 'Vacaciones'],
    ['reajuste_prima_vacaciones', 'Prima Vac.'],
    ['reajuste_bonificacion_recreacion', 'Bon. Recreación'],
    ['reajuste_bonificacion_servicios', 'Bon. Servicios'],
  ];
  return campos
    .filter(([k]) => parseFloat((liq as Record<string, string>)[k] ?? '0') > 0)
    .map(([k, label]) => `${label}: ${formatCurrency(parseFloat((liq as Record<string, string>)[k]))}`)
    .join(' · ') || '—';
}

const ReajustePrestacionesPanel: React.FC<ReajustePrestacionesPanelProps> = ({
  simulacion,
  reajuste,
  resultado,
  fechaLiquidacion,
  onFechaChange,
  isCalculando,
  isLiquidando,
  onCalcular,
  onLiquidar,
  onVolver,
}) => {
  const [expandedEmpleados, setExpandedEmpleados] = useState<Set<number>>(new Set());

  const toggleEmpleado = (id: number) => {
    setExpandedEmpleados(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const yaLiquidado = reajuste?.estado === 'liquidado';
  const puedeCalcular = !yaLiquidado && !isCalculando;
  const puedeLiquidar =
    reajuste?.estado === 'calculado' &&
    (reajuste.total_empleados ?? 0) > 0 &&
    !isLiquidando &&
    !resultado;

  return (
    <div className="space-y-4">
      {/* Encabezado */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold">Reajuste de Prestaciones Sociales</h2>
          <p className="text-sm text-muted-foreground mt-1">
            Retroactivo: <span className="font-medium">{simulacion.nombre}</span>
            {simulacion.numero_decreto && (
              <> — Decreto {simulacion.numero_decreto}</>
            )}
            {simulacion.fecha_vigencia && (
              <> vigente desde {simulacion.fecha_vigencia}</>
            )}
          </p>
        </div>
        <Button variant="outline" onClick={onVolver}>
          <ArrowLeft className="h-4 w-4 mr-2" />
          Volver
        </Button>
      </div>

      {/* Banner informativo */}
      <Card className="border-blue-500/30 bg-blue-50 dark:bg-blue-950/20">
        <CardContent className="pt-4 pb-4">
          <p className="text-sm text-blue-800 dark:text-blue-300">
            <strong>CST Arts. 249 y 253 — DAFP Concepto 241371/2023:</strong> Las prestaciones sociales
            liquidadas con el salario anterior deben reliquidarse con el nuevo salario (último devengado).
            Aplica a: <em>liquidaciones individuales</em> (estado Pagada o En Pago) y <em>períodos
            colectivos</em> (prima de servicios, prima de navidad, cesantías, intereses, vacaciones)
            cuyo período de causación inicie antes o en la fecha de vigencia del aumento.
          </p>
        </CardContent>
      </Card>

      {/* Paso 1: Calcular */}
      {!resultado && (
        <Card>
          <CardHeader>
            <CardTitle>Paso 1 — Calcular Diferencias</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-muted-foreground">
              Se identificarán las prestaciones sociales ya pagadas (liquidaciones individuales
              y períodos colectivos) con el salario anterior y se calculará la diferencia a reconocer.
            </p>
            <Button
              onClick={onCalcular}
              disabled={!puedeCalcular}
              className="bg-blue-600 hover:bg-blue-700 text-white"
            >
              {isCalculando ? (
                <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Calculando...</>
              ) : reajuste ? (
                <><Calculator className="h-4 w-4 mr-2" />Recalcular</>
              ) : (
                <><Calculator className="h-4 w-4 mr-2" />Calcular Reajuste</>
              )}
            </Button>

            {reajuste && (
              <div className="space-y-3 pt-2">
                <div className="flex items-center gap-3">
                  <CheckCircle className="h-5 w-5 text-green-500" />
                  <div>
                    <p className="font-medium">
                      Reajuste calculado: {reajuste.total_empleados} empleado(s) afectado(s)
                    </p>
                    <p className="text-sm text-muted-foreground">
                      Total a reconocer: <strong>{formatCurrency(parseFloat(reajuste.total_reajuste))}</strong>
                    </p>
                  </div>
                  {yaLiquidado && (
                    <span className="ml-auto inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-500/20 text-green-400">
                      Liquidado
                    </span>
                  )}
                </div>

                {/* Tabla de detalle por empleado con expansión */}
                {reajuste.detalle_empleados.length > 0 && (
                  <div className="overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead className="w-8"></TableHead>
                          <TableHead>Empleado</TableHead>
                          <TableHead className="text-right">Sal. Anterior</TableHead>
                          <TableHead className="text-right">Sal. Nuevo</TableHead>
                          <TableHead className="text-right">Prestaciones</TableHead>
                          <TableHead className="text-right">Total Reajuste</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {reajuste.detalle_empleados.map((emp) => {
                          const isExpanded = expandedEmpleados.has(emp.empleado_id);
                          return (
                            <React.Fragment key={emp.empleado_id}>
                              <TableRow
                                className="hover:bg-muted/30 cursor-pointer"
                                onClick={() => toggleEmpleado(emp.empleado_id)}
                              >
                                <TableCell className="text-center text-muted-foreground">
                                  {isExpanded ? <ChevronRight className="h-4 w-4 rotate-90 inline" /> : <ChevronRight className="h-4 w-4 inline" />}
                                </TableCell>
                                <TableCell>
                                  <p className="font-medium text-sm">{emp.empleado_nombre}</p>
                                  <p className="text-xs text-muted-foreground">{emp.empleado_codigo}</p>
                                </TableCell>
                                <TableCell className="text-right text-sm font-mono">
                                  {formatCurrency(parseFloat(emp.salario_anterior))}
                                </TableCell>
                                <TableCell className="text-right text-sm font-mono">
                                  {formatCurrency(parseFloat(emp.salario_nuevo))}
                                </TableCell>
                                <TableCell className="text-right text-sm">
                                  <span className="inline-flex items-center gap-1">
                                    <span>{emp.liquidaciones.length}</span>
                                    <span className="text-xs text-muted-foreground">
                                      ({emp.liquidaciones.filter(l => l.fuente === 'colectivo').length} col. / {emp.liquidaciones.filter(l => l.fuente !== 'colectivo').length} ind.)
                                    </span>
                                  </span>
                                </TableCell>
                                <TableCell className="text-right text-sm font-mono font-semibold text-green-600 dark:text-green-400">
                                  {formatCurrency(parseFloat(emp.reajuste_total_empleado))}
                                </TableCell>
                              </TableRow>

                              {/* Fila expandida con detalle de liquidaciones */}
                              {isExpanded && emp.liquidaciones.length > 0 && (
                                <TableRow>
                                  <TableCell colSpan={6} className="p-0 bg-muted/10">
                                    <div className="px-8 py-3">
                                      <table className="w-full text-xs">
                                        <thead>
                                          <tr className="text-muted-foreground border-b">
                                            <th className="text-left pb-1 pr-3 font-medium">Fuente</th>
                                            <th className="text-left pb-1 pr-3 font-medium">Tipo / Período</th>
                                            <th className="text-left pb-1 pr-3 font-medium">Período causación</th>
                                            <th className="text-left pb-1 font-medium">Detalle reajuste</th>
                                            <th className="text-right pb-1 font-medium">Valor</th>
                                          </tr>
                                        </thead>
                                        <tbody>
                                          {emp.liquidaciones.map((liq, idx) => (
                                            <tr key={idx} className="border-b border-muted/30 last:border-0">
                                              <td className="py-1.5 pr-3">
                                                <span className={`inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium ${
                                                  liq.fuente === 'colectivo'
                                                    ? 'bg-purple-500/20 text-purple-400'
                                                    : 'bg-blue-500/20 text-blue-400'
                                                }`}>
                                                  {liq.fuente === 'colectivo' ? 'Colectivo' : 'Individual'}
                                                </span>
                                              </td>
                                              <td className="py-1.5 pr-3 text-foreground/80">
                                                {liq.fuente === 'colectivo'
                                                  ? (LABEL_TIPO_PERIODO[liq.tipo_periodo ?? ''] ?? liq.tipo)
                                                  : liq.tipo}
                                                {liq.periodo_codigo && (
                                                  <span className="ml-1 text-muted-foreground">({liq.periodo_codigo})</span>
                                                )}
                                              </td>
                                              <td className="py-1.5 pr-3 text-muted-foreground font-mono">
                                                {liq.fecha_inicio} → {liq.fecha_fin}
                                              </td>
                                              <td className="py-1.5 text-muted-foreground">
                                                {resumirReajusteColectivo(liq)}
                                              </td>
                                              <td className="py-1.5 text-right font-mono font-medium text-green-600 dark:text-green-400">
                                                {formatCurrency(parseFloat(liq.reajuste_total))}
                                              </td>
                                            </tr>
                                          ))}
                                        </tbody>
                                      </table>
                                    </div>
                                  </TableCell>
                                </TableRow>
                              )}
                            </React.Fragment>
                          );
                        })}
                      </TableBody>
                    </Table>
                  </div>
                )}

                {reajuste.total_empleados === 0 && (
                  <div className="rounded-md border border-amber-500/30 bg-amber-50 dark:bg-amber-950/20 p-4 space-y-2">
                    <p className="text-sm font-medium text-amber-800 dark:text-amber-300">
                      No se encontraron prestaciones que requieran reajuste
                    </p>
                    <p className="text-xs text-amber-700 dark:text-amber-400">
                      Verifique que existan: <strong>liquidaciones individuales</strong> (estado Pagada
                      o En Pago), o <strong>períodos colectivos</strong> con registros de empleado en
                      estado Aprobado o Pagado, cuyo período de causación contenga la fecha de vigencia
                      del retroactivo ({simulacion.fecha_vigencia ?? 'no definida'}).
                    </p>
                    <p className="text-xs text-muted-foreground">
                      Fuentes revisadas: Liquidaciones individuales · Períodos colectivos
                      (prima de servicios, prima de navidad, cesantías, intereses sobre cesantías, vacaciones)
                    </p>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Paso 2: Liquidar */}
      {reajuste && !yaLiquidado && !resultado && reajuste.total_empleados > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Paso 2 — Generar Liquidaciones de Reajuste</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Card className="border-amber-500/30 bg-amber-50 dark:bg-amber-950/20">
              <CardContent className="pt-4 pb-4">
                <div className="flex items-start gap-3">
                  <AlertTriangle className="h-5 w-5 text-amber-500 shrink-0 mt-0.5" />
                  <p className="text-sm">
                    Se crearán <strong>{reajuste.total_empleados}</strong> liquidaciones de prestaciones
                    en estado <em>Borrador</em> por un total de{' '}
                    <strong>{formatCurrency(parseFloat(reajuste.total_reajuste))}</strong>.
                    Podrá aprobarlas y pagarlas desde el módulo de Prestaciones Sociales.
                  </p>
                </div>
              </CardContent>
            </Card>

            <div className="space-y-2 max-w-xs">
              <Label>Fecha de Liquidación</Label>
              <Input
                type="date"
                value={fechaLiquidacion}
                onChange={(e) => onFechaChange(e.target.value)}
              />
            </div>

            <Button
              onClick={onLiquidar}
              disabled={!puedeLiquidar || !fechaLiquidacion}
              className="bg-green-600 hover:bg-green-700 text-white"
            >
              {isLiquidando ? (
                <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Generando liquidaciones...</>
              ) : (
                <><FileText className="h-4 w-4 mr-2" />Generar Liquidaciones de Reajuste</>
              )}
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Resultado */}
      {resultado && (
        <Card className="border-green-500/30 bg-green-50 dark:bg-green-950/20">
          <CardContent className="pt-6">
            <div className="flex items-start gap-3">
              <CheckCircle className="h-6 w-6 text-green-600 shrink-0" />
              <div className="space-y-2">
                <p className="font-bold text-lg text-green-700 dark:text-green-400">
                  Reajuste Liquidado Exitosamente
                </p>
                <p className="text-sm text-muted-foreground">{resultado.mensaje}</p>
                <p className="text-sm">
                  <span className="font-medium">{resultado.liquidaciones_generadas}</span> liquidaciones
                  de reajuste creadas en estado <em>Borrador</em>.
                  Total: <strong>{formatCurrency(parseFloat(resultado.total_reajuste))}</strong>
                </p>
                {resultado.advertencias.length > 0 && (
                  <ul className="text-xs text-amber-600 dark:text-amber-400 list-disc list-inside">
                    {resultado.advertencias.map((a, i) => <li key={i}>{a}</li>)}
                  </ul>
                )}
                <p className="text-xs text-muted-foreground pt-1">
                  Las liquidaciones están disponibles en{' '}
                  <strong>Prestaciones Sociales → Individuales</strong> para su aprobación y pago.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};

const RetroactivosPage: React.FC = () => {
  const [viewMode, setViewMode] = useState<'lista' | 'wizard' | 'reajuste'>('lista');
  const [step, setStep] = useState(1);
  const [detalleModalId, setDetalleModalId] = useState<number | null>(null);
  const [autoShowCE, setAutoShowCE] = useState(false);
  const queryClient = useQueryClient();
  const { vigenciaActual } = useVigenciaContext();

  // Lista de retroactivos (home view)
  const { data: retroactivosList = [], isLoading: isLoadingLista, refetch: refetchLista } = useQuery({
    queryKey: ['retroactivos-lista'],
    queryFn: () => retroactivoService.listar(),
    enabled: viewMode === 'lista',
    staleTime: 30_000,
    refetchOnWindowFocus: false,
  });

  // Step 1 - Parámetros del retroactivo
  const [nombre, setNombre] = useState('');
  const [descripcion, setDescripcion] = useState('');
  const [tipoAumento, setTipoAumento] = useState<TipoAumento>('porcentaje_uniforme');
  const [porcentajeAumento, setPorcentajeAumento] = useState('');
  const [nuevoSmlmv, setNuevoSmlmv] = useState('');
  const [nuevoAuxTransporte, setNuevoAuxTransporte] = useState('');
  const [numeroDecreto, setNumeroDecreto] = useState('');
  const [fechaDecreto, setFechaDecreto] = useState('');
  const [fechaDesde, setFechaDesde] = useState('');
  const [fechaHasta, setFechaHasta] = useState('');
  const [incluirRetirados, setIncluirRetirados] = useState(false);
  const [soloEmpleadosEspecificos, setSoloEmpleadosEspecificos] = useState(false);
  const [empleadosSeleccionados, setEmpleadosSeleccionados] = useState<EmpleadoListItem[]>([]);

  // Ajuste a auxilios y subsidios
  const [ajusteTransporte, setAjusteTransporte] = useState<AjusteAuxilio>(
    { activo: false, usarMismoPorcentaje: true, porcentajeEspecifico: '' }
  );
  const [ajusteAlimentacion, setAjusteAlimentacion] = useState<AjusteAuxilio>(
    { activo: false, usarMismoPorcentaje: true, porcentajeEspecifico: '' }
  );
  const [ajusteConectividad, setAjusteConectividad] = useState<AjusteAuxilio>(
    { activo: false, usarMismoPorcentaje: true, porcentajeEspecifico: '' }
  );

  // Simulación y resultados
  const [simulacion, setSimulacion] = useState<SimulacionRetroactivo | null>(null);
  const [notasAprobacion, setNotasAprobacion] = useState('');
  const [fechaExpedicion, setFechaExpedicion] = useState(
    getTodayISO(),
  );
  const [resultadoLiquidacion, setResultadoLiquidacion] = useState<LiquidarRetroactivoResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Parámetros legales vigentes (para mostrar valores actuales de auxilios)
  const { data: parametrosAnuales } = useParametrosAnualesQuery(vigenciaActual?.anio, !!vigenciaActual?.anio);

  // ── Mutations ──

  const crearMutation = useMutation({
    mutationFn: (data: SimulacionRetroactivoCreateData) => retroactivoService.crear(data),
    onSuccess: (data) => {
      setSimulacion(data);
      setError(null);
      setStep(2);
    },
    onError: (err: unknown) => {
      setError(extractApiError(err, 'Error al crear la simulación'));
    },
  });

  const simularMutation = useMutation({
    mutationFn: (id: number) => retroactivoService.simular(id),
    onSuccess: async (_, id) => {
      // Recargar simulación con detalles
      const updated = await retroactivoService.obtener(id);
      setSimulacion(updated);
      setError(null);
    },
    onError: (err: unknown) => {
      setError(extractApiError(err, 'Error al ejecutar la simulación'));
    },
  });

  const aprobarMutation = useMutation({
    mutationFn: ({ id, observaciones }: { id: number; observaciones?: string }) =>
      retroactivoService.aprobar(id, observaciones),
    onSuccess: async () => {
      if (simulacion) {
        const updated = await retroactivoService.obtener(simulacion.id);
        setSimulacion(updated);
      }
      setError(null);
      setStep(4);
    },
    onError: (err: unknown) => {
      setError(extractApiError(err, 'Error al aprobar la simulación'));
    },
  });

  const liquidarMutation = useMutation({
    mutationFn: ({ id, fecha }: { id: number; fecha: string }) =>
      retroactivoService.liquidar(id, fecha),
    onSuccess: (data) => {
      setResultadoLiquidacion(data);
      setError(null);
      // Refrescar todo lo que el retroactivo puede haber modificado:
      // salarios de empleados, historial salarial, parámetros legales (subsidios/auxilios)
      queryClient.invalidateQueries({ queryKey: ['nomina'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'empleados'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'empleado'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'parametros-anuales'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'parametros-vigentes'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'catalogos'] });
    },
    onError: (err: unknown) => {
      setError(extractApiError(err, 'Error al liquidar el retroactivo'));
    },
  });

  const eliminarMutation = useMutation({
    mutationFn: (id: number) => retroactivoService.eliminar(id),
    onSuccess: () => {
      refetchLista();
      queryClient.invalidateQueries({ queryKey: ['retroactivos-lista'] });
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Error al eliminar';
      alert(msg);
    },
  });

  const cancelarListaMutation = useMutation({
    mutationFn: (id: number) => retroactivoService.cancelar(id),
    onSuccess: () => {
      refetchLista();
      queryClient.invalidateQueries({ queryKey: ['retroactivos-lista'] });
    },
  });

  const revertirMutation = useMutation({
    mutationFn: ({ id, motivo }: { id: number; motivo: string }) =>
      retroactivoService.revertir(id, motivo),
    onSuccess: (data) => {
      refetchLista();
      queryClient.invalidateQueries({ queryKey: ['retroactivos-lista'] });
      queryClient.invalidateQueries({ queryKey: ['nomina'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'empleados'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'empleado'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'parametros-anuales'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'parametros-vigentes'] });
      queryClient.invalidateQueries({ queryKey: ['nomina', 'catalogos'] });
      const docs = data.documentos_anulados.join(', ');
      const msg = [
        `Retroactivo revertido. Documentos anulados: ${docs}.`,
        data.empleados_revertidos > 0
          ? `Salarios revertidos: ${data.empleados_revertidos} empleado(s).`
          : 'Salarios no fueron modificados (no se requirió reversión).',
        data.advertencias.length > 0 ? `Advertencias: ${data.advertencias.join('; ')}` : '',
      ].filter(Boolean).join('\n');
      alert(msg);
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Error al revertir el retroactivo';
      alert(`Error: ${msg}`);
    },
  });

  const devolverBorradorMutation = useMutation({
    mutationFn: ({ id, motivo }: { id: number; motivo?: string }) =>
      retroactivoService.devolverBorrador(id, motivo),
    onSuccess: async (_data, variables) => {
      const updated = await retroactivoService.obtener(variables.id);
      refetchLista();
      queryClient.invalidateQueries({ queryKey: ['retroactivos-lista'] });
      setSimulacion(updated);
      setViewMode('wizard');
      setError(null);
      setStep(1);
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Error al devolver a borrador';
      alert(`Error: ${msg}`);
    },
  });

  // ── Reajuste de Prestaciones ──
  const [reajusteSimulacion, setReajusteSimulacion] = useState<SimulacionRetroactivo | null>(null);
  const [reajusteData, setReajusteData] = useState<ReajustePrestaciones | null>(null);
  const [resultadoLiquidarReajuste, setResultadoLiquidarReajuste] = useState<LiquidarReajusteResponse | null>(null);
  const [fechaLiquidacionReajuste, setFechaLiquidacionReajuste] = useState(getTodayISO());

  const calcularReajusteMutation = useMutation({
    mutationFn: (id: number) => retroactivoService.calcularReajustePrestaciones(id),
    onSuccess: async (data, id) => {
      // Recargar desde GET para garantizar que el frontend muestra exactamente
      // lo que quedó persistido en base de datos (evita estado obsoleto en ORM).
      try {
        const refreshed = await retroactivoService.getReajustePrestaciones(id);
        if (refreshed) setReajusteData(refreshed);
      } catch {
        // Fallback: usar la respuesta del POST directamente
        setReajusteData(data);
      }
    },
    onError: (err: unknown) => {
      alert(extractApiError(err, 'Error al calcular el reajuste de prestaciones'));
    },
  });

  const liquidarReajusteMutation = useMutation({
    mutationFn: ({ id, fecha }: { id: number; fecha?: string }) =>
      retroactivoService.liquidarReajustePrestaciones(id, fecha),
    onSuccess: (data) => {
      setResultadoLiquidarReajuste(data);
      queryClient.invalidateQueries({ queryKey: ['nomina', 'prestaciones'] });
    },
    onError: (err: unknown) => {
      alert(extractApiError(err, 'Error al liquidar el reajuste de prestaciones'));
    },
  });

  const handleAbrirReajuste = async (item: SimulacionRetroactivo) => {
    setReajusteSimulacion(item);
    setReajusteData(null);
    setResultadoLiquidarReajuste(null);
    setFechaLiquidacionReajuste(getTodayISO());
    setViewMode('reajuste');
    // Intentar cargar reajuste existente
    try {
      const existing = await retroactivoService.getReajustePrestaciones(item.id);
      if (existing) setReajusteData(existing);
    } catch {
      // no hay reajuste calculado aún — OK
    }
  };

  // ── Handlers ──

  const handleContinuar = async (item: SimulacionRetroactivo) => {
    const detail = await retroactivoService.obtener(item.id);
    setSimulacion(detail);
    setViewMode('wizard');
    setError(null);
    if (item.estado === 'aprobado') {
      setStep(4);
    } else {
      setStep(2);
    }
  };

  const handleEliminarLista = (id: number) => {
    if (window.confirm('¿Eliminar esta simulación? Esta acción no se puede deshacer.')) {
      eliminarMutation.mutate(id);
    }
  };

  const handleCancelarLista = (id: number) => {
    if (window.confirm('¿Cancelar esta simulación? Quedará registrada como cancelada para auditoría.')) {
      cancelarListaMutation.mutate(id);
    }
  };

  const handleDevolverBorrador = (item: SimulacionRetroactivo) => {
    const motivo = window.prompt(
      'DEVOLVER A BORRADOR\n\n' +
      'La simulación volverá al estado Borrador. Los detalles calculados serán\n' +
      'eliminados y deberá re-simular después de corregir fechas o porcentaje.\n\n' +
      'Ingrese el motivo (opcional):',
      'Corrección de parámetros'
    );
    if (motivo !== null) {
      devolverBorradorMutation.mutate({ id: item.id, motivo: motivo || undefined });
    }
  };

  const handleRevertirLista = (id: number) => {
    const motivo = window.prompt(
      'REVERTIR RETROACTIVO APLICADO\n\n' +
      'Esto anulará todos los documentos presupuestales (CDP, RP, OP, PP) y devolverá\n' +
      'los recursos a los rubros. La simulación quedará en estado "Aprobado" para reliquidar.\n\n' +
      'Ingrese el motivo de la reversión:',
      'Reversión para corrección y reliquidación'
    );
    if (motivo !== null) {
      revertirMutation.mutate({ id, motivo: motivo || 'Reversión para corrección' });
    }
  };

  const handleCrear = () => {
    setError(null);
    const data: SimulacionRetroactivoCreateData = {
      nombre: nombre || `Retroactivo ${formatISODate(getTodayISO())}`,
      descripcion,
      tipo_aumento: tipoAumento,
      fecha_desde: fechaDesde,
      incluir_retirados: incluirRetirados,
    };
    if (fechaHasta) data.fecha_hasta = fechaHasta;
    if (tipoAumento === 'porcentaje_uniforme' && porcentajeAumento) {
      // El backend espera fracción decimal (0.07 = 7%). El usuario escribe el % natural.
      // Redondear a 4 decimales para respetar max_decimal_places=4 del backend.
      data.porcentaje_aumento = Number((parseFloat(porcentajeAumento) / 100).toFixed(4));
    }
    if (tipoAumento === 'aumento_smlmv') {
      if (nuevoSmlmv) data.nuevo_smlmv = parseInt(nuevoSmlmv, 10);
      if (nuevoAuxTransporte) data.nuevo_auxilio_transporte = parseInt(nuevoAuxTransporte, 10);
    }
    if (numeroDecreto) data.numero_decreto = numeroDecreto;
    if (fechaDecreto) data.fecha_decreto = fechaDecreto;
    if (soloEmpleadosEspecificos && empleadosSeleccionados.length > 0) {
      data.empleado_ids = empleadosSeleccionados.map(e => e.id);
    }

    const pctTransporte = resolverPorcentajeAuxilio(ajusteTransporte);
    const pctAlimentacion = resolverPorcentajeAuxilio(ajusteAlimentacion);
    const pctConectividad = resolverPorcentajeAuxilio(ajusteConectividad);
    if (pctTransporte !== undefined) data.porcentaje_auxilio_transporte = pctTransporte;
    if (pctAlimentacion !== undefined) data.porcentaje_subsidio_alimentacion = pctAlimentacion;
    if (pctConectividad !== undefined) data.porcentaje_auxilio_conectividad = pctConectividad;

    crearMutation.mutate(data);
  };

  const handleSimular = () => {
    if (!simulacion) return;
    setError(null);
    simularMutation.mutate(simulacion.id);
  };

  const handleAprobar = () => {
    if (!simulacion) return;
    setError(null);
    aprobarMutation.mutate({ id: simulacion.id, observaciones: notasAprobacion || undefined });
  };

  const handleLiquidar = () => {
    if (!simulacion) return;
    setError(null);
    liquidarMutation.mutate({ id: simulacion.id, fecha: fechaExpedicion });
  };

  const handleVolverLista = () => {
    refetchLista();
    queryClient.invalidateQueries({ queryKey: ['retroactivos-lista'] });
    setViewMode('lista');
    setSimulacion(null);
    setResultadoLiquidacion(null);
    setStep(1);
    setError(null);
  };

  const handleNuevo = () => {
    setViewMode('wizard');
    setStep(1);
    setSimulacion(null);
    setResultadoLiquidacion(null);
    setNombre('');
    setDescripcion('');
    setTipoAumento('porcentaje_uniforme');
    setPorcentajeAumento('');
    setNuevoSmlmv('');
    setNuevoAuxTransporte('');
    setNumeroDecreto('');
    setFechaDecreto('');
    setFechaDesde('');
    setFechaHasta('');
    setIncluirRetirados(false);
    setSoloEmpleadosEspecificos(false);
    setEmpleadosSeleccionados([]);
    setAjusteTransporte({ activo: false, usarMismoPorcentaje: true, porcentajeEspecifico: '' });
    setAjusteAlimentacion({ activo: false, usarMismoPorcentaje: true, porcentajeEspecifico: '' });
    setAjusteConectividad({ activo: false, usarMismoPorcentaje: true, porcentajeEspecifico: '' });
    setNotasAprobacion('');
    setError(null);
  };

  // Resuelve el porcentaje (fracción decimal) para un ajuste de auxilio.
  // Redondeado a 4 decimales para respetar max_decimal_places=4 del backend.
  const resolverPorcentajeAuxilio = (ajuste: AjusteAuxilio): number | undefined => {
    if (!ajuste.activo) return undefined;
    if (ajuste.usarMismoPorcentaje) {
      const pct = parseFloat(porcentajeAumento);
      return isNaN(pct) ? undefined : Number((pct / 100).toFixed(4));
    }
    const pct = parseFloat(ajuste.porcentajeEspecifico);
    return isNaN(pct) || pct <= 0 ? undefined : Number((pct / 100).toFixed(4));
  };

  // Renderiza el control de ajuste para un auxilio/subsidio en Step 1
  const _renderAjusteAuxilio = ({
    label,
    valorActual,
    ajuste,
    setAjuste,
  }: {
    label: string;
    valorActual?: number;
    ajuste: AjusteAuxilio;
    setAjuste: React.Dispatch<React.SetStateAction<AjusteAuxilio>>;
  }) => {
    const valorCero = !valorActual || valorActual === 0;
    const slug = label.replace(/\s+/g, '-').toLowerCase();
    return (
      <div className={`space-y-2 ${valorCero && !ajuste.activo ? 'opacity-50' : ''}`}>
        <div className="flex items-center gap-2">
          <Checkbox
            id={`ajuste-${slug}`}
            checked={ajuste.activo}
            disabled={valorCero}
            onCheckedChange={(c) => setAjuste((prev) => ({ ...prev, activo: c === true }))}
          />
          <Label htmlFor={`ajuste-${slug}`} className="cursor-pointer text-sm">
            {label}{' '}
            <span className="text-muted-foreground font-normal">
              — Valor actual: {formatCurrency(valorActual)}
              {valorCero && ' (sin valor configurado)'}
            </span>
          </Label>
        </div>
        {ajuste.activo && (
          <div className="pl-6 flex items-center gap-4">
            <label className="flex items-center gap-1.5 text-sm cursor-pointer">
              <input
                type="radio"
                name={`modo-${slug}`}
                checked={ajuste.usarMismoPorcentaje}
                onChange={() => setAjuste((prev) => ({ ...prev, usarMismoPorcentaje: true }))}
              />
              Mismo % del salario ({porcentajeAumento || '—'}%)
            </label>
            <label className="flex items-center gap-1.5 text-sm cursor-pointer">
              <input
                type="radio"
                name={`modo-${slug}`}
                checked={!ajuste.usarMismoPorcentaje}
                onChange={() => setAjuste((prev) => ({ ...prev, usarMismoPorcentaje: false }))}
              />
              % específico:
            </label>
            {!ajuste.usarMismoPorcentaje && (
              <Input
                type="number"
                step="0.01"
                min="0.01"
                max="100"
                className="w-28 h-7 text-sm"
                value={ajuste.porcentajeEspecifico}
                onChange={(e) =>
                  setAjuste((prev) => ({ ...prev, porcentajeEspecifico: e.target.value }))
                }
                placeholder="Ej: 5"
              />
            )}
          </div>
        )}
      </div>
    );
  };

  const canProceedStep1 = nombre && fechaDesde && (
    (tipoAumento === 'porcentaje_uniforme' && porcentajeAumento) ||
    (tipoAumento === 'aumento_smlmv' && nuevoSmlmv) ||
    tipoAumento === 'nivelacion'
  );

  const isLoading = crearMutation.isPending || simularMutation.isPending ||
    aprobarMutation.isPending || liquidarMutation.isPending;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-nomin-accent-copper">
            Cálculo de Retroactivos
          </h1>
          <p className="text-muted-foreground mt-1">
            Simula, aprueba y liquida retroactivos salariales con generación automática de documentos presupuestales
          </p>
        </div>
        {viewMode === 'lista' ? (
          <Button
            onClick={handleNuevo}
            className="bg-nomin-accent-copper hover:bg-nomin-accent-copper/90 text-white shrink-0"
          >
            <Plus className="h-4 w-4 mr-2" />
            Nuevo Retroactivo
          </Button>
        ) : (
          <Button variant="outline" onClick={handleVolverLista} className="shrink-0">
            <ArrowLeft className="h-4 w-4 mr-2" />
            Ver Lista
          </Button>
        )}
      </div>

      {/* ── VISTA LISTA ── */}
      {viewMode === 'lista' && (
        <Card>
          <CardContent className="pt-6">
            {isLoadingLista ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              </div>
            ) : retroactivosList.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-16 text-center gap-4">
                <List className="h-12 w-12 text-muted-foreground opacity-40" />
                <p className="text-muted-foreground">No hay retroactivos registrados.</p>
                <Button onClick={handleNuevo} className="bg-nomin-accent-copper hover:bg-nomin-accent-copper/90 text-white">
                  <Plus className="h-4 w-4 mr-2" />
                  Crear primer retroactivo
                </Button>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Nombre</TableHead>
                    <TableHead>Estado</TableHead>
                    <TableHead>Período</TableHead>
                    <TableHead className="text-right">Empleados</TableHead>
                    <TableHead className="text-right">Total Retroactivo</TableHead>
                    <TableHead>CDP / RP</TableHead>
                    <TableHead>Fecha</TableHead>
                    <TableHead className="w-28">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {retroactivosList.map((r) => {
                    const estadoCfg = ESTADO_CONFIG[r.estado] ?? { label: r.estado, className: 'bg-gray-500/20 text-gray-400' };
                    return (
                      <TableRow key={r.id} className="hover:bg-muted/30">
                        <TableCell className="font-medium">{r.nombre}</TableCell>
                        <TableCell>
                          <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${estadoCfg.className}`}>
                            {estadoCfg.label}
                          </span>
                        </TableCell>
                        <TableCell className="text-sm text-muted-foreground whitespace-nowrap">
                          {r.fecha_desde} → {r.fecha_hasta}
                        </TableCell>
                        <TableCell className="text-right text-sm">{r.total_empleados}</TableCell>
                        <TableCell className="text-right text-sm font-mono">
                          {formatCurrency(r.total_retroactivo)}
                        </TableCell>
                        <TableCell className="text-xs text-muted-foreground">
                          {r.cdp_numero ? (
                            <span>{r.cdp_numero} / {r.rp_numero ?? '—'}</span>
                          ) : '—'}
                        </TableCell>
                        <TableCell className="text-xs text-muted-foreground whitespace-nowrap">
                          {r.created_at ? formatISODate(r.created_at) : '—'}
                        </TableCell>
                        <TableCell>
                          <div className="flex items-center gap-1">
                            {/* Ver detalles / CE / Reajuste / Revertir: solo para aplicado */}
                            {r.estado === 'aplicado' && (
                              <>
                                <button
                                  onClick={() => setDetalleModalId(r.id)}
                                  title="Ver detalles"
                                  className="p-1 rounded hover:bg-muted text-nomin-accent-copper hover:text-nomin-accent-copper/80"
                                >
                                  <Eye className="h-3.5 w-3.5" />
                                </button>
                                <button
                                  onClick={() => { setAutoShowCE(true); setDetalleModalId(r.id); }}
                                  title={r.ce_numero ? `Comprobante de Egreso #${r.ce_numero}` : 'Ver Comprobante de Egreso'}
                                  className="p-1 rounded hover:bg-muted text-emerald-400 hover:text-emerald-300"
                                >
                                  <Receipt className="h-3.5 w-3.5" />
                                </button>
                                <button
                                  onClick={() => handleAbrirReajuste(r)}
                                  title="Reajuste de Prestaciones Sociales"
                                  className="p-1 rounded hover:bg-muted text-green-400 hover:text-green-300"
                                >
                                  <Calculator className="h-3.5 w-3.5" />
                                </button>
                                <button
                                  onClick={() => handleRevertirLista(r.id)}
                                  title="Revertir retroactivo (anula documentos presupuestales)"
                                  disabled={revertirMutation.isPending}
                                  className="p-1 rounded hover:bg-muted text-orange-400 hover:text-orange-300 disabled:opacity-50"
                                >
                                  <RotateCcw className="h-3.5 w-3.5" />
                                </button>
                              </>
                            )}
                            {/* Devolver a Borrador: solo para aprobado */}
                            {r.estado === 'aprobado' && (
                              <button
                                onClick={() => handleDevolverBorrador(r)}
                                title="Devolver a Borrador (corregir parámetros)"
                                disabled={devolverBorradorMutation.isPending}
                                className="p-1 rounded hover:bg-muted text-orange-400 hover:text-orange-300 disabled:opacity-50"
                              >
                                <Edit2 className="h-3.5 w-3.5" />
                              </button>
                            )}
                            {/* Continuar: estados en curso */}
                            {['borrador', 'simulado', 'revision', 'aprobado'].includes(r.estado) && (
                              <button
                                onClick={() => handleContinuar(r)}
                                title="Continuar"
                                className="p-1 rounded hover:bg-muted text-blue-400 hover:text-blue-300"
                              >
                                <Play className="h-3.5 w-3.5" />
                              </button>
                            )}
                            {/* Cancelar: solo para aprobado/revision (soft) */}
                            {['aprobado', 'revision'].includes(r.estado) && (
                              <button
                                onClick={() => handleCancelarLista(r.id)}
                                title="Cancelar"
                                className="p-1 rounded hover:bg-muted text-amber-400 hover:text-amber-300"
                              >
                                <XCircle className="h-3.5 w-3.5" />
                              </button>
                            )}
                            {/* Eliminar: borrador, simulado, error, cancelado (hard delete) */}
                            {['borrador', 'simulado', 'error', 'cancelado'].includes(r.estado) && (
                              <button
                                onClick={() => handleEliminarLista(r.id)}
                                title="Eliminar"
                                className="p-1 rounded hover:bg-muted text-red-400 hover:text-red-300"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </button>
                            )}
                          </div>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      )}

      {/* ── VISTA REAJUSTE DE PRESTACIONES ── */}
      {viewMode === 'reajuste' && reajusteSimulacion && (
        <ReajustePrestacionesPanel
          simulacion={reajusteSimulacion}
          reajuste={reajusteData}
          resultado={resultadoLiquidarReajuste}
          fechaLiquidacion={fechaLiquidacionReajuste}
          onFechaChange={setFechaLiquidacionReajuste}
          isCalculando={calcularReajusteMutation.isPending}
          isLiquidando={liquidarReajusteMutation.isPending}
          onCalcular={() => calcularReajusteMutation.mutate(reajusteSimulacion.id)}
          onLiquidar={() =>
            liquidarReajusteMutation.mutate({
              id: reajusteSimulacion.id,
              fecha: fechaLiquidacionReajuste,
            })
          }
          onVolver={() => {
            setViewMode('lista');
            setReajusteSimulacion(null);
            setReajusteData(null);
            setResultadoLiquidarReajuste(null);
          }}
        />
      )}

      {/* ── VISTA WIZARD ── */}
      {viewMode === 'wizard' && (
      <>

      {/* Wizard Steps Indicator */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex items-center justify-between">
            {STEPS.map((label, i) => {
              const stepNum = i + 1;
              const isActive = step >= stepNum;
              const isComplete = step > stepNum || (stepNum === 4 && resultadoLiquidacion);
              return (
                <React.Fragment key={label}>
                  {i > 0 && <ChevronRight className="h-5 w-5 text-muted-foreground shrink-0" />}
                  <div className="flex items-center gap-2">
                    <div
                      className={`w-8 h-8 rounded-full flex items-center justify-center font-semibold text-sm ${
                        isActive
                          ? 'text-white bg-nomin-accent-copper'
                          : 'bg-muted text-muted-foreground'
                      }`}
                    >
                      {isComplete ? <CheckCircle className="h-5 w-5" /> : stepNum}
                    </div>
                    <span className={`text-sm ${isActive ? 'font-semibold' : 'text-muted-foreground'}`}>
                      {label}
                    </span>
                  </div>
                </React.Fragment>
              );
            })}
          </div>
        </CardContent>
      </Card>

      {/* Error Alert */}
      {error && (
        <Card className="border-destructive">
          <CardContent className="pt-6">
            <div className="flex items-start gap-3">
              <AlertTriangle className="h-5 w-5 text-destructive shrink-0 mt-0.5" />
              <p className="text-destructive text-sm">{error}</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* ═══════ Step 1: Parámetros ═══════ */}
      {step === 1 && (
        <Card>
          <CardHeader>
            <CardTitle>Paso 1: Definir Parámetros del Retroactivo</CardTitle>
            <CardDescription>
              Configure el tipo de aumento, período y referencia normativa
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Nombre de la Simulación *</Label>
                <Input
                  value={nombre}
                  onChange={(e) => setNombre(e.target.value)}
                  placeholder="Ej: Retroactivo Decreto 001 de 2025"
                />
              </div>
              <div className="space-y-2">
                <Label>Tipo de Aumento *</Label>
                <Select value={tipoAumento} onValueChange={(v) => setTipoAumento(v as TipoAumento)}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {TIPOS_AUMENTO.map((t) => (
                      <SelectItem key={t.value} value={t.value}>
                        {t.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            {/* Campos condicionales por tipo de aumento */}
            {tipoAumento === 'porcentaje_uniforme' && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Porcentaje de Aumento (%) *</Label>
                  <Input
                    type="number"
                    step="0.01"
                    min="0.01"
                    max="100"
                    value={porcentajeAumento}
                    onChange={(e) => setPorcentajeAumento(e.target.value)}
                    placeholder="Ej: 7 (para 7%)" 
                  />
                </div>
              </div>
            )}
            {tipoAumento === 'aumento_smlmv' && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Nuevo SMLMV *</Label>
                  <Input
                    type="number"
                    min="1"
                    value={nuevoSmlmv}
                    onChange={(e) => setNuevoSmlmv(e.target.value)}
                    placeholder="Ej: 1423500"
                  />
                </div>
                <div className="space-y-2">
                  <Label>Nuevo Auxilio de Transporte</Label>
                  <Input
                    type="number"
                    min="0"
                    value={nuevoAuxTransporte}
                    onChange={(e) => setNuevoAuxTransporte(e.target.value)}
                    placeholder="Ej: 200000"
                  />
                </div>
              </div>
            )}

            {/* Período y decreto */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="space-y-2">
                <Label>Fecha Desde *</Label>
                <Input
                  type="date"
                  value={fechaDesde}
                  max={getTodayISO()}
                  onChange={(e) => setFechaDesde(e.target.value)}
                />
                <p className="text-xs text-muted-foreground">Inicio del período del retroactivo (no puede ser futura)</p>
              </div>
              <div className="space-y-2">
                <Label>Fecha Hasta</Label>
                <Input
                  type="date"
                  value={fechaHasta}
                  max={getTodayISO()}
                  onChange={(e) => setFechaHasta(e.target.value)}
                />
                <p className="text-xs text-muted-foreground">Si no se indica, se usa la fecha actual</p>
              </div>
              <div className="space-y-2">
                <Label>Número de Decreto</Label>
                <Input
                  value={numeroDecreto}
                  onChange={(e) => setNumeroDecreto(e.target.value)}
                  placeholder="Ej: 001/2025"
                />
              </div>
              <div className="space-y-2">
                <Label>Fecha del Decreto</Label>
                <Input
                  type="date"
                  value={fechaDecreto}
                  onChange={(e) => setFechaDecreto(e.target.value)}
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label>Descripción</Label>
              <Textarea
                value={descripcion}
                onChange={(e) => setDescripcion(e.target.value)}
                placeholder="Descripción opcional del retroactivo..."
                rows={2}
              />
            </div>

            <div className="flex items-center gap-2">
              <Checkbox
                id="incluirRetirados"
                checked={incluirRetirados}
                onCheckedChange={(c) => setIncluirRetirados(c === true)}
              />
              <Label htmlFor="incluirRetirados" className="cursor-pointer">
                Incluir empleados retirados en el período
              </Label>
            </div>

            {/* Selector de empleados específicos */}
            <div className="rounded-lg border border-muted bg-muted/30 p-4 space-y-3">
              <div className="flex items-center gap-2">
                <Checkbox
                  id="soloEmpleadosEspecificos"
                  checked={soloEmpleadosEspecificos}
                  onCheckedChange={(c) => {
                    setSoloEmpleadosEspecificos(c === true);
                    if (!c) setEmpleadosSeleccionados([]);
                  }}
                />
                <Label htmlFor="soloEmpleadosEspecificos" className="cursor-pointer font-medium">
                  Aplicar solo a empleados específicos
                </Label>
              </div>
              {soloEmpleadosEspecificos && (
                <div className="space-y-2 pl-6">
                  <EmpleadoSelector
                    value={undefined}
                    onChange={(emp) => {
                      if (emp && !empleadosSeleccionados.find(e => e.id === emp.id)) {
                        setEmpleadosSeleccionados(prev => [...prev, emp]);
                      }
                    }}
                    placeholder="Buscar y agregar empleado..."
                    soloActivos={!incluirRetirados}
                    periodoDesde={incluirRetirados && fechaDesde ? fechaDesde : undefined}
                    periodoHasta={incluirRetirados && fechaDesde ? (fechaHasta || undefined) : undefined}
                  />
                  {empleadosSeleccionados.length > 0 && (
                    <div className="flex flex-wrap gap-2 pt-1">
                      {empleadosSeleccionados.map(emp => (
                        <Badge
                          key={emp.id}
                          variant="secondary"
                          className="flex items-center gap-1 pr-1"
                        >
                          <span className="text-xs">
                            {emp.nombre_completo} ({emp.codigo})
                          </span>
                          <button
                            type="button"
                            onClick={() => setEmpleadosSeleccionados(prev => prev.filter(e => e.id !== emp.id))}
                            className="ml-1 rounded-full hover:bg-destructive/20 p-0.5"
                            title="Quitar empleado"
                          >
                            ×
                          </button>
                        </Badge>
                      ))}
                    </div>
                  )}
                  {empleadosSeleccionados.length === 0 && (
                    <p className="text-xs text-muted-foreground">
                      No hay empleados seleccionados. Si no agrega ninguno, se aplicará a todos los activos.
                    </p>
                  )}
                </div>
              )}
            </div>

            {/* ── Ajuste a Auxilios y Subsidios ── */}
            <div className="rounded-lg border border-muted bg-muted/30 p-4 space-y-4">
              <div>
                <p className="font-semibold text-sm">Ajuste a Auxilios y Subsidios</p>
                <p className="text-xs text-muted-foreground mt-0.5">
                  Se aplicará solo a los empleados que tengan activo cada beneficio en su perfil.
                  Valor actual tomado de Parámetros Legales.
                </p>
              </div>
              {_renderAjusteAuxilio({
                label: 'Auxilio de Transporte',
                valorActual: parametrosAnuales?.auxilio_transporte,
                ajuste: ajusteTransporte,
                setAjuste: setAjusteTransporte,
              })}
              {_renderAjusteAuxilio({
                label: 'Subsidio de Alimentación',
                valorActual: parametrosAnuales?.subsidio_alimentacion,
                ajuste: ajusteAlimentacion,
                setAjuste: setAjusteAlimentacion,
              })}
              {_renderAjusteAuxilio({
                label: 'Auxilio de Conectividad Digital',
                valorActual: parametrosAnuales?.auxilio_conectividad_digital,
                ajuste: ajusteConectividad,
                setAjuste: setAjusteConectividad,
              })}
            </div>

            <div className="flex justify-end pt-4">
              <Button
                onClick={handleCrear}
                disabled={!canProceedStep1 || crearMutation.isPending}
                className="bg-nomin-accent-copper hover:bg-nomin-accent-copper/90 text-white"
              >
                {crearMutation.isPending ? (
                  <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Creando...</>
                ) : (
                  <>Crear Simulación<ChevronRight className="h-4 w-4 ml-2" /></>
                )}
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* ═══════ Step 2: Simulación ═══════ */}
      {step === 2 && simulacion && (
        <Card>
          <CardHeader>
            <CardTitle>Paso 2: Ejecutar Simulación</CardTitle>
            <CardDescription>
              {simulacion.estado === 'borrador'
                ? 'Ejecute el cálculo para obtener el detalle por empleado'
                : `Simulación ejecutada — ${simulacion.total_empleados} empleados, ${simulacion.meses_retroactivo} meses`}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Resumen de parámetros */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 p-4 bg-muted/50 rounded-lg">
              <div>
                <p className="text-xs text-muted-foreground">Tipo</p>
                <p className="font-medium text-sm">
                  {TIPOS_AUMENTO.find(t => t.value === simulacion.tipo_aumento)?.label || simulacion.tipo_aumento}
                </p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Período</p>
                <p className="font-medium text-sm">{simulacion.fecha_desde} → {simulacion.fecha_hasta}</p>
              </div>
              {simulacion.porcentaje_aumento && (
                <div>
                  <p className="text-xs text-muted-foreground">% Aumento</p>
                  <p className="font-medium text-sm">
                    {(Number(simulacion.porcentaje_aumento) * 100).toFixed(2)}%
                  </p>
                </div>
              )}
              <div>
                <p className="text-xs text-muted-foreground">Estado</p>
                <Badge variant={simulacion.estado === 'simulado' ? 'default' : 'secondary'}>
                  {simulacion.estado.toUpperCase()}
                </Badge>
              </div>
            </div>

            {simulacion.estado === 'borrador' && (
              <div className="flex justify-center py-8">
                <Button
                  onClick={handleSimular}
                  disabled={simularMutation.isPending}
                  size="lg"
                  className="bg-nomin-accent-copper hover:bg-nomin-accent-copper/90 text-white"
                >
                  {simularMutation.isPending ? (
                    <><Loader2 className="h-5 w-5 mr-2 animate-spin" />Calculando retroactivo...</>
                  ) : (
                    <><Calculator className="h-5 w-5 mr-2" />Ejecutar Simulación</>
                  )}
                </Button>
              </div>
            )}

            {/* Resultados después de simular */}
            {simulacion.estado !== 'borrador' && (
              <>
                {/* Resumen de valores */}
                <Card className="border-2 border-nomin-accent-copper/30">
                  <CardContent className="pt-6">
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                      <div>
                        <p className="text-sm text-muted-foreground">Empleados</p>
                        <p className="text-2xl font-bold">{simulacion.total_empleados}</p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Meses</p>
                        <p className="text-2xl font-bold">{simulacion.meses_retroactivo}</p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Total Diferencia</p>
                        <p className="text-2xl font-bold">{formatCurrency(simulacion.total_diferencia)}</p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Total a Pagar</p>
                        <p className="text-2xl font-bold text-nomin-accent-copper">
                          {formatCurrency(simulacion.total_retroactivo)}
                        </p>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Tabla de detalles */}
                {simulacion.detalles && simulacion.detalles.length > 0 && (
                  <div className="overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Empleado</TableHead>
                          <TableHead className="text-right">Sal. Anterior</TableHead>
                          <TableHead className="text-right">Sal. Nuevo</TableHead>
                          <TableHead className="text-right">Dif. Salario</TableHead>
                          <TableHead className="text-right">Aux. Transp.</TableHead>
                          <TableHead className="text-right">Sub. Alim.</TableHead>
                          <TableHead className="text-right">Aux. Conect.</TableHead>
                          <TableHead className="text-right">Meses</TableHead>
                          <TableHead className="text-right">Seg. Social</TableHead>
                          <TableHead className="text-right">Aportes Patronal.</TableHead>
                          <TableHead className="text-right font-bold">Total</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {simulacion.detalles.map((det) => (
                          <TableRow key={det.id}>
                            <TableCell>
                              <div>
                                <p className="font-medium">{det.empleado_nombre}</p>
                                <p className="text-xs text-muted-foreground">{det.empleado_codigo}</p>
                              </div>
                            </TableCell>
                            <TableCell className="text-right">{formatCurrency(det.salario_anterior)}</TableCell>
                            <TableCell className="text-right">{formatCurrency(det.salario_nuevo)}</TableCell>
                            <TableCell className="text-right">{formatCurrency(det.diferencia_mensual * det.meses_retroactivo)}</TableCell>
                            <TableCell className="text-right text-sm">
                              {det.diferencia_auxilio_transporte > 0
                                ? formatCurrency(det.diferencia_auxilio_transporte)
                                : <span className="text-muted-foreground">—</span>}
                            </TableCell>
                            <TableCell className="text-right text-sm">
                              {det.diferencia_subsidio_alimentacion > 0
                                ? formatCurrency(det.diferencia_subsidio_alimentacion)
                                : <span className="text-muted-foreground">—</span>}
                            </TableCell>
                            <TableCell className="text-right text-sm">
                              {det.diferencia_auxilio_conectividad > 0
                                ? formatCurrency(det.diferencia_auxilio_conectividad)
                                : <span className="text-muted-foreground">—</span>}
                            </TableCell>
                            <TableCell className="text-right">{det.meses_retroactivo}</TableCell>
                            <TableCell className="text-right">{formatCurrency(det.diferencia_seguridad_social)}</TableCell>
                            <TableCell className="text-right text-sm">
                              {det.total_aportes_patronales > 0
                                ? formatCurrency(det.total_aportes_patronales)
                                : <span className="text-muted-foreground">—</span>}
                            </TableCell>
                            <TableCell className="text-right font-bold">{formatCurrency(det.total_retroactivo)}</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                )}
              </>
            )}

            <div className="flex justify-between pt-4">
              <Button variant="outline" onClick={() => setStep(1)}>
                <ChevronLeft className="h-4 w-4 mr-2" />
                Anterior
              </Button>
              {simulacion.estado !== 'borrador' && (
                <Button
                  onClick={() => setStep(3)}
                  className="bg-nomin-accent-copper hover:bg-nomin-accent-copper/90 text-white"
                >
                  Siguiente
                  <ChevronRight className="h-4 w-4 ml-2" />
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {/* ═══════ Step 3: Aprobación ═══════ */}
      {step === 3 && simulacion && (
        <Card>
          <CardHeader>
            <CardTitle>Paso 3: Aprobar Retroactivo</CardTitle>
            <CardDescription>
              Revise y apruebe la simulación para proceder a generar los documentos presupuestales
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Resumen */}
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4 p-4 bg-muted/50 rounded-lg">
              <div>
                <p className="text-sm text-muted-foreground">Empleados afectados</p>
                <p className="text-xl font-bold">{simulacion.total_empleados}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Total Retroactivo</p>
                <p className="text-xl font-bold text-nomin-accent-copper">{formatCurrency(simulacion.total_retroactivo)}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Total Aportes Patronales</p>
                <p className="text-xl font-bold">{formatCurrency(simulacion.total_aportes)}</p>
              </div>
            </div>

            <div className="space-y-2">
              <Label>Observaciones de aprobación (opcional)</Label>
              <Textarea
                value={notasAprobacion}
                onChange={(e) => setNotasAprobacion(e.target.value)}
                placeholder="Cualquier observación relevante..."
                rows={3}
              />
            </div>

            <div className="flex justify-between pt-4">
              <Button variant="outline" onClick={() => setStep(2)}>
                <ChevronLeft className="h-4 w-4 mr-2" />
                Anterior
              </Button>
              <Button
                onClick={handleAprobar}
                disabled={aprobarMutation.isPending}
                className="bg-green-600 hover:bg-green-700 text-white"
              >
                {aprobarMutation.isPending ? (
                  <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Aprobando...</>
                ) : (
                  <><CheckCircle className="h-4 w-4 mr-2" />Aprobar Simulación</>
                )}
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* ═══════ Step 4: Liquidación ═══════ */}
      {step === 4 && simulacion && (
        <Card>
          <CardHeader>
            <CardTitle>Paso 4: Liquidar y Generar Documentos Presupuestales</CardTitle>
            <CardDescription>
              Se generarán automáticamente: CDP → RP → OP → PP → Comprobante de Egreso
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {!resultadoLiquidacion ? (
              <>
                {/* Formulario de confirmación */}
                <Card className="border-2 border-amber-500/30 bg-amber-50 dark:bg-amber-950/20">
                  <CardContent className="pt-6">
                    <div className="flex items-start gap-3">
                      <AlertTriangle className="h-5 w-5 text-amber-500 shrink-0 mt-0.5" />
                      <div>
                        <p className="font-medium">Confirmación de Liquidación</p>
                        <p className="text-sm text-muted-foreground mt-1">
                          Al liquidar se generarán todos los documentos presupuestales de forma
                          irrevocable. Valor total: <strong>{formatCurrency(simulacion.total_retroactivo)}</strong>
                        </p>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>Fecha de Expedición *</Label>
                    <Input
                      type="date"
                      value={fechaExpedicion}
                      onChange={(e) => setFechaExpedicion(e.target.value)}
                    />
                    <p className="text-xs text-muted-foreground">
                      Fecha para los documentos presupuestales (CDP, RP, OP, PP)
                    </p>
                  </div>
                </div>

                <div className="flex justify-between pt-4">
                  <Button variant="outline" onClick={() => setStep(3)}>
                    <ChevronLeft className="h-4 w-4 mr-2" />
                    Anterior
                  </Button>
                  <Button
                    onClick={handleLiquidar}
                    disabled={liquidarMutation.isPending || !fechaExpedicion}
                    className="bg-green-600 hover:bg-green-700 text-white"
                  >
                    {liquidarMutation.isPending ? (
                      <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Generando documentos...</>
                    ) : (
                      <><FileText className="h-4 w-4 mr-2" />Liquidar y Generar Documentos</>
                    )}
                  </Button>
                </div>
              </>
            ) : (
              /* ── Resultado exitoso ── */
              <div className="space-y-4">
                <Card className="border-2 border-green-500/30 bg-green-50 dark:bg-green-950/20">
                  <CardContent className="pt-6">
                    <div className="flex items-start gap-3">
                      <CheckCircle className="h-6 w-6 text-green-600 shrink-0" />
                      <div>
                        <p className="font-bold text-lg text-green-700 dark:text-green-400">
                          Retroactivo Liquidado Exitosamente
                        </p>
                        <p className="text-sm text-muted-foreground mt-1">
                          {resultadoLiquidacion.mensaje}
                        </p>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Documentos generados TP1 — Servicios Personales */}
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Servicios Personales (TP1)</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                      {[
                        { label: 'CDP', value: resultadoLiquidacion.documentos_presupuestales.cdp, color: 'bg-blue-100 dark:bg-blue-950' },
                        { label: 'RP', value: resultadoLiquidacion.documentos_presupuestales.rp, color: 'bg-purple-100 dark:bg-purple-950' },
                        { label: 'OP', value: resultadoLiquidacion.documentos_presupuestales.op, color: 'bg-indigo-100 dark:bg-indigo-950' },
                        { label: 'PP', value: resultadoLiquidacion.documentos_presupuestales.pp, color: 'bg-teal-100 dark:bg-teal-950' },
                        { label: 'CE', value: resultadoLiquidacion.documentos_presupuestales.comprobante_egreso, color: 'bg-emerald-100 dark:bg-emerald-950' },
                      ].map(({ label, value, color }) => (
                        <div key={label} className={`${color} rounded-lg p-3 text-center`}>
                          <p className="text-xs text-muted-foreground font-medium">{label}</p>
                          <p className="text-base font-bold mt-1">{value || '—'}</p>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>

                {/* Documentos generados TP2 — Aportes Patronales (condicional) */}
                {resultadoLiquidacion.documentos_presupuestales.cdp_patronal && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="text-base">Aportes Patronales y Parafiscales (TP2)</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                        {[
                          { label: 'CDP', value: resultadoLiquidacion.documentos_presupuestales.cdp_patronal, color: 'bg-blue-100 dark:bg-blue-950' },
                          { label: 'RP', value: resultadoLiquidacion.documentos_presupuestales.rp_patronal, color: 'bg-purple-100 dark:bg-purple-950' },
                          { label: 'OP', value: resultadoLiquidacion.documentos_presupuestales.op_patronal, color: 'bg-indigo-100 dark:bg-indigo-950' },
                          { label: 'PP', value: resultadoLiquidacion.documentos_presupuestales.pp_patronal, color: 'bg-teal-100 dark:bg-teal-950' },
                        ].map(({ label, value, color }) => (
                          <div key={label} className={`${color} rounded-lg p-3 text-center`}>
                            <p className="text-xs text-muted-foreground font-medium">{label}</p>
                            <p className="text-base font-bold mt-1">{value || '—'}</p>
                          </div>
                        ))}
                      </div>
                    </CardContent>
                  </Card>
                )}

                {/* Parámetros Legales actualizados */}
                {resultadoLiquidacion.parametros_actualizados &&
                  Object.keys(resultadoLiquidacion.parametros_actualizados).length > 0 && (
                  <Card className="border-green-300 dark:border-green-700">
                    <CardHeader className="pb-2">
                      <CardTitle className="text-sm font-medium text-green-700 dark:text-green-400">
                        Parámetros Legales actualizados automáticamente
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="pt-0">
                      <ul className="space-y-1">
                        {Object.entries(resultadoLiquidacion.parametros_actualizados).map(
                          ([campo, { anterior, nuevo }]) => (
                            <li key={campo} className="flex items-center gap-2 text-sm">
                              <span className="text-green-600 dark:text-green-400 font-medium">✓</span>
                              <span className="text-muted-foreground w-56">
                                {NOMBRES_PARAMETROS[campo] ?? campo}:
                              </span>
                              <span className="font-mono">
                                ${anterior.toLocaleString('es-CO')}
                              </span>
                              <span className="text-muted-foreground">→</span>
                              <span className="font-mono font-semibold">
                                ${nuevo.toLocaleString('es-CO')}
                              </span>
                            </li>
                          ),
                        )}
                      </ul>
                    </CardContent>
                  </Card>
                )}

                {/* Advertencias */}
                {resultadoLiquidacion.advertencias.length > 0 && (
                  <Card className="border-amber-300">
                    <CardContent className="pt-4">
                      <p className="text-sm font-medium text-amber-600 mb-2">Advertencias:</p>
                      <ul className="list-disc list-inside text-sm text-muted-foreground space-y-1">
                        {resultadoLiquidacion.advertencias.map((adv, i) => (
                          <li key={i}>{adv}</li>
                        ))}
                      </ul>
                    </CardContent>
                  </Card>
                )}

                <div className="flex justify-end gap-3 pt-4">
                  <Button variant="outline" onClick={handleVolverLista}>
                    <List className="h-4 w-4 mr-2" />
                    Ver Lista de Retroactivos
                  </Button>
                  <Button
                    onClick={handleNuevo}
                    className="bg-nomin-accent-copper hover:bg-nomin-accent-copper/90 text-white"
                  >
                    <Plus className="h-4 w-4 mr-2" />
                    Nuevo Retroactivo
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      </> /* fin wizard */
      )}

      {/* Modal de detalle para retroactivos aplicados */}
      <RetroactivoDetalleModal
        simulacionId={detalleModalId}
        open={detalleModalId !== null}
        onOpenChange={(o) => { if (!o) { setDetalleModalId(null); setAutoShowCE(false); } }}
        autoShowCE={autoShowCE}
      />
    </div>
  );
};

export default RetroactivosPage;
