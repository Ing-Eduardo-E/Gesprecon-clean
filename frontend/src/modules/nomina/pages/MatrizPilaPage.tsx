import { useState, useMemo, Fragment } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import api from '@/services/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { toast } from 'sonner';
import {
  RefreshCw, CheckCircle2, XCircle, AlertTriangle, Info, Download, Search,
  FileText, Calendar, User, DollarSign, Loader2, Filter, Shield, TrendingUp,
  ChevronRight, Eye, FileDown, Settings2, ArrowRight, CreditCard,
} from 'lucide-react';
import ComprobantesNominaService from '@/modules/contabilidad/services/comprobantes-nomina.service';
import type { ComprobantePagoPILA } from '@/modules/contabilidad/types/comprobantes-nomina.types';
import { useEmpresa } from '@/modules/gestion-empresas';
import { empresaADatosEntidad } from '@/components/shared/comprobante-egreso/adaptadores';
import ComprobanteEgresoUniversal from '@/components/shared/comprobante-egreso/ComprobanteEgresoUniversal';
import type { ComprobanteEgresoData } from '@/components/shared/comprobante-egreso/comprobante-egreso.types';
import {
  type TipoNovedadPila,
  type PeriodoNomina,
  type EmpleadoFila,
  type NominaEmpleadoPila,
  type ResumenPILA,
  TIPOS_NOVEDAD_PILA,
  COLUMNAS_PILA,
  TIPO_NOVEDAD_MAP,
  formatCurrency,
  MatrizPilaTable,
  AportesPreviewTable,
} from './MatrizPilaHelpers';
import type { Empresa } from '@/modules/gestion-empresas/types/empresa.types';

/**
 * Convierte un ComprobantePagoPILA al formato universal ComprobanteEgresoData.
 * Los ítems corresponden a aportes patronales; los descuentos a aportes del empleado.
 */
function pilaAComprobanteEgreso(
  pila: ComprobantePagoPILA,
  empresa: Empresa | null,
): ComprobanteEgresoData {
  // Sumar aportes del empleado desde los detalles
  const saludEmp  = pila.detalles_empleado.reduce((s, d) => s + parseFloat(d.aporte_salud_empleado  || '0'), 0);
  const pensionEmp = pila.detalles_empleado.reduce((s, d) => s + parseFloat(d.aporte_pension_empleado || '0'), 0);
  const solidaridad = pila.detalles_empleado.reduce((s, d) => s + parseFloat(d.fondo_solidaridad      || '0'), 0);
  const subsistencia = pila.detalles_empleado.reduce((s, d) => s + parseFloat(d.fondo_subsistencia    || '0'), 0);

  // Aportes patronales totales
  const saludPat   = parseFloat(pila.total_aportes_salud)   - saludEmp;
  const pensionPat = parseFloat(pila.total_aportes_pension) - pensionEmp - solidaridad - subsistencia;
  const arl        = parseFloat(pila.total_aportes_arl);
  const parafiscales = parseFloat(pila.total_parafiscales);
  const totalGeneral = parseFloat(pila.total_general);

  const items = [
    ...(saludPat    > 0 ? [{ codigo: '2.1.1.01.02.002', nombre: 'Aportes seguridad social en salud (patronal)',    credito: saludPat,    contracredito: 0 }] : []),
    ...(pensionPat  > 0 ? [{ codigo: '2.1.1.01.02.001', nombre: 'Aportes seguridad social en pensiones (patronal)', credito: pensionPat,  contracredito: 0 }] : []),
    ...(solidaridad > 0 ? [{ codigo: '2.1.1.01.02.001', nombre: 'Fondo de solidaridad pensional',                   credito: solidaridad, contracredito: 0 }] : []),
    ...(subsistencia > 0 ? [{ codigo: '2.1.1.01.02.001', nombre: 'Fondo de subsistencia',                           credito: subsistencia,contracredito: 0 }] : []),
    ...(arl         > 0 ? [{ codigo: '2.1.1.01.02.005', nombre: 'Aportes al sistema de riesgos laborales (ARL)',    credito: arl,         contracredito: 0 }] : []),
    ...(parafiscales > 0 ? [{ codigo: '2.1.1.01.02.004', nombre: 'Aportes parafiscales (Caja, ICBF, SENA, ESAP)',   credito: parafiscales, contracredito: 0 }] : []),
  ];

  const descuentos = [
    ...(saludEmp    > 0 ? [{ concepto: 'Aporte salud empleados (4%)',    valor: saludEmp    }] : []),
    ...(pensionEmp  > 0 ? [{ concepto: 'Aporte pensión empleados (4%)',  valor: pensionEmp  }] : []),
    ...(solidaridad > 0 ? [{ concepto: 'Fondo solidaridad pensional',    valor: solidaridad }] : []),
    ...(subsistencia > 0 ? [{ concepto: 'Fondo subsistencia',            valor: subsistencia }] : []),
  ];

  const representante = empresa?.representante_legal;
  const cargoRep      = empresa?.cargo_representante ?? 'Representante Legal';

  return {
    entidad: empresaADatosEntidad(empresa),
    numero_comprobante: String(pila.numero),
    fecha: pila.fecha_pago ?? pila.fecha_liquidacion,
    tercero: {
      nombre: 'OPERADOR PLANILLA PILA',
      identificacion: pila.numero_planilla || 'S/N',
    },
    numero_egreso_presupuestal: String(pila.numero),
    concepto: `PLANILLA PILA — PERÍODO ${pila.periodo_cotizacion}${pila.numero_planilla ? ` — REF. ${pila.numero_planilla}` : ''}`,
    items,
    total_credito:       items.reduce((s, i) => s + i.credito, 0),
    total_contracredito: 0,
    tipo_descuentos: descuentos.length > 0 ? 'APORTES_EMPLEADOS' : 'NINGUNO',
    descuentos,
    neto_pagar: totalGeneral,
    firmantes: representante
      ? [{ nombre: representante, cargo: cargoRep }]
      : [{ nombre: '____________________________', cargo: 'Representante Legal' }],
    ...(pila.numero_planilla ? {
      info_pago: {
        medio_pago: 'TRANSFERENCIA' as const,
        medio_pago_display: 'Planilla PILA',
        numero_referencia: pila.numero_planilla,
      },
    } : {}),
  };
}

