/**
 * PlanillasHelpers.tsx
 * Tipos, constantes y componentes auxiliares para la página de Planillas PILA N.
 * Gestión de correcciones por retroactivos salariales (Resolución 2388/2016).
 */
import React, { useState, useCallback, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  CheckCircle, Clock, AlertCircle, FileSpreadsheet,
  ThumbsUp, Download, Users, DollarSign, Building2,
  CalendarDays, CheckCheck, Loader2, RefreshCw, Info,
} from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
  DialogDescription,
} from '@/components/ui/dialog';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table';
import api from '@/services/api';
import { getTodayISO } from '@/utils/dateUtils';

// ---------------------------------------------------------------------------
// Tipos
// ---------------------------------------------------------------------------

type EstadoRetroactivo =
  | 'borrador' | 'simulando' | 'simulado' | 'revision'
  | 'aprobado' | 'aplicando' | 'aplicado' | 'cancelado' | 'error';

export type SimulacionRetroactivo = {
  id: number;
  nombre: string;
  tipo_aumento: string;
  descripcion?: string;
  fecha_desde: string;
  fecha_hasta: string;
  estado: EstadoRetroactivo;
  total_empleados: number;
  total_retroactivo: number;
  total_diferencia?: number;
  total_aportes?: number;
  total_deducciones_empleado?: number;
  meses_retroactivo?: number;
  porcentaje_aumento?: number;
  numero_decreto?: string;
  fecha_ejecucion?: string;
  fecha_aprobacion?: string;
  fecha_aplicacion?: string;
  cdp_numero?: string;
  rp_numero?: string;
  ce_numero?: number;
  ce_id?: number;
  created_at: string;
  detalles?: DetalleRetroactivo[];
};

export type DetalleRetroactivo = {
  id: number;
  empleado_id: number;
  empleado_codigo: string;
  empleado_nombre: string;
  salario_anterior: number;
  salario_nuevo: number;
  diferencia_mensual: number;
  meses_afectados: number;
  meses_retroactivo: number;
  total_retroactivo: number;
  // Deducciones empleado
  deduccion_salud: number;
  deduccion_pension: number;
  fsp_solidaridad: number;
  fsp_subsistencia: number;
  // Aportes patronales
  aporte_salud_patronal: number;
  aporte_pension_patronal: number;
  aporte_arl: number;
  aporte_caja: number;
  aporte_icbf: number;
  aporte_sena: number;
  aporte_esap: number;
  aporte_men: number;
  total_aportes_patronales: number;
  // Totales
  total_bruto: number;
  total_deducciones: number;
  total_neto: number;
  aplicado: boolean;
  fecha_aplicacion?: string;
};

// ---------------------------------------------------------------------------
// Constantes
// ---------------------------------------------------------------------------

export const TIPOS_RETROACTIVO_LABELS: Record<string, string> = {
  porcentaje_uniforme: 'Porcentaje Uniforme',
  aumento_smlmv: 'Aumento SMLMV',
  nivelacion: 'Nivelación Salarial',
  escala_grado: 'Escala/Grado',
  tabla_salarial: 'Tabla Salarial',
};

export const ESTADO_CONFIG: Record<
  EstadoRetroactivo,
  { label: string; color: string; icon: React.ElementType }
> = {
  borrador:  { label: 'Borrador',    color: 'bg-gray-100 text-gray-800 border-gray-300 dark:bg-gray-800 dark:text-gray-200 dark:border-gray-600', icon: Clock },
  simulando: { label: 'Simulando',   color: 'bg-yellow-100 text-yellow-800 border-yellow-300 dark:bg-yellow-900/40 dark:text-yellow-300 dark:border-yellow-700', icon: Clock },
  simulado:  { label: 'Simulado',    color: 'bg-blue-100 text-blue-800 border-blue-300 dark:bg-blue-900/40 dark:text-blue-300 dark:border-blue-700', icon: CheckCircle },
  revision:  { label: 'En Revisión', color: 'bg-orange-100 text-orange-800 border-orange-300 dark:bg-orange-900/40 dark:text-orange-300 dark:border-orange-700', icon: Clock },
  aprobado:  { label: 'Aprobado',    color: 'bg-nomin-accent-copper/10 text-blue-800 border-blue-300 dark:text-blue-200 dark:border-blue-700', icon: ThumbsUp },
  aplicando: { label: 'Aplicando',   color: 'bg-yellow-100 text-yellow-800 border-yellow-300 dark:bg-yellow-900/40 dark:text-yellow-300 dark:border-yellow-700', icon: Clock },
  aplicado:  { label: 'Liquidado',   color: 'bg-green-100 text-green-800 border-green-300 dark:bg-green-900/40 dark:text-green-300 dark:border-green-700', icon: CheckCircle },
  cancelado: { label: 'Cancelado',   color: 'bg-red-100 text-red-800 border-red-300 dark:bg-red-900/40 dark:text-red-300 dark:border-red-700', icon: AlertCircle },
  error:     { label: 'Error',       color: 'bg-red-100 text-red-800 border-red-300 dark:bg-red-900/40 dark:text-red-300 dark:border-red-700', icon: AlertCircle },
};

export const OPERADORES_PILA = [
  { value: 'asopagos', label: 'Asopagos' },
  { value: 'soi', label: 'SOI (Bancolombia)' },
  { value: 'mi_planilla', label: 'Mi Planilla' },
  { value: 'aportes_en_linea', label: 'Aportes en Línea' },
  { value: 'simple', label: 'Simple' },
  { value: 'otro', label: 'Otro' },
] as const;

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

export function formatMoney(value: number | string | undefined | null): string {
  const n = typeof value === 'string' ? parseFloat(value) : (value ?? 0);
  if (isNaN(n)) return '$ 0';
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(n);
}