export function MatrizPilaPage() {
  const [periodoSeleccionado, setPeriodoSeleccionado] = useState('');
  const [tabActivo, setTabActivo] = useState('novedades');
  const [modalDetalleOpen, setModalDetalleOpen] = useState(false);
  const [detalleSeleccionado, setDetalleSeleccionado] = useState<{
    empleado: string;
    tipo: TipoNovedadPila;
    novedad: NonNullable<EmpleadoFila['novedades'][TipoNovedadPila]>;
  } | null>(null);

  // Opciones de generación PILA
  const [tipoPlanilla, setTipoPlanilla] = useState<'E' | 'Y' | 'K'>('E');
  const [codigoSucursal, setCodigoSucursal] = useState('0001');

  // Filtros
  const [filtroEmpleado, setFiltroEmpleado] = useState('');
  const [filtroEstado, setFiltroEstado] = useState<'todos' | 'conNovedades' | 'sinNovedades'>('todos');

  // Estado para registro de pago PILA
  const [pagoEditandoId, setPagoEditandoId] = useState<number | null>(null);
  const [fechaPagoPILA, setFechaPagoPILA] = useState('');
  const [numeroPlanillaOp, setNumeroPlanillaOp] = useState('');

  // Estado para visualizar comprobante
  const [comprobanteViendo, setComprobanteViendo] = useState<ComprobantePagoPILA | null>(null);

  // Datos de empresa para el comprobante estándar
  const { empresa } = useEmpresa();

  /** Lista de periodos */
  const { data: periodos, isLoading: cargandoPeriodos } = useQuery<PeriodoNomina[]>({
    queryKey: ['nomina', 'periodos'],
    queryFn: async () => {
      const res = await api.get('/nomina/periodos/');
      const data = res.data;
      return Array.isArray(data) ? data : (data.results ?? []);
    },
  });

  /** Empleados de la empresa */
  const { data: empleados, isLoading: cargandoEmpleados } = useQuery({
    queryKey: ['nomina', 'empleados'],
    queryFn: async () => {
      const res = await api.get('/nomina/empleados/');
      const data = res.data;
      return Array.isArray(data) ? data : (data.results ?? []);
    },
  });

  /** Novedades del periodo seleccionado */
  const { data: novedades, isLoading: cargandoNovedades, refetch: refetchNovedades } = useQuery({
    queryKey: ['nomina', 'novedades', periodoSeleccionado],
    queryFn: async () => {
      const res = await api.get('/nomina/novedades/', {
        params: { periodo: periodoSeleccionado },
      });
      const data = res.data;
      return Array.isArray(data) ? data : (data.results ?? []);
    },
    enabled: !!periodoSeleccionado,
  });

  /** Liquidaciones de nómina del periodo (para aportes) */
  const { data: nominasEmpleados, isLoading: cargandoNominas } = useQuery<NominaEmpleadoPila[]>({
    queryKey: ['nomina', 'nominas-empleados', periodoSeleccionado],
    queryFn: async () => {
      const res = await api.get('/nomina/nominas-empleados/', {
        params: { periodo: periodoSeleccionado },
      });
      const data = res.data;
      return Array.isArray(data) ? data : (data.results ?? []);
    },
    enabled: !!periodoSeleccionado,
  });

  /** Mutación para generar archivo PILA */
  const generarPilaMutation = useMutation({
    mutationFn: async () => {
      const res = await api.post('/nomina/reportes/pila/', {
        periodo_id: parseInt(periodoSeleccionado),
        tipo_planilla: tipoPlanilla,
        codigo_sucursal: codigoSucursal,
        incluir_novedades: true,
        solo_activos: true,
        formato: 'json',
      });
      return res.data as ResumenPILA;
    },
    onSuccess: (data) => {
      // Descargar el archivo TXT
      const blob = new Blob([data.contenido], { type: 'text/plain;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${data.codigo}.txt`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success(`Archivo PILA generado: ${data.codigo}.txt (${data.total_cotizantes} cotizantes)`);
    },
    onError: (error: { response?: { data?: { error?: string } }; message?: string }) => {
      const msg = error?.response?.data?.error || error?.message || 'Error generando archivo PILA';
      toast.error(msg);
    },
  });

  /** Pagos PILA — todos los registros de la empresa */
  const { data: pagosPila, isLoading: cargandoPagosPila, refetch: refetchPagosPila } = useQuery({
    queryKey: ['contabilidad', 'pagos-pila'],
    queryFn: (): Promise<{ count: number; results: ComprobantePagoPILA[] }> =>
      ComprobantesNominaService.getPagosPILA() as Promise<{ count: number; results: ComprobantePagoPILA[] }>,
  });

  /** Mutación: registrar pago al operador PILA */
  const registrarPagoMutation = useMutation({
    mutationFn: ({ id, fecha, planilla }: { id: number; fecha: string; planilla: string }) =>
      ComprobantesNominaService.registrarPagoPILA(id, fecha, planilla || undefined),
    onSuccess: () => {
      toast.success('Pago PILA registrado correctamente');
      void refetchPagosPila();
      setPagoEditandoId(null);
      setFechaPagoPILA('');
      setNumeroPlanillaOp('');
    },
    onError: () => toast.error('Error al registrar el pago PILA'),
  });

  const cargandoMatriz = cargandoEmpleados || cargandoNovedades;

  // Construir matriz cliente-side
  const matrizEmpleados = useMemo<EmpleadoFila[]>(() => {
    if (!empleados?.length) return [];

    return empleados.map((emp: { id: number; nombre_completo?: string; primer_nombre?: string; segundo_nombre?: string; primer_apellido?: string; segundo_apellido?: string; numero_documento?: string; salario_base?: number; estado?: string }) => {
      const nombre = emp.nombre_completo ??
        `${emp.primer_nombre ?? ''} ${emp.segundo_nombre ?? ''} ${emp.primer_apellido ?? ''} ${emp.segundo_apellido ?? ''}`.replace(/\s+/g, ' ').trim();

      const novedadesMap: EmpleadoFila['novedades'] = {};
      (novedades ?? []).forEach((nov: { id: number; empleado?: number; empleado_id?: number; tipo?: string; dias_afectados?: number; dias?: number; fecha_inicio?: string; fecha_fin?: string; valor?: string | number; estado?: string }) => {
        const empId = nov.empleado ?? nov.empleado_id;
        if (empId !== emp.id) return;
        const tipo = TIPO_NOVEDAD_MAP[nov.tipo?.toLowerCase() ?? ''];
        if (!tipo) return;
        novedadesMap[tipo] = {
          id: nov.id,
          dias: nov.dias_afectados ?? nov.dias ?? 0,
          fecha_inicio: nov.fecha_inicio,
          fecha_fin: nov.fecha_fin,
          valor: nov.valor ? parseFloat(nov.valor) : undefined,
          estado: nov.estado,
        };
      });

      return {
        id: emp.id,
        nombre,
        documento: emp.numero_documento ?? '',
        cargo: emp.cargo ?? '',
        salario: emp.salario_base ? parseFloat(emp.salario_base) : 0,
        novedades: novedadesMap,
        tieneNovedades: Object.keys(novedadesMap).length > 0,
      };
    });
  }, [empleados, novedades]);

  // Aplicar filtros
  const matrizFiltrada = useMemo(() => {
    let resultado = [...matrizEmpleados];

    if (filtroEmpleado.trim()) {
      const q = filtroEmpleado.toLowerCase();
      resultado = resultado.filter(
        (e) => e.nombre.toLowerCase().includes(q) || e.documento.includes(q),
      );
    }

    if (filtroEstado === 'conNovedades') resultado = resultado.filter((e) => e.tieneNovedades);
    if (filtroEstado === 'sinNovedades') resultado = resultado.filter((e) => !e.tieneNovedades);

    return resultado;
  }, [matrizEmpleados, filtroEmpleado, filtroEstado]);

  // Resumen
  const resumen = useMemo(() => {
    const porTipo: Partial<Record<TipoNovedadPila, number>> = {};
    COLUMNAS_PILA.forEach((t) => {
      porTipo[t] = matrizEmpleados.filter((e) => e.novedades[t]).length;
    });
    return {
      totalEmpleados: matrizEmpleados.length,
      conNovedades: matrizEmpleados.filter((e) => e.tieneNovedades).length,
      porTipo,
    };
  }, [matrizEmpleados]);

  const formatPeriodo = (p: PeriodoNomina) => {
    const meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
      'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
    return `${meses[p.mes - 1]} ${p.anio} (${p.tipo_periodo})`;
  };


  // Exportar como CSV simple
  const handleExportar = () => {
    if (!matrizFiltrada.length) {
      toast.error('No hay datos para exportar');
      return;
    }
    const headers = ['Documento', 'Nombre', 'Cargo', 'Salario', ...COLUMNAS_PILA.map((t) => TIPOS_NOVEDAD_PILA[t].nombre)];
    const rows = matrizFiltrada.map((e) => [
      e.documento, e.nombre, e.cargo, e.salario,
      ...COLUMNAS_PILA.map((t) => e.novedades[t]?.dias ?? ''),
    ]);
    const csv = [headers, ...rows].map((r) => r.join(';')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `matriz_pila_${periodoSeleccionado}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success('Archivo CSV exportado');
  };

  const periodoObj = periodos?.find((p) => p.id.toString() === periodoSeleccionado);

  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Generación PILA</h1>
          <p className="text-muted-foreground">
            Planilla Integrada de Liquidación de Aportes — Res. 2388/2016
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          {/* Selector de periodo */}
          <Select value={periodoSeleccionado} onValueChange={(v) => { setPeriodoSeleccionado(v); setTabActivo('novedades'); }}>
            <SelectTrigger className="w-[220px]">
              {cargandoPeriodos ? (
                <span className="text-muted-foreground">Cargando...</span>
              ) : (
                <SelectValue placeholder="Seleccionar periodo" />
              )}
            </SelectTrigger>
            <SelectContent>
              {periodos?.map((p) => (
                <SelectItem key={p.id} value={p.id.toString()}>
                  {formatPeriodo(p)}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Button
            variant="outline"
            onClick={() => refetchNovedades()}
            disabled={!periodoSeleccionado || cargandoMatriz}
          >
            <RefreshCw className={`h-4 w-4 mr-2 ${cargandoMatriz ? 'animate-spin' : ''}`} />
            Actualizar
          </Button>
        </div>
      </div>

      {/* Alerta informativa */}
      {!periodoSeleccionado && (
        <Alert>
          <Info className="h-4 w-4" />
          <AlertTitle>Selecciona un periodo</AlertTitle>
          <AlertDescription>
            Escoge un periodo de nómina para revisar novedades, verificar aportes y generar el archivo PILA.
          </AlertDescription>
        </Alert>
      )}

      {/* Tarjetas de estadísticas */}
      {periodoSeleccionado && !cargandoMatriz && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Card>
            <CardContent className="pt-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-nomin-accent-copper/10 dark:bg-blue-900/40 rounded-lg">
                  <User className="h-5 w-5 text-nomin-accent-copper dark:text-nomin-accent-copper" />
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Total Empleados</p>
                  <p className="text-2xl font-bold">{resumen.totalEmpleados}</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="pt-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-green-100 dark:bg-green-900/40 rounded-lg">
                  <CheckCircle2 className="h-5 w-5 text-green-600 dark:text-green-400" />
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Con Novedades</p>
                  <p className="text-2xl font-bold">{resumen.conNovedades}</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="pt-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-gray-100 dark:bg-gray-800 rounded-lg">
                  <XCircle className="h-5 w-5 text-gray-500" />
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Sin Novedades</p>
                  <p className="text-2xl font-bold">{resumen.totalEmpleados - resumen.conNovedades}</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="pt-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-purple-100 dark:bg-purple-900/40 rounded-lg">
                  <DollarSign className="h-5 w-5 text-purple-600 dark:text-purple-400" />
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Liquidaciones</p>
                  <p className="text-2xl font-bold">{nominasEmpleados?.length ?? 0}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* TABS: Novedades | Aportes | Generar */}
      {periodoSeleccionado && (
        <Tabs value={tabActivo} onValueChange={setTabActivo}>
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="novedades" className="flex items-center gap-2">
              <FileText className="h-4 w-4" />
              <span className="hidden sm:inline">Novedades</span>
              <span className="sm:hidden">1</span>
            </TabsTrigger>
            <TabsTrigger value="aportes" className="flex items-center gap-2">
              <DollarSign className="h-4 w-4" />
              <span className="hidden sm:inline">Aportes</span>
              <span className="sm:hidden">2</span>
            </TabsTrigger>
            <TabsTrigger value="generar" className="flex items-center gap-2">
              <FileDown className="h-4 w-4" />
              <span className="hidden sm:inline">Generar PILA</span>
              <span className="sm:hidden">3</span>
            </TabsTrigger>
          </TabsList>

          {/* ── TAB 1: NOVEDADES ────────────────────────────────────── */}
          <TabsContent value="novedades" className="space-y-4 mt-4">
            {/* Resumen por tipo */}
            {resumen.conNovedades > 0 && (
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-semibold">Distribución por Tipo de Novedad</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-4 md:grid-cols-8 gap-2">
                    {COLUMNAS_PILA.map((tipo) => {
                      const config = TIPOS_NOVEDAD_PILA[tipo];
                      const cantidad = resumen.porTipo[tipo] ?? 0;
                      return (
                        <div key={tipo} className="text-center">
                          <Badge variant="outline" className={`text-[10px] px-1 ${config.color}`}>
                            {config.nombre}
                          </Badge>
                          <p className="text-xl font-bold mt-1">{cantidad}</p>
                        </div>
                      );
                    })}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Filtros */}
            <Card>
              <CardContent className="py-3">
                <div className="flex flex-wrap gap-4 items-end">
                  <div className="flex-1 min-w-[200px]">
                    <Label className="text-xs mb-1 block">Buscar empleado</Label>
                    <div className="relative">
                      <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
                      <Input
                        placeholder="Nombre o documento..."
                        value={filtroEmpleado}
                        onChange={(e) => setFiltroEmpleado(e.target.value)}
                        className="pl-8"
                      />
                    </div>
                  </div>
                  <div className="min-w-[160px]">
                    <Label className="text-xs mb-1 block">Filtro</Label>
                    <Select value={filtroEstado} onValueChange={(v) => setFiltroEstado(v as typeof filtroEstado)}>
                      <SelectTrigger><SelectValue /></SelectTrigger>
                      <SelectContent>
                        <SelectItem value="todos">Todos</SelectItem>
                        <SelectItem value="conNovedades">Con Novedades</SelectItem>
                        <SelectItem value="sinNovedades">Sin Novedades</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <Button variant="outline" onClick={handleExportar} disabled={matrizFiltrada.length === 0}>
                    <Download className="h-4 w-4 mr-2" />
                    CSV
                  </Button>
                </div>
              </CardContent>
            </Card>

            {/* Matriz */}
            <MatrizPilaTable
              periodoSeleccionado={periodoSeleccionado}
              matrizFiltrada={matrizFiltrada}
              cargandoMatriz={cargandoMatriz}
              filtroEmpleado={filtroEmpleado}
              onVerDetalle={(emp, tipo, novedad) => {
                setDetalleSeleccionado({ empleado: emp, tipo, novedad });
                setModalDetalleOpen(true);
              }}
            />

            {/* Leyenda */}
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm flex items-center gap-2">
                  <Info className="h-4 w-4" />
                  Leyenda de Novedades PILA
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                  {COLUMNAS_PILA.map((tipo) => {
                    const config = TIPOS_NOVEDAD_PILA[tipo];
                    return (
                      <div key={tipo} className={`p-2 rounded-lg border ${config.color} text-xs`}>
                        <p className="font-bold">{tipo} - {config.nombre}</p>
                        <p className="text-[10px] mt-0.5 opacity-80">{config.descripcion}</p>
                      </div>
                    );
                  })}
                </div>
              </CardContent>
            </Card>

            <div className="flex justify-end">
              <Button onClick={() => setTabActivo('aportes')}>
                Siguiente: Ver Aportes
                <ArrowRight className="h-4 w-4 ml-2" />
              </Button>
            </div>
          </TabsContent>

          {/* ── TAB 2: APORTES ──────────────────────────────────────── */}
          <TabsContent value="aportes" className="space-y-4 mt-4">
            <AportesPreviewTable
              nominas={nominasEmpleados ?? []}
              cargando={cargandoNominas}
            />
            <div className="flex justify-between">
              <Button variant="outline" onClick={() => setTabActivo('novedades')}>
                Volver a Novedades
              </Button>
              <Button onClick={() => setTabActivo('generar')}>
                Siguiente: Generar Archivo
                <ArrowRight className="h-4 w-4 ml-2" />
              </Button>
            </div>
          </TabsContent>

          {/* ── TAB 3: GENERAR PILA ─────────────────────────────────── */}
          <TabsContent value="generar" className="space-y-4 mt-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Settings2 className="h-5 w-5 text-nomin-accent-copper" />
                  Configuración del Archivo PILA
                </CardTitle>
                <CardDescription>
                  Parámetros para la generación del archivo plano. El resultado es compatible con ZEN (ASOPAGOS), SOI y otros operadores PILA.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <Label>Tipo de Planilla</Label>
                    <Select value={tipoPlanilla} onValueChange={(v) => setTipoPlanilla(v as 'E' | 'Y' | 'K')}>
                      <SelectTrigger className="mt-1">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="E">E — Planilla Empleados</SelectItem>
                        <SelectItem value="Y">Y — Planilla Independientes</SelectItem>
                        <SelectItem value="K">K — Planilla Estudiantes (Pasantes)</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label>Código Sucursal</Label>
                    <Input
                      value={codigoSucursal}
                      onChange={(e) => setCodigoSucursal(e.target.value)}
                      placeholder="0001"
                      className="mt-1"
                      maxLength={10}
                    />
                  </div>
                  <div>
                    <Label>Periodo</Label>
                    <Input
                      value={periodoObj ? formatPeriodo(periodoObj) : ''}
                      disabled
                      className="mt-1"
                    />
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Resumen pre-generación */}
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Resumen Pre-Generación</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <p className="text-muted-foreground">Empleados liquidados</p>
                    <p className="text-xl font-bold">{nominasEmpleados?.length ?? 0}</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Empleados con novedades</p>
                    <p className="text-xl font-bold">{resumen.conNovedades}</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Formato</p>
                    <p className="text-xl font-bold">TXT (pipe)</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Norma</p>
                    <p className="text-xl font-bold">Res. 2388/2016</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Alerta sobre ZEN */}
            <Alert>
              <Info className="h-4 w-4" />
              <AlertTitle>Compatible con ZEN (ASOPAGOS)</AlertTitle>
              <AlertDescription>
                El archivo generado puede cargarse directamente en <strong>ZEN</strong> (complemento Excel de ASOPAGOS)
                o en la plataforma web de cualquier operador PILA. ZEN permite validar y corregir el archivo antes de
                enviarlo al operador.
              </AlertDescription>
            </Alert>

            {/* Info específica planilla K */}
            {tipoPlanilla === 'K' && (
              <Alert>
                <Shield className="h-4 w-4" />
                <AlertTitle>Planilla K — Solo ARL</AlertTitle>
                <AlertDescription>
                  La planilla tipo K es exclusiva para <strong>estudiantes/pasantes</strong> con convenio de práctica.
                  Solo cotiza ARL (riesgos laborales) sobre IBC = SMLMV. No requiere liquidación de nómina previa;
                  se generará a partir de los empleados con tipo de contrato <strong>Pasante</strong>.
                </AlertDescription>
              </Alert>
            )}

            {/* Validaciones */}
            {tipoPlanilla !== 'K' && (!nominasEmpleados || nominasEmpleados.length === 0) && (
              <Alert variant="destructive">
                <AlertTriangle className="h-4 w-4" />
                <AlertTitle>No hay liquidaciones</AlertTitle>
                <AlertDescription>
                  Primero debes calcular la nómina del periodo para poder generar el archivo PILA.
                </AlertDescription>
              </Alert>
            )}

            <div className="flex justify-between">
              <Button variant="outline" onClick={() => setTabActivo('aportes')}>
                Volver a Aportes
              </Button>
              <Button
                size="lg"
                disabled={generarPilaMutation.isPending || (tipoPlanilla !== 'K' && !nominasEmpleados?.length)}
                onClick={() => generarPilaMutation.mutate()}
              >
                {generarPilaMutation.isPending ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <FileDown className="h-4 w-4 mr-2" />
                )}
                Generar y Descargar Archivo PILA
              </Button>
            </div>
          </TabsContent>
        </Tabs>
      )}

      {/* ── Planillas PILA — Registro de Pagos ──────────────────────────── */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <CreditCard className="h-5 w-5 text-nomin-accent-copper" />
                Planillas PILA — Registro de Pagos
              </CardTitle>
              <CardDescription>
                Planillas liquidadas pendientes de pago al operador PILA (Res. 2388/2016)
              </CardDescription>
            </div>
            <Button variant="outline" size="sm" onClick={() => refetchPagosPila()}>
              <RefreshCw className={`h-4 w-4 mr-2 ${cargandoPagosPila ? 'animate-spin' : ''}`} />
              Actualizar
            </Button>
          </div>
        </CardHeader>
        <CardContent className="p-0">
          {cargandoPagosPila ? (
            <div className="flex justify-center py-10">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : !pagosPila?.results?.length ? (
            <div className="text-center py-10 text-muted-foreground">
              <CheckCircle2 className="h-10 w-10 mx-auto mb-2 text-green-500" />
              <p className="font-medium">No hay planillas PILA registradas</p>
              <p className="text-sm mt-1">Las planillas aparecerán aquí una vez se aprueben los periodos de nómina</p>
            </div>
          ) : (
            <div className="overflow-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b bg-muted/50">
                    <th className="px-4 py-3 text-left font-medium text-muted-foreground">N°</th>
                    <th className="px-4 py-3 text-left font-medium text-muted-foreground">Período</th>
                    <th className="px-4 py-3 text-left font-medium text-muted-foreground">Fecha Liquidación</th>
                    <th className="px-4 py-3 text-right font-medium text-muted-foreground">Salud</th>
                    <th className="px-4 py-3 text-right font-medium text-muted-foreground">Pensión</th>
                    <th className="px-4 py-3 text-right font-medium text-muted-foreground">ARL</th>
                    <th className="px-4 py-3 text-right font-medium text-muted-foreground">Parafiscales</th>
                    <th className="px-4 py-3 text-right font-medium text-muted-foreground">Total</th>
                    <th className="px-4 py-3 text-center font-medium text-muted-foreground">Estado</th>
                    <th className="px-4 py-3 text-center font-medium text-muted-foreground">Acción</th>
                  </tr>
                </thead>
                <tbody>
                  {pagosPila.results.map((pago) => (
                    <Fragment key={pago.id}>
                      <tr className="border-b hover:bg-muted/30 transition-colors">
                        <td className="px-4 py-3 font-medium">{pago.numero}</td>
                        <td className="px-4 py-3">{pago.periodo_cotizacion}</td>
                        <td className="px-4 py-3">{pago.fecha_liquidacion}</td>
                        <td className="px-4 py-3 text-right tabular-nums">{formatCurrency(parseFloat(pago.total_aportes_salud))}</td>
                        <td className="px-4 py-3 text-right tabular-nums">{formatCurrency(parseFloat(pago.total_aportes_pension))}</td>
                        <td className="px-4 py-3 text-right tabular-nums">{formatCurrency(parseFloat(pago.total_aportes_arl))}</td>
                        <td className="px-4 py-3 text-right tabular-nums">{formatCurrency(parseFloat(pago.total_parafiscales))}</td>
                        <td className="px-4 py-3 text-right tabular-nums font-semibold">{formatCurrency(parseFloat(pago.total_general))}</td>
                        <td className="px-4 py-3 text-center">
                          <Badge
                            variant="outline"
                            className={
                              pago.estado === 'PAGADO'
                                ? 'border-green-500 text-green-600 dark:text-green-400'
                                : pago.estado === 'LIQUIDADO'
                                  ? 'border-amber-500 text-amber-600 dark:text-amber-400'
                                  : ''
                            }
                          >
                            {pago.estado_display}
                          </Badge>
                        </td>
                        <td className="px-4 py-3 text-center">
                          <Button
                            size="sm"
                            variant="ghost"
                            className="mr-1"
                            onClick={() => setComprobanteViendo(pago)}
                            title="Ver comprobante"
                          >
                            <Eye className="h-3 w-3" />
                          </Button>
                          {pago.estado === 'LIQUIDADO' && (
                            <Button
                              size="sm"
                              variant={pagoEditandoId === pago.id ? 'default' : 'outline'}
                              onClick={() => {
                                if (pagoEditandoId === pago.id) {
                                  setPagoEditandoId(null);
                                } else {
                                  setPagoEditandoId(pago.id);
                                  setFechaPagoPILA(new Date().toISOString().split('T')[0]);
                                  setNumeroPlanillaOp('');
                                }
                              }}
                            >
                              <CreditCard className="h-3 w-3 mr-1" />
                              Registrar Pago
                            </Button>
                          )}
                          {pago.estado === 'PAGADO' && (
                            <div className="text-xs text-muted-foreground text-left">
                              <p>{pago.fecha_pago}</p>
                              {pago.numero_planilla && (
                                <p className="font-medium text-foreground">#{pago.numero_planilla}</p>
                              )}
                            </div>
                          )}
                        </td>
                      </tr>
                      {pagoEditandoId === pago.id && (
                        <tr className="bg-muted/20 border-b">
                          <td colSpan={10} className="px-4 py-4">
                            <div className="flex flex-wrap gap-3 items-end">
                              <div>
                                <Label className="text-xs font-medium">Fecha de Pago *</Label>
                                <Input
                                  type="date"
                                  value={fechaPagoPILA}
                                  onChange={(e) => setFechaPagoPILA(e.target.value)}
                                  className="mt-1 w-[160px]"
                                />
                              </div>
                              <div>
                                <Label className="text-xs font-medium">N° Planilla Operador</Label>
                                <Input
                                  placeholder="Opcional"
                                  value={numeroPlanillaOp}
                                  onChange={(e) => setNumeroPlanillaOp(e.target.value)}
                                  className="mt-1 w-[200px]"
                                />
                              </div>
                              <div className="flex gap-2">
                                <Button
                                  size="sm"
                                  disabled={!fechaPagoPILA || registrarPagoMutation.isPending}
                                  onClick={() => registrarPagoMutation.mutate({
                                    id: pago.id,
                                    fecha: fechaPagoPILA,
                                    planilla: numeroPlanillaOp,
                                  })}
                                >
                                  {registrarPagoMutation.isPending ? (
                                    <Loader2 className="h-3 w-3 mr-1 animate-spin" />
                                  ) : (
                                    <CheckCircle2 className="h-3 w-3 mr-1" />
                                  )}
                                  Confirmar Pago
                                </Button>
                                <Button
                                  size="sm"
                                  variant="ghost"
                                  onClick={() => setPagoEditandoId(null)}
                                >
                                  Cancelar
                                </Button>
                              </div>
                            </div>
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* ── Comprobante Pago PILA — Formato estándar institucional ─── */}
      {comprobanteViendo && (
        <ComprobanteEgresoUniversal
          data={pilaAComprobanteEgreso(comprobanteViendo, empresa)}
          inmutable={comprobanteViendo.estado === 'PAGADO'}
          onCerrar={() => setComprobanteViendo(null)}
        />
      )}

      {/* Modal detalle de novedad */}
      <Dialog open={modalDetalleOpen} onOpenChange={setModalDetalleOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Detalle de Novedad PILA</DialogTitle>
            <DialogDescription>
              Información detallada de la novedad para el empleado
            </DialogDescription>
          </DialogHeader>
          {detalleSeleccionado && (
            <div className="space-y-3">
              <div className="p-3 bg-muted rounded-lg">
                <p className="font-semibold">{detalleSeleccionado.empleado}</p>
              </div>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div>
                  <p className="text-muted-foreground text-xs">Tipo de Novedad</p>
                  <Badge variant="outline" className={`mt-1 ${TIPOS_NOVEDAD_PILA[detalleSeleccionado.tipo].color}`}>
                    {detalleSeleccionado.tipo} - {TIPOS_NOVEDAD_PILA[detalleSeleccionado.tipo].nombre}
                  </Badge>
                </div>
                <div>
                  <p className="text-muted-foreground text-xs">Días Afectados</p>
                  <p className="font-bold text-lg">{detalleSeleccionado.novedad.dias}</p>
                </div>
                {detalleSeleccionado.novedad.fecha_inicio && (
                  <div>
                    <p className="text-muted-foreground text-xs">Fecha Inicio</p>
                    <p>{detalleSeleccionado.novedad.fecha_inicio}</p>
                  </div>
                )}
                {detalleSeleccionado.novedad.fecha_fin && (
                  <div>
                    <p className="text-muted-foreground text-xs">Fecha Fin</p>
                    <p>{detalleSeleccionado.novedad.fecha_fin}</p>
                  </div>
                )}
                {detalleSeleccionado.novedad.valor && (
                  <div>
                    <p className="text-muted-foreground text-xs">Valor</p>
                    <p>{formatCurrency(detalleSeleccionado.novedad.valor)}</p>
                  </div>
                )}
                {detalleSeleccionado.novedad.estado && (
                  <div>
                    <p className="text-muted-foreground text-xs">Estado</p>
                    <p className="capitalize">{detalleSeleccionado.novedad.estado}</p>
                  </div>
                )}
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default MatrizPilaPage;