export function formatDate(dateStr?: string | null): string {
  if (!dateStr) return '—';
  try {
    const [year, month, day] = dateStr.split('-');
    return `${day}/${month}/${year}`;
  } catch {
    return dateStr;
  }
}

/**
 * Genera la lista de períodos (YYYY-MM) entre fecha_desde y fecha_hasta.
 */
export function generarPeriodos(fechaDesde: string, fechaHasta: string): string[] {
  const periodos: string[] = [];
  const [anioD, mesD] = fechaDesde.split('-').map(Number);
  const [anioH, mesH] = fechaHasta.split('-').map(Number);

  let anio = anioD;
  let mes = mesD;

  while (anio < anioH || (anio === anioH && mes <= mesH)) {
    periodos.push(`${anio}-${String(mes).padStart(2, '0')}`);
    mes++;
    if (mes > 12) {
      mes = 1;
      anio++;
    }
  }
  return periodos;
}

function escapeCsvField(value: string | number): string {
  const str = String(value);
  if (str.includes(',') || str.includes('"') || str.includes('\n')) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function exportResumenCsv(simulaciones: SimulacionRetroactivo[]): void {
  const headers = [
    'ID', 'Nombre', 'Tipo', 'Período Desde', 'Período Hasta',
    'Empleados', 'Total Diferencia', 'Total Aportes', 'Total Retroactivo',
    'Estado', 'CDP', 'RP', 'Fecha Creación',
  ];
  const rows = simulaciones.map((s) => [
    s.id,
    escapeCsvField(s.nombre || ''),
    escapeCsvField(TIPOS_RETROACTIVO_LABELS[s.tipo_aumento] ?? s.tipo_aumento),
    formatDate(s.fecha_desde),
    formatDate(s.fecha_hasta),
    s.total_empleados,
    s.total_diferencia ?? 0,
    s.total_aportes ?? 0,
    s.total_retroactivo,
    ESTADO_CONFIG[s.estado]?.label ?? s.estado,
    s.cdp_numero ?? '',
    s.rp_numero ?? '',
    formatDate(s.created_at),
  ]);

  const csv = [
    headers.map(escapeCsvField).join(','),
    ...rows.map((r) => r.map(escapeCsvField).join(',')),
  ].join('\n');

  const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `planillas_pila_n_${getTodayISO()}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

// ---------------------------------------------------------------------------
// Componente: EstadoBadge
// ---------------------------------------------------------------------------

export const EstadoBadge: React.FC<{ estado: EstadoRetroactivo }> = ({ estado }) => {
  const cfg = ESTADO_CONFIG[estado];
  if (!cfg) return <span className="text-sm text-gray-500">{estado}</span>;
  const Icon = cfg.icon;
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-xs font-medium ${cfg.color}`}
    >
      <Icon className="w-3 h-3" />
      {cfg.label}
    </span>
  );
};

// ---------------------------------------------------------------------------
// Modal: Detalle PILA con desglose de aportes por subsistema
// ---------------------------------------------------------------------------

export type DetalleModalProps = {
  simulacion: SimulacionRetroactivo | null;
  onClose: () => void;
};

export const DetalleModal: React.FC<DetalleModalProps> = ({ simulacion, onClose }) => {
  const { data: detalle, isLoading } = useQuery({
    queryKey: ['nomina', 'planilla-pila-detalle', simulacion?.id],
    queryFn: async () => {
      const res = await api.get(`/nomina/retroactivos/simulaciones/${simulacion!.id}/`);
      return res.data as SimulacionRetroactivo;
    },
    enabled: !!simulacion?.id,
  });

  if (!simulacion) return null;

  const detalles = detalle?.detalles ?? [];

  return (
    <Dialog open={!!simulacion} onOpenChange={() => onClose()}>
      <DialogContent className="max-w-5xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="text-blue-800 dark:text-blue-200 flex items-center gap-2">
            <FileSpreadsheet className="w-5 h-5" />
            Detalle Aportes – {simulacion.nombre || `Retroactivo #${simulacion.id}`}
          </DialogTitle>
          <DialogDescription>
            Desglose de diferencias de seguridad social por empleado para planilla PILA N
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {/* Resumen general */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 bg-nomin-accent-copper/10 rounded-lg p-4">
            <div>
              <p className="text-xs text-nomin-accent-copper font-medium uppercase">Tipo aumento</p>
              <p className="text-sm font-semibold text-blue-900 dark:text-blue-100">
                {TIPOS_RETROACTIVO_LABELS[simulacion.tipo_aumento] ?? simulacion.tipo_aumento}
              </p>
            </div>
            <div>
              <p className="text-xs text-nomin-accent-copper font-medium uppercase">Estado</p>
              <EstadoBadge estado={simulacion.estado} />
            </div>
            <div>
              <p className="text-xs text-nomin-accent-copper font-medium uppercase">Período</p>
              <p className="text-sm font-semibold text-blue-900 dark:text-blue-100">
                {formatDate(simulacion.fecha_desde)} – {formatDate(simulacion.fecha_hasta)}
              </p>
            </div>
            <div>
              <p className="text-xs text-nomin-accent-copper font-medium uppercase">Empleados</p>
              <p className="text-sm font-semibold text-blue-900 dark:text-blue-100">{simulacion.total_empleados}</p>
            </div>
            {simulacion.porcentaje_aumento && (
              <div>
                <p className="text-xs text-nomin-accent-copper font-medium uppercase">% Aumento</p>
                <p className="text-sm font-semibold text-blue-900 dark:text-blue-100">{simulacion.porcentaje_aumento}%</p>
              </div>
            )}
            {simulacion.numero_decreto && (
              <div>
                <p className="text-xs text-nomin-accent-copper font-medium uppercase">Decreto</p>
                <p className="text-sm font-semibold text-blue-900 dark:text-blue-100">{simulacion.numero_decreto}</p>
              </div>
            )}
            <div>
              <p className="text-xs text-nomin-accent-copper font-medium uppercase">Total retroactivo</p>
              <p className="text-lg font-bold text-green-700 dark:text-green-400">
                {formatMoney(simulacion.total_retroactivo)}
              </p>
            </div>
            {simulacion.total_aportes != null && (
              <div>
                <p className="text-xs text-nomin-accent-copper font-medium uppercase">Total aportes patronales</p>
                <p className="text-lg font-bold text-indigo-700 dark:text-indigo-300">
                  {formatMoney(simulacion.total_aportes)}
                </p>
              </div>
            )}
          </div>

          {/* Tabla de detalles por empleado con aportes */}
          <div>
            <h3 className="text-sm font-semibold text-blue-800 dark:text-blue-200 mb-2 flex items-center gap-1.5">
              <Users className="w-4 h-4" />
              Desglose por empleado — Diferencias de aportes a seguridad social
            </h3>
            {isLoading ? (
              <div className="text-center py-8 text-nomin-accent-copper">
                <div className="inline-block h-6 w-6 animate-spin rounded-full border-4 border-blue-500 border-r-transparent mb-2" />
                <p>Cargando detalles...</p>
              </div>
            ) : detalles.length === 0 ? (
              <p className="text-sm text-gray-500 text-center py-4">Sin detalles disponibles</p>
            ) : (
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow className="bg-nomin-accent-copper/10 text-[11px]">
                      <TableHead className="text-nomina-text whitespace-nowrap">Empleado</TableHead>
                      <TableHead className="text-nomina-text text-right whitespace-nowrap">IBC Anterior</TableHead>
                      <TableHead className="text-nomina-text text-right whitespace-nowrap">IBC Nuevo</TableHead>
                      <TableHead className="text-nomina-text text-right whitespace-nowrap">Δ Salud</TableHead>
                      <TableHead className="text-nomina-text text-right whitespace-nowrap">Δ Pensión</TableHead>
                      <TableHead className="text-nomina-text text-right whitespace-nowrap">Δ ARL</TableHead>
                      <TableHead className="text-nomina-text text-right whitespace-nowrap">Δ CCF</TableHead>
                      <TableHead className="text-nomina-text text-right whitespace-nowrap">Δ SENA</TableHead>
                      <TableHead className="text-nomina-text text-right whitespace-nowrap">Δ ICBF</TableHead>
                      <TableHead className="text-nomina-text text-right whitespace-nowrap font-semibold">Total Neto</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {detalles.map((d) => (
                      <TableRow key={d.id} className="hover:bg-nomin-accent-copper/5 text-xs">
                        <TableCell className="font-medium whitespace-nowrap">
                          <div>{d.empleado_nombre}</div>
                          <div className="text-[10px] text-gray-400 dark:text-gray-500">{d.empleado_codigo}</div>
                        </TableCell>
                        <TableCell className="text-right font-mono">{formatMoney(d.salario_anterior)}</TableCell>
                        <TableCell className="text-right font-mono font-semibold text-blue-700 dark:text-blue-300">{formatMoney(d.salario_nuevo)}</TableCell>
                        <TableCell className="text-right font-mono">{formatMoney(d.deduccion_salud + d.aporte_salud_patronal)}</TableCell>
                        <TableCell className="text-right font-mono">{formatMoney(d.deduccion_pension + d.aporte_pension_patronal)}</TableCell>
                        <TableCell className="text-right font-mono">{formatMoney(d.aporte_arl)}</TableCell>
                        <TableCell className="text-right font-mono">{formatMoney(d.aporte_caja)}</TableCell>
                        <TableCell className="text-right font-mono">{formatMoney(d.aporte_sena)}</TableCell>
                        <TableCell className="text-right font-mono">{formatMoney(d.aporte_icbf)}</TableCell>
                        <TableCell className="text-right font-mono font-semibold text-green-700 dark:text-green-400">{formatMoney(d.total_neto)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

// ---------------------------------------------------------------------------
// Modal: Generar Archivo Plano PILA N
// ---------------------------------------------------------------------------

export type GenerarPILAModalProps = {
  simulacion: SimulacionRetroactivo | null;
  onClose: () => void;
};

export const GenerarPILAModal: React.FC<GenerarPILAModalProps> = ({ simulacion, onClose }) => {
  const [periodoCorregido, setPeriodoCorregido] = useState('');
  const [numeroPlanilla, setNumeroPlanilla] = useState('');
  const [fechaPago, setFechaPago] = useState('');
  const [operador, setOperador] = useState('');
  const [isGenerando, setIsGenerando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!simulacion) return null;

  const periodos = generarPeriodos(simulacion.fecha_desde, simulacion.fecha_hasta);
  const canSubmit = periodoCorregido && numeroPlanilla.trim() && fechaPago && operador;

  const handleGenerar = async () => {
    if (!canSubmit) return;
    setIsGenerando(true);
    setError(null);

    try {
      const response = await api.post(
        `/nomina/retroactivos/simulaciones/${simulacion.id}/generar-archivo-pila/`,
        {
          periodo_corregido: periodoCorregido,
          numero_planilla_asociada: numeroPlanilla.trim(),
          fecha_pago_asociada: fechaPago,
        },
        { responseType: 'blob' },
      );

      // Descargar el archivo
      const blob = new Blob([response.data], { type: 'text/plain;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      const contentDisposition = response.headers['content-disposition'] || '';
      const filenameMatch = contentDisposition.match(/filename="(.+)"/);
      a.download = filenameMatch?.[1] || `PILA_N_${periodoCorregido}_${simulacion.id}.txt`;
      a.click();
      URL.revokeObjectURL(url);
      onClose();
    } catch (err: unknown) {
      if (err && typeof err === 'object' && 'response' in err) {
        const axiosErr = err as { response?: { data?: Blob | Record<string, string> } };
        if (axiosErr.response?.data instanceof Blob) {
          const text = await axiosErr.response.data.text();
          try {
            const json = JSON.parse(text);
            setError(Object.values(json).flat().join('. '));
          } catch {
            setError(text);
          }
        } else if (axiosErr.response?.data) {
          setError(Object.values(axiosErr.response.data).flat().join('. '));
        }
      } else {
        setError('Error al generar el archivo PILA.');
      }
    } finally {
      setIsGenerando(false);
    }
  };

  return (
    <Dialog open={!!simulacion} onOpenChange={() => onClose()}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle className="text-blue-800 dark:text-blue-200 flex items-center gap-2">
            <Download className="w-5 h-5" />
            Generar Archivo Plano PILA N
          </DialogTitle>
          <DialogDescription>
            Archivo de corrección para {simulacion.nombre || `Retroactivo #${simulacion.id}`}.
            El archivo pipe-separated se carga en el portal del operador PILA.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-2">
          {/* Resumen rápido */}
          <div className="bg-nomin-accent-copper/10 rounded-lg p-3 text-sm">
            <div className="flex justify-between">
              <span className="text-nomin-accent-copper">Empleados:</span>
              <span className="font-semibold text-blue-900 dark:text-blue-100">{simulacion.total_empleados}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-nomin-accent-copper">Total retroactivo:</span>
              <span className="font-semibold text-green-700 dark:text-green-400">{formatMoney(simulacion.total_retroactivo)}</span>
            </div>
          </div>

          {/* Período a corregir */}
          <div className="space-y-1.5">
            <Label htmlFor="periodo" className="text-sm font-medium">
              Período a corregir <span className="text-red-500">*</span>
            </Label>
            <Select value={periodoCorregido} onValueChange={setPeriodoCorregido}>
              <SelectTrigger id="periodo" className="border-nomin-accent-copper/30">
                <SelectValue placeholder="Seleccione período..." />
              </SelectTrigger>
              <SelectContent>
                {periodos.map((p) => (
                  <SelectItem key={p} value={p}>{p}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <p className="text-[11px] text-gray-500 dark:text-gray-400">
              Se genera un archivo por período. Para múltiples meses, genere uno para cada mes.
            </p>
          </div>

          {/* Número planilla original */}
          <div className="space-y-1.5">
            <Label htmlFor="numPlanilla" className="text-sm font-medium">
              N.° planilla original <span className="text-red-500">*</span>
            </Label>
            <Input
              id="numPlanilla"
              placeholder="Ej: 36189234"
              value={numeroPlanilla}
              onChange={(e) => setNumeroPlanilla(e.target.value)}
              className="border-nomin-accent-copper/30"
            />
            <p className="text-[11px] text-gray-500 dark:text-gray-400">
              Número de la planilla PILA pagada originalmente para este período.
            </p>
          </div>

          {/* Fecha de pago original */}
          <div className="space-y-1.5">
            <Label htmlFor="fechaPago" className="text-sm font-medium">
              Fecha pago planilla original <span className="text-red-500">*</span>
            </Label>
            <Input
              id="fechaPago"
              type="date"
              value={fechaPago}
              onChange={(e) => setFechaPago(e.target.value)}
              className="border-nomin-accent-copper/30"
            />
          </div>

          {/* Operador PILA */}
          <div className="space-y-1.5">
            <Label htmlFor="operador" className="text-sm font-medium">
              Operador PILA <span className="text-red-500">*</span>
            </Label>
            <Select value={operador} onValueChange={setOperador}>
              <SelectTrigger id="operador" className="border-nomin-accent-copper/30">
                <SelectValue placeholder="Seleccione operador..." />
              </SelectTrigger>
              <SelectContent>
                {OPERADORES_PILA.map((op) => (
                  <SelectItem key={op.value} value={op.value}>{op.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <p className="text-[11px] text-gray-500 dark:text-gray-400">
              La planilla N debe presentarse por el mismo operador que procesó la original.
            </p>
          </div>

          {error && (
            <div className="rounded-md bg-red-50 dark:bg-red-950/40 p-3 text-sm text-red-700 dark:text-red-400 border border-red-200 dark:border-red-800">
              <AlertCircle className="inline w-4 h-4 mr-1" />
              {error}
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={isGenerando}>
            Cancelar
          </Button>
          <Button
            onClick={handleGenerar}
            disabled={!canSubmit || isGenerando}
            className="bg-blue-700 hover:bg-blue-800"
          >
            {isGenerando ? (
              <>
                <div className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white border-r-transparent mr-2" />
                Generando...
              </>
            ) : (
              <>
                <Download className="w-4 h-4 mr-1" />
                Generar y Descargar
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// ---------------------------------------------------------------------------
// Lógica de días hábiles (festivos colombianos Ley 51/1983 + Ley Emiliani)
// ---------------------------------------------------------------------------

/** Calcula la fecha de Pascua para un año dado (algoritmo de Gauss). */
function calcularPascua(year: number): Date {
  const a = year % 19;
  const b = Math.floor(year / 100);
  const c = year % 100;
  const d = Math.floor(b / 4);
  const e = b % 4;
  const f = Math.floor((b + 8) / 25);
  const g = Math.floor((b - f + 1) / 3);
  const h = (19 * a + b - d - g + 15) % 30;
  const i = Math.floor(c / 4);
  const k = c % 4;
  const l = (32 + 2 * e + 2 * i - h - k) % 7;
  const m = Math.floor((a + 11 * h + 22 * l) / 451);
  const month = Math.floor((h + l - 7 * m + 114) / 31);
  const day = ((h + l - 7 * m + 114) % 31) + 1;
  return new Date(year, month - 1, day);
}

/** Traslada una fecha al siguiente lunes (Ley Emiliani). */
function trasladarLunes(fecha: Date): Date {
  const dow = fecha.getDay(); // 0=dom, 1=lun
  if (dow === 1) return new Date(fecha);
  const diff = dow === 0 ? 1 : 8 - dow;
  return new Date(fecha.getFullYear(), fecha.getMonth(), fecha.getDate() + diff);
}

/** Suma días a una fecha sin mutar el objeto original. */
function sumarDias(fecha: Date, dias: number): Date {
  return new Date(fecha.getFullYear(), fecha.getMonth(), fecha.getDate() + dias);
}

/**
 * Devuelve el Set de timestamps (UTC midnight) de todos los festivos colombianos
 * para el año dado (Ley 51/1983 + festivos móviles relativos a Pascua).
 */
export function getFestivosColombiaAnio(year: number): Set<number> {
  const festivos: Date[] = [];
  const add = (d: Date) => festivos.push(new Date(d.getFullYear(), d.getMonth(), d.getDate()));

  // Fijos (no trasladables)
  add(new Date(year, 0, 1));   // Año Nuevo
  add(new Date(year, 4, 1));   // Día del Trabajo
  add(new Date(year, 6, 20));  // Independencia
  add(new Date(year, 7, 7));   // Batalla de Boyacá
  add(new Date(year, 11, 8));  // Inmaculada
  add(new Date(year, 11, 25)); // Navidad

  // Trasladables al siguiente lunes (Ley Emiliani)
  add(trasladarLunes(new Date(year, 0, 6)));   // Reyes Magos
  add(trasladarLunes(new Date(year, 2, 19)));  // San José
  add(trasladarLunes(new Date(year, 5, 29)));  // San Pedro y San Pablo
  add(trasladarLunes(new Date(year, 7, 15)));  // Asunción
  add(trasladarLunes(new Date(year, 9, 12)));  // Día de la Raza
  add(trasladarLunes(new Date(year, 10, 1)));  // Todos los Santos
  add(trasladarLunes(new Date(year, 10, 11))); // Independencia de Cartagena

  // Relativos a Pascua
  const pascua = calcularPascua(year);
  add(sumarDias(pascua, -3));  // Jueves Santo
  add(sumarDias(pascua, -2));  // Viernes Santo
  // Móviles trasladables:
  add(trasladarLunes(sumarDias(pascua, 39)));  // Ascensión
  add(trasladarLunes(sumarDias(pascua, 60)));  // Corpus Christi
  add(trasladarLunes(sumarDias(pascua, 68)));  // Sagrado Corazón

  return new Set(festivos.map((f) => f.getTime()));
}

/**
 * Devuelve `true` si la fecha es día hábil (no es sábado, domingo ni festivo colombiano).
 */
export function esDiaHabil(fecha: Date, festivosSet?: Set<number>): boolean {
  const dow = fecha.getDay();
  if (dow === 0 || dow === 6) return false;
  const set = festivosSet ?? getFestivosColombiaAnio(fecha.getFullYear());
  return !set.has(new Date(fecha.getFullYear(), fecha.getMonth(), fecha.getDate()).getTime());
}

/**
 * Retorna el siguiente día hábil POSTERIOR a la fecha dada (no incluye la fecha misma).
 */
export function siguienteDiaHabil(fecha: Date): Date {
  let siguiente = sumarDias(fecha, 1);
  // Cargar festivos para los años que pueda cruzar
  const festivosAnio = getFestivosColombiaAnio(siguiente.getFullYear());
  let anioCache = siguiente.getFullYear();

  let guard = 0;
  while (!esDiaHabil(siguiente, siguiente.getFullYear() !== anioCache
    ? getFestivosColombiaAnio(siguiente.getFullYear())
    : festivosAnio) && guard < 20) {
    siguiente = sumarDias(siguiente, 1);
    guard++;
  }
  return siguiente;
}

/**
 * Calcula N fechas de pago escalonadas (una por período), cada una en el siguiente
 * día hábil de la anterior, comenzando desde `base` (inclusive si es hábil, si no avanza).
 */
export function calcularFechasPago(base: Date, numPeriodos: number): string[] {
  const fechas: string[] = [];
  let cursor = new Date(base.getFullYear(), base.getMonth(), base.getDate());

  // Si la fecha base no es hábil, avanzar al siguiente hábil
  if (!esDiaHabil(cursor)) {
    cursor = siguienteDiaHabil(sumarDias(cursor, -1));
  }

  for (let i = 0; i < numPeriodos; i++) {
    if (i === 0) {
      fechas.push(toISODate(cursor));
    } else {
      cursor = siguienteDiaHabil(cursor);
      fechas.push(toISODate(cursor));
    }
  }
  return fechas;
}

function toISODate(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

function displayPeriodo(periodo: string): string {
  const [anio, mes] = periodo.split('-');
  const meses = [
    'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
  ];
  return `${meses[parseInt(mes, 10) - 1]} ${anio}`;
}

// ---------------------------------------------------------------------------
// Tipos para gestión de pagos PILA N
// ---------------------------------------------------------------------------

export type EstadoPeriodoPILA = 'pendiente' | 'generando' | 'generada' | 'pagada';

export type RowPlanillaN = {
  periodo: string;         // 'YYYY-MM'
  display: string;         // 'Enero 2025'
  fechaPago: string;       // 'YYYY-MM-DD' — editable
  numeroPlanilla: string;  // número planilla original
  estado: EstadoPeriodoPILA;
  totalAportes: number;    // estimado = total_aportes / n_periodos
};

// ---------------------------------------------------------------------------
// Export CSV ASOPAGOS
// ---------------------------------------------------------------------------

/**
 * Exporta CSV con formato para operador ASOPAGOS.
 * Columnas: Periodo, Nro Planilla Original, Fecha Pago, Total Aportes, Estado
 */
export function exportarCsvAsopagos(
  planillas: RowPlanillaN[],
  retroactivoNombre: string,
): void {
  const headers = [
    'Periodo', 'Mes', 'Nro Planilla Original', 'Fecha Pago PILA N',
    'Total Aportes', 'Estado',
  ];
  const rows = planillas.map((p) => [
    escapeCsvField(p.periodo),
    escapeCsvField(p.display),
    escapeCsvField(p.numeroPlanilla || ''),
    escapeCsvField(p.fechaPago),
    p.totalAportes,
    escapeCsvField(p.estado === 'pagada' ? 'PAGADA' : p.estado === 'generada' ? 'GENERADA' : 'PENDIENTE'),
  ]);

  const csv = [
    headers.map(escapeCsvField).join(','),
    ...rows.map((r) => r.map(escapeCsvField).join(',')),
  ].join('\n');

  const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  const nombreSafe = retroactivoNombre.replace(/[^a-zA-Z0-9_-]/g, '_').substring(0, 30);
  a.download = `ASOPAGOS_PILA_N_${nombreSafe}_${getTodayISO()}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

// ---------------------------------------------------------------------------
// Modal: Gestionar Pagos PILA N (múltiples períodos)
// ---------------------------------------------------------------------------

const BADGE_ESTADO: Record<EstadoPeriodoPILA, { label: string; cls: string }> = {
  pendiente: { label: 'Pendiente', cls: 'bg-yellow-100 text-yellow-800 border-yellow-300 dark:bg-yellow-900/30 dark:text-yellow-300 dark:border-yellow-700' },
  generando: { label: 'Generando…', cls: 'bg-blue-100 text-blue-800 border-blue-300 dark:bg-blue-900/40 dark:text-blue-300' },
  generada:  { label: 'Archivo OK', cls: 'bg-indigo-100 text-indigo-800 border-indigo-300 dark:bg-indigo-900/40 dark:text-indigo-300' },
  pagada:    { label: 'Pagada', cls: 'bg-green-100 text-green-800 border-green-300 dark:bg-green-900/40 dark:text-green-300' },
};

export type GestionarPagosPILANModalProps = {
  simulacion: SimulacionRetroactivo | null;
  onClose: () => void;
};

export const GestionarPagosPILANModal: React.FC<GestionarPagosPILANModalProps> = ({
  simulacion,
  onClose,
}) => {
  const [operadorGlobal, setOperadorGlobal] = useState('asopagos');
  const [rows, setRows] = useState<RowPlanillaN[]>([]);
  const [errorGlobal, setErrorGlobal] = useState<string | null>(null);
  const [generandoTodos, setGenerandoTodos] = useState(false);

  // Inicializar filas cuando se abre el modal
  useEffect(() => {
    if (!simulacion) return;
    const periodos = generarPeriodos(simulacion.fecha_desde, simulacion.fecha_hasta);
    const numPeriodos = periodos.length;
    // Fecha base: hoy
    const hoy = new Date();
    const fechasPago = calcularFechasPago(hoy, numPeriodos);
    const aportePorPeriodo = simulacion.total_aportes
      ? simulacion.total_aportes / numPeriodos
      : (simulacion.total_retroactivo * 0.3) / numPeriodos; // estimado 30% si no hay dato

    setRows(
      periodos.map((p, i) => ({
        periodo: p,
        display: displayPeriodo(p),
        fechaPago: fechasPago[i],
        numeroPlanilla: '',
        estado: 'pendiente',
        totalAportes: aportePorPeriodo,
      })),
    );
    setErrorGlobal(null);
  }, [simulacion]);

  const updateRow = useCallback(<K extends keyof RowPlanillaN>(
    index: number,
    key: K,
    value: RowPlanillaN[K],
  ) => {
    setRows((prev) => prev.map((r, i) => i === index ? { ...r, [key]: value } : r));
  }, []);

  /** Descarga el archivo PILA N para un período y actualiza el estado de la fila. */
  const generarUnArchivo = useCallback(async (index: number, row: RowPlanillaN) => {
    if (!simulacion) return;
    updateRow(index, 'estado', 'generando');
    setErrorGlobal(null);

    try {
      const response = await api.post(
        `/nomina/retroactivos/simulaciones/${simulacion.id}/generar-archivo-pila/`,
        {
          periodo_corregido: row.periodo,
          numero_planilla_asociada: row.numeroPlanilla.trim() || `PILAN-${row.periodo}`,
          fecha_pago_asociada: row.fechaPago,
        },
        { responseType: 'blob' },
      );

      const blob = new Blob([response.data], { type: 'text/plain;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      const cdHeader = (response.headers as Record<string, string>)['content-disposition'] || '';
      const match = cdHeader.match(/filename="(.+)"/);
      a.download = match?.[1] || `PILA_N_${row.periodo}_${simulacion.id}.txt`;
      a.click();
      URL.revokeObjectURL(url);

      updateRow(index, 'estado', 'generada');
    } catch (err: unknown) {
      updateRow(index, 'estado', 'pendiente');
      let msg = `Error generando ${row.display}.`;
      if (err && typeof err === 'object' && 'response' in err) {
        const axErr = err as { response?: { data?: Blob | Record<string, string> } };
        if (axErr.response?.data instanceof Blob) {
          try {
            const text = await axErr.response.data.text();
            const json = JSON.parse(text);
            msg = Object.values(json).flat().join('. ');
          } catch {
            // mantener msg genérico
          }
        } else if (axErr.response?.data) {
          msg = Object.values(axErr.response.data).flat().join('. ');
        }
      }
      setErrorGlobal(msg);
    }
  }, [simulacion, updateRow]);

  /** Descarga todos los archivos pendientes (secuencialmente con 300ms de pausa). */
  const generarTodos = useCallback(async () => {
    setGenerandoTodos(true);
    setErrorGlobal(null);
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      if (row.estado === 'pagada') continue; // saltar ya pagadas
      await generarUnArchivo(i, row);
      // Pausa para no saturar el navegador/servidor
      if (i < rows.length - 1) {
        await new Promise<void>((r) => setTimeout(r, 350));
      }
    }
    setGenerandoTodos(false);
  }, [rows, generarUnArchivo]);

  /** Recalcula fechas de pago a partir de la fecha de la fila editada. */
  const recalcularFechasDesde = useCallback((fromIndex: number, fechaBase: string) => {
    const base = new Date(fechaBase + 'T12:00:00');
    setRows((prev) => {
      const updated = [...prev];
      let cursor = base;
      for (let i = fromIndex; i < updated.length; i++) {
        if (i === fromIndex) {
          updated[i] = { ...updated[i], fechaPago: fechaBase };
        } else {
          cursor = siguienteDiaHabil(cursor);
          updated[i] = { ...updated[i], fechaPago: toISODate(cursor) };
        }
        cursor = new Date(updated[i].fechaPago + 'T12:00:00');
      }
      return updated;
    });
  }, []);

  if (!simulacion) return null;

  const totalAportes = rows.reduce((acc, r) => acc + r.totalAportes, 0);
  const pendientes = rows.filter((r) => r.estado !== 'pagada').length;
  const todasGeneradas = rows.every((r) => r.estado === 'generada' || r.estado === 'pagada');

  return (
    <Dialog open={!!simulacion} onOpenChange={() => onClose()}>
      <DialogContent className="max-w-5xl max-h-[92vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="text-blue-800 dark:text-blue-200 flex items-center gap-2">
            <CalendarDays className="w-5 h-5 text-blue-600" />
            Gestión de Pagos — Planillas PILA N
          </DialogTitle>
          <DialogDescription>
            {simulacion.nombre || `Retroactivo #${simulacion.id}`} · {rows.length} período{rows.length !== 1 ? 's' : ''}
          </DialogDescription>
        </DialogHeader>

        {/* Resumen */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 bg-blue-50 dark:bg-blue-950/30 rounded-lg p-4 border border-blue-200 dark:border-blue-800">
          <div>
            <p className="text-[11px] text-blue-600 dark:text-blue-400 font-medium uppercase tracking-wide">Retroactivo</p>
            <p className="text-sm font-semibold text-blue-900 dark:text-blue-100 truncate">{simulacion.nombre}</p>
          </div>
          <div>
            <p className="text-[11px] text-blue-600 dark:text-blue-400 font-medium uppercase tracking-wide">Período</p>
            <p className="text-sm font-semibold text-blue-900 dark:text-blue-100">
              {formatDate(simulacion.fecha_desde)} – {formatDate(simulacion.fecha_hasta)}
            </p>
          </div>
          <div>
            <p className="text-[11px] text-blue-600 dark:text-blue-400 font-medium uppercase tracking-wide">Total aportes</p>
            <p className="text-sm font-bold text-indigo-700 dark:text-indigo-300">
              {formatMoney(simulacion.total_aportes ?? totalAportes)}
            </p>
          </div>
          <div>
            <p className="text-[11px] text-blue-600 dark:text-blue-400 font-medium uppercase tracking-wide">Pendientes</p>
            <p className="text-sm font-bold text-yellow-700 dark:text-yellow-300">{pendientes} / {rows.length}</p>
          </div>
        </div>

        {/* Aviso días hábiles */}
        <div className="flex items-start gap-2 rounded-md bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 px-3 py-2 text-xs text-amber-800 dark:text-amber-300">
          <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
          <span>
            Las fechas de pago se calculan automáticamente como días hábiles escalonados (festivos colombianos Ley 51/1983).
            Al editar una fecha, los períodos siguientes se recalculan. Los fines de semana y festivos se saltan automáticamente.
          </span>
        </div>

        {/* Operador global */}
        <div className="flex items-center gap-3">
          <Label className="text-sm font-medium whitespace-nowrap">Operador PILA (todos):</Label>
          <Select value={operadorGlobal} onValueChange={setOperadorGlobal}>
            <SelectTrigger className="w-52 border-nomin-accent-copper/30 h-8 text-sm">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {OPERADORES_PILA.map((op) => (
                <SelectItem key={op.value} value={op.value}>{op.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <span className="text-[11px] text-gray-500 dark:text-gray-400">
            La planilla N debe presentarse por el mismo operador que procesó la planilla original.
          </span>
        </div>

        {/* Tabla de períodos */}
        <div className="overflow-x-auto rounded-md border border-blue-200 dark:border-blue-800">
          <Table>
            <TableHeader>
              <TableRow className="bg-blue-50 dark:bg-blue-950/40">
                <TableHead className="text-xs text-blue-800 dark:text-blue-300 whitespace-nowrap">#</TableHead>
                <TableHead className="text-xs text-blue-800 dark:text-blue-300 whitespace-nowrap">Período</TableHead>
                <TableHead className="text-xs text-blue-800 dark:text-blue-300 text-right whitespace-nowrap">Aportes est.</TableHead>
                <TableHead className="text-xs text-blue-800 dark:text-blue-300 whitespace-nowrap">N.° Planilla Original</TableHead>
                <TableHead className="text-xs text-blue-800 dark:text-blue-300 whitespace-nowrap">Fecha de Pago PILA N</TableHead>
                <TableHead className="text-xs text-blue-800 dark:text-blue-300 whitespace-nowrap">Estado</TableHead>
                <TableHead className="text-xs text-blue-800 dark:text-blue-300 text-center whitespace-nowrap">Acciones</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((row, idx) => {
                const cfg = BADGE_ESTADO[row.estado];
                const fechaNoHabil = row.fechaPago
                  ? !esDiaHabil(new Date(row.fechaPago + 'T12:00:00'))
                  : false;
                return (
                  <TableRow
                    key={row.periodo}
                    className={row.estado === 'pagada'
                      ? 'opacity-60 bg-green-50/50 dark:bg-green-950/20'
                      : 'hover:bg-blue-50/40 dark:hover:bg-blue-950/20'}
                  >
                    <TableCell className="text-xs font-medium text-gray-500">{idx + 1}</TableCell>
                    <TableCell className="text-sm font-semibold text-blue-900 dark:text-blue-100 whitespace-nowrap">
                      {row.display}
                    </TableCell>
                    <TableCell className="text-right font-mono text-xs text-gray-700 dark:text-gray-300 whitespace-nowrap">
                      {formatMoney(row.totalAportes)}
                    </TableCell>
                    <TableCell>
                      <Input
                        placeholder="Ej: 36189234"
                        value={row.numeroPlanilla}
                        onChange={(e) => updateRow(idx, 'numeroPlanilla', e.target.value)}
                        disabled={row.estado === 'pagada' || row.estado === 'generando'}
                        className="h-7 text-xs w-32 border-nomin-accent-copper/30"
                      />
                    </TableCell>
                    <TableCell>
                      <div className="flex flex-col gap-0.5">
                        <Input
                          type="date"
                          value={row.fechaPago}
                          onChange={(e) => recalcularFechasDesde(idx, e.target.value)}
                          disabled={row.estado === 'pagada' || row.estado === 'generando'}
                          className={`h-7 text-xs w-36 ${fechaNoHabil ? 'border-orange-400 bg-orange-50 dark:bg-orange-950/20' : 'border-nomin-accent-copper/30'}`}
                        />
                        {fechaNoHabil && (
                          <span className="text-[10px] text-orange-600 dark:text-orange-400">
                            ⚠ No es día hábil
                          </span>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>
                      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-[10px] font-medium ${cfg.cls}`}>
                        {row.estado === 'generando' && <Loader2 className="w-3 h-3 animate-spin" />}
                        {row.estado === 'generada' && <CheckCircle className="w-3 h-3" />}
                        {row.estado === 'pagada' && <CheckCheck className="w-3 h-3" />}
                        {cfg.label}
                      </span>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-1">
                        {/* Generar archivo individual */}
                        <Button
                          variant="outline"
                          size="sm"
                          className="h-6 px-2 text-[10px] text-blue-700 dark:text-blue-300 border-blue-300 dark:border-blue-700 hover:bg-blue-50 dark:hover:bg-blue-900/30"
                          disabled={row.estado === 'generando' || row.estado === 'pagada' || generandoTodos}
                          onClick={() => generarUnArchivo(idx, row)}
                          title="Generar archivo PILA N para este período"
                        >
                          <Download className="w-3 h-3 mr-1" />
                          TXT
                        </Button>
                        {/* Marcar como pagada */}
                        <Button
                          variant="outline"
                          size="sm"
                          className={`h-6 px-2 text-[10px] ${row.estado === 'pagada'
                            ? 'text-gray-400 border-gray-200 dark:border-gray-700'
                            : 'text-green-700 dark:text-green-400 border-green-300 dark:border-green-700 hover:bg-green-50 dark:hover:bg-green-900/30'}`}
                          disabled={row.estado === 'generando' || generandoTodos}
                          onClick={() => updateRow(idx, 'estado', row.estado === 'pagada' ? 'generada' : 'pagada')}
                          title={row.estado === 'pagada' ? 'Desmarcar como pagada' : 'Marcar como pagada'}
                        >
                          <CheckCheck className="w-3 h-3" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </div>

        {errorGlobal && (
          <div className="rounded-md bg-red-50 dark:bg-red-950/40 p-3 text-sm text-red-700 dark:text-red-400 border border-red-200 dark:border-red-800 flex items-start gap-2">
            <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
            <span>{errorGlobal}</span>
          </div>
        )}

        {todasGeneradas && (
          <div className="rounded-md bg-green-50 dark:bg-green-950/30 p-3 text-sm text-green-700 dark:text-green-400 border border-green-200 dark:border-green-800 flex items-center gap-2">
            <CheckCircle className="w-4 h-4 flex-shrink-0" />
            Todos los archivos fueron generados. Recuerde marcar cada planilla como <strong>Pagada</strong> una vez transmitida al operador.
          </div>
        )}

        <DialogFooter className="flex flex-wrap gap-2 sm:justify-between">
          <div className="flex gap-2">
            {/* Exportar CSV ASOPAGOS */}
            <Button
              variant="outline"
              size="sm"
              className="text-xs border-nomin-accent-copper/40 text-nomin-accent-copper hover:bg-nomin-accent-copper/10"
              onClick={() => exportarCsvAsopagos(rows, simulacion.nombre || `Retroactivo_${simulacion.id}`)}
            >
              <FileSpreadsheet className="w-3.5 h-3.5 mr-1" />
              CSV ASOPAGOS
            </Button>
            {/* Generar todos */}
            <Button
              variant="outline"
              size="sm"
              className="text-xs border-blue-400 dark:border-blue-600 text-blue-700 dark:text-blue-300 hover:bg-blue-50 dark:hover:bg-blue-900/30"
              disabled={generandoTodos || rows.every((r) => r.estado === 'pagada')}
              onClick={generarTodos}
            >
              {generandoTodos ? (
                <><Loader2 className="w-3.5 h-3.5 mr-1 animate-spin" />Generando todos...</>
              ) : (
                <><RefreshCw className="w-3.5 h-3.5 mr-1" />Generar todos los archivos</>
              )}
            </Button>
          </div>
          <Button variant="outline" onClick={onClose} disabled={generandoTodos}>
            Cerrar
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};