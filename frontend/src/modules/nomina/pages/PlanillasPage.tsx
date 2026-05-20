/**
 * PlanillasPage.tsx
 * Gestión de Planillas PILA N — Correcciones por retroactivos salariales.
 *
 * Muestra retroactivos liquidados que requieren corrección de aportes en PILA.
 * Permite generar el archivo plano pipe-separated per Resolución 2388/2016
 * para carga en operadores PILA (Asopagos, SOI, etc.).
 */
import React, { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  FileSpreadsheet, Search, Filter, CheckCircle, DollarSign,
  Users, RefreshCw, Eye, Download, AlertCircle, Clock,
  ChevronDown, ChevronUp, Info,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table';
import {
  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,
} from '@/components/ui/tooltip';
import api from '@/services/api';
import {
  type SimulacionRetroactivo,
  TIPOS_RETROACTIVO_LABELS,
  EstadoBadge,
  DetalleModal,
  GestionarPagosPILANModal,
  formatMoney,
  formatDate,
  generarPeriodos,
  exportResumenCsv,
} from './PlanillasHelpers';

// Constantes de clases para reutilización y coherencia de temas
const CLS_CARD_INDIGO = 'border-indigo-200 bg-indigo-50 dark:border-indigo-800 dark:bg-indigo-950/40';
const CLS_CARD_GREEN  = 'border-green-200 bg-green-50 dark:border-green-800 dark:bg-green-950/40';
const CLS_CARD_ORANGE = 'border-orange-200 bg-orange-50 dark:border-orange-800 dark:bg-orange-950/40';
const CLS_CARD_BORDER = 'border-blue-100 dark:border-slate-700';
const CLS_TEXT_MUTED  = 'text-gray-500 dark:text-gray-400';
const CLS_TEXT_BODY   = 'text-gray-700 dark:text-gray-300';
const CLS_TEXT_FAINT  = 'text-gray-400 dark:text-gray-500';

export function PlanillasPage() {
  const [searchText, setSearchText] = useState('');
  const [sortField, setSortField] = useState<keyof SimulacionRetroactivo>('created_at');
  const [sortAsc, setSortAsc] = useState(false);
  const [selectedDetalle, setSelectedDetalle] = useState<SimulacionRetroactivo | null>(null);
  const [selectedGenerar, setSelectedGenerar] = useState<SimulacionRetroactivo | null>(null);

  // ---- Fetch solo retroactivos liquidados (aplicado) ----
  const {
    data: rawData,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ['nomina', 'planillas-pila-n'],
    queryFn: async () => {
      const res = await api.get('/nomina/retroactivos/simulaciones/', {
        params: { estado: 'aplicado' },
      });
      const raw = res.data;
      return (Array.isArray(raw) ? raw : raw.results ?? []) as SimulacionRetroactivo[];
    },
  });

  const simulaciones = rawData ?? [];

  // ---- Filter + sort ----
  const filtradas = useMemo(() => {
    let list = [...simulaciones];

    if (searchText.trim()) {
      const q = searchText.toLowerCase();
      list = list.filter(
        (s) =>
          String(s.id).includes(q) ||
          (s.nombre ?? '').toLowerCase().includes(q) ||
          (s.descripcion ?? '').toLowerCase().includes(q) ||
          (s.tipo_aumento ?? '').toLowerCase().includes(q) ||
          (s.numero_decreto ?? '').toLowerCase().includes(q),
      );
    }

    list.sort((a, b) => {
      const av = a[sortField] as string | number | undefined;
      const bv = b[sortField] as string | number | undefined;
      if (av == null || bv == null) return 0;
      const cmp = typeof av === 'number' ? av - (bv as number) : String(av).localeCompare(String(bv));
      return sortAsc ? cmp : -cmp;
    });

    return list;
  }, [simulaciones, searchText, sortField, sortAsc]);

  // ---- Stats ----
  const stats = useMemo(() => {
    const total = simulaciones.length;
    const totalEmpleados = simulaciones.reduce((acc, s) => acc + (s.total_empleados ?? 0), 0);
    const montoRetroactivo = simulaciones.reduce((acc, s) => acc + Number(s.total_retroactivo ?? 0), 0);
    const montoAportes = simulaciones.reduce((acc, s) => acc + Number(s.total_aportes ?? 0), 0);
    const totalPeriodos = simulaciones.reduce((acc, s) => {
      if (s.fecha_desde && s.fecha_hasta) {
        return acc + generarPeriodos(s.fecha_desde, s.fecha_hasta).length;
      }
      return acc;
    }, 0);
    return { total, totalEmpleados, montoRetroactivo, montoAportes, totalPeriodos };
  }, [simulaciones]);

  // ---- Sort toggle ----
  const toggleSort = (field: keyof SimulacionRetroactivo) => {
    if (sortField === field) setSortAsc((v) => !v);
    else {
      setSortField(field);
      setSortAsc(false);
    }
  };

  const SortIcon: React.FC<{ field: keyof SimulacionRetroactivo }> = ({ field }) =>
    sortField === field ? (
      sortAsc ? (
        <ChevronUp className="inline w-3.5 h-3.5 ml-0.5" />
      ) : (
        <ChevronDown className="inline w-3.5 h-3.5 ml-0.5" />
      )
    ) : null;

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-blue-900 dark:text-blue-100 flex items-center gap-2">
            <FileSpreadsheet className="w-7 h-7 text-nomin-accent-copper" />
            Planillas PILA N — Correcciones
          </h1>
          <p className="text-sm text-nomin-accent-copper mt-1">
            Generación de archivos plano para corrección de aportes por retroactivos salariales (Res. 2388/2016)
          </p>
        </div>
        <div className="flex gap-2">
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => refetch()}
                  disabled={isLoading}
                  className="border-nomin-accent-copper/30 text-nomina-text hover:bg-nomin-accent-copper/10"
                >
                  <RefreshCw className={`w-4 h-4 mr-1 ${isLoading ? 'animate-spin' : ''}`} />
                  Actualizar
                </Button>
              </TooltipTrigger>
              <TooltipContent>Recargar retroactivos liquidados</TooltipContent>
            </Tooltip>
          </TooltipProvider>
          <Button
            variant="outline"
            size="sm"
            onClick={() => exportResumenCsv(filtradas)}
            disabled={filtradas.length === 0}
            className="border-nomin-accent-copper/30 text-nomina-text hover:bg-nomin-accent-copper/10"
          >
            <Download className="w-4 h-4 mr-1" />
            Exportar resumen
          </Button>
        </div>
      </div>

      {/* Info banner */}
      <div className="bg-blue-50 dark:bg-blue-950/50 border border-blue-200 dark:border-blue-800 rounded-lg p-3 flex gap-2 text-sm text-blue-800 dark:text-blue-200">
        <Info className="w-5 h-5 flex-shrink-0 mt-0.5" />
        <div>
          <p className="font-medium">¿Qué es la Planilla N?</p>
          <p className="text-blue-700 dark:text-blue-300 mt-0.5">
            Cuando se aplica un retroactivo salarial, los aportes a seguridad social ya pagados en PILA deben corregirse.
            La Planilla tipo N permite enviar las correcciones al mismo operador PILA (Asopagos, SOI, etc.)
            que procesó la planilla original.
          </p>
        </div>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card className="border-nomin-accent-copper/30 bg-nomin-accent-copper/10">
          <CardHeader className="pb-1 pt-4 px-4">
            <CardTitle className="text-xs text-nomin-accent-copper font-medium uppercase flex items-center gap-1">
              <FileSpreadsheet className="w-3.5 h-3.5" />
              Retroactivos liquidados
            </CardTitle>
          </CardHeader>
          <CardContent className="pb-4 px-4">
            <div className="text-3xl font-bold text-blue-800 dark:text-blue-200">{stats.total}</div>
            <p className="text-[11px] text-nomin-accent-copper">{stats.totalPeriodos} períodos a corregir</p>
          </CardContent>
        </Card>

        <Card className={CLS_CARD_INDIGO}>
          <CardHeader className="pb-1 pt-4 px-4">
            <CardTitle className="text-xs text-indigo-700 dark:text-indigo-300 font-medium uppercase flex items-center gap-1">
              <Users className="w-3.5 h-3.5" />
              Empleados afectados
            </CardTitle>
          </CardHeader>
          <CardContent className="pb-4 px-4">
            <div className="text-3xl font-bold text-indigo-800 dark:text-indigo-200">{stats.totalEmpleados}</div>
          </CardContent>
        </Card>

        <Card className={CLS_CARD_GREEN}>
          <CardHeader className="pb-1 pt-4 px-4">
            <CardTitle className="text-xs text-green-700 dark:text-green-300 font-medium uppercase flex items-center gap-1">
              <DollarSign className="w-3.5 h-3.5" />
              Total retroactivos
            </CardTitle>
          </CardHeader>
          <CardContent className="pb-4 px-4">
            <div className="text-lg font-bold text-green-800 dark:text-green-200">{formatMoney(stats.montoRetroactivo)}</div>
          </CardContent>
        </Card>

        <Card className={CLS_CARD_ORANGE}>
          <CardHeader className="pb-1 pt-4 px-4">
            <CardTitle className="text-xs text-orange-700 dark:text-orange-300 font-medium uppercase flex items-center gap-1">
              <DollarSign className="w-3.5 h-3.5" />
              Total aportes diferencia
            </CardTitle>
          </CardHeader>
          <CardContent className="pb-4 px-4">
            <div className="text-lg font-bold text-orange-800 dark:text-orange-200">{formatMoney(stats.montoAportes)}</div>
          </CardContent>
        </Card>
      </div>

      {/* Filtro de búsqueda */}
      <Card className={CLS_CARD_BORDER}>
        <CardContent className="pt-4 pb-4">
          <div className="flex flex-wrap gap-3 items-center">
            <div className="relative flex-1 min-w-[200px]">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-nomin-accent-copper" />
              <Input
                placeholder="Buscar por nombre, decreto, tipo o descripción..."
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
                className="pl-9 border-nomin-accent-copper/30 focus:border-blue-400"
              />
            </div>
            {searchText && (
              <Button
                variant="ghost"
                size="sm"
                className="text-nomin-accent-copper hover:bg-nomin-accent-copper/10"
                onClick={() => setSearchText('')}
              >
                Limpiar
              </Button>
            )}
            <span className="text-sm text-nomin-accent-copper ml-auto">
              {filtradas.length} retroactivo{filtradas.length !== 1 ? 's' : ''} liquidado{filtradas.length !== 1 ? 's' : ''}
            </span>
          </div>
        </CardContent>
      </Card>

      {/* Tabla */}
      <Card className="border-blue-100">
        <CardContent className="p-0">
          {isLoading ? (
            <div className="flex items-center justify-center py-16">
              <div className="text-center">
                <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-blue-500 dark:border-blue-400 border-r-transparent mb-3" />
                <p className="text-nomin-accent-copper">Cargando retroactivos liquidados...</p>
              </div>
            </div>
          ) : isError ? (
            <div className="flex items-center justify-center py-16">
              <div className="text-center text-red-500 dark:text-red-400">
                <AlertCircle className="w-10 h-10 mx-auto mb-2" />
                <p className="font-medium">Error al cargar datos</p>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => refetch()}
                  className="mt-3 border-red-200 dark:border-red-800 text-red-600 dark:text-red-400"
                >
                  Reintentar
                </Button>
              </div>
            </div>
          ) : filtradas.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 text-nomin-accent-copper">
              <FileSpreadsheet className="w-12 h-12 mb-3 opacity-40" />
              <p className="font-medium">No hay retroactivos liquidados</p>
              <p className="text-sm mt-1">
                {searchText
                  ? 'Ajusta la búsqueda para ver resultados'
                  : 'Los retroactivos liquidados aparecerán aquí para generar planillas PILA N'}
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className="bg-nomin-accent-copper/10 border-b border-nomin-accent-copper/30">
                  <TableHead
                    className="text-nomina-text cursor-pointer select-none w-16"
                    onClick={() => toggleSort('id')}
                  >
                    # <SortIcon field="id" />
                  </TableHead>
                  <TableHead
                    className="text-nomina-text cursor-pointer select-none"
                    onClick={() => toggleSort('nombre')}
                  >
                    Nombre <SortIcon field="nombre" />
                  </TableHead>
                  <TableHead className="text-nomina-text">Tipo</TableHead>
                  <TableHead
                    className="text-nomina-text cursor-pointer select-none"
                    onClick={() => toggleSort('fecha_desde')}
                  >
                    Período <SortIcon field="fecha_desde" />
                  </TableHead>
                  <TableHead className="text-nomina-text text-center">Meses</TableHead>
                  <TableHead
                    className="text-nomina-text text-center cursor-pointer select-none"
                    onClick={() => toggleSort('total_empleados')}
                  >
                    <Users className="inline w-3.5 h-3.5 mr-0.5" />
                    Emp.
                    <SortIcon field="total_empleados" />
                  </TableHead>
                  <TableHead
                    className="text-nomina-text text-right cursor-pointer select-none"
                    onClick={() => toggleSort('total_retroactivo')}
                  >
                    Total <SortIcon field="total_retroactivo" />
                  </TableHead>
                  <TableHead className="text-nomina-text">Docs. presupuestales</TableHead>
                  <TableHead className="text-nomina-text text-right">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filtradas.map((sim) => {
                  const periodos = generarPeriodos(sim.fecha_desde, sim.fecha_hasta);
                  return (
                    <TableRow key={sim.id} className="hover:bg-nomin-accent-copper/5 border-b border-blue-100 dark:border-slate-700/50">
                      <TableCell className="font-mono text-nomina-text font-medium">
                        {sim.id}
                      </TableCell>
                      <TableCell>
                        <div className="font-medium text-blue-900 dark:text-blue-100 text-sm">
                          {sim.nombre || `Retroactivo #${sim.id}`}
                        </div>
                        {sim.numero_decreto && (
                          <div className={`text-[11px] ${CLS_TEXT_MUTED}`}>Decreto {sim.numero_decreto}</div>
                        )}
                      </TableCell>
                      <TableCell>
                        <span className="text-sm text-blue-800 dark:text-blue-300">
                          {TIPOS_RETROACTIVO_LABELS[sim.tipo_aumento] ?? sim.tipo_aumento}
                        </span>
                        {sim.porcentaje_aumento && (
                          <span className={`text-[11px] ${CLS_TEXT_MUTED} block`}>{sim.porcentaje_aumento}%</span>
                        )}
                      </TableCell>
                      <TableCell className={`text-sm ${CLS_TEXT_BODY}`}>
                        <span className="whitespace-nowrap">{formatDate(sim.fecha_desde)}</span>
                        <span className={`${CLS_TEXT_FAINT} mx-1`}>–</span>
                        <span className="whitespace-nowrap">{formatDate(sim.fecha_hasta)}</span>
                      </TableCell>
                      <TableCell className="text-center text-sm font-semibold text-blue-800 dark:text-blue-300">
                        {periodos.length}
                      </TableCell>
                      <TableCell className="text-center text-blue-800 dark:text-blue-300 font-semibold">
                        {sim.total_empleados}
                      </TableCell>
                      <TableCell className="text-right font-mono font-semibold text-green-700 dark:text-green-400">
                        {formatMoney(sim.total_retroactivo)}
                      </TableCell>
                      <TableCell className={`text-xs ${CLS_TEXT_MUTED}`}>
                        {sim.cdp_numero && <span className="block">CDP: {sim.cdp_numero}</span>}
                        {sim.rp_numero && <span className="block">RP: {sim.rp_numero}</span>}
                        {sim.ce_numero && <span className="block">CE: {sim.ce_numero}</span>}
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex items-center justify-end gap-1">
                          <TooltipProvider>
                            <Tooltip>
                              <TooltipTrigger asChild>
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="h-7 px-2 text-nomin-accent-copper hover:bg-nomin-accent-copper/10"
                                  onClick={() => setSelectedDetalle(sim)}
                                >
                                  <Eye className="w-3.5 h-3.5" />
                                </Button>
                              </TooltipTrigger>
                              <TooltipContent>Ver desglose de aportes</TooltipContent>
                            </Tooltip>
                          </TooltipProvider>

                          <TooltipProvider>
                            <Tooltip>
                              <TooltipTrigger asChild>
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="h-7 px-2.5 text-blue-700 dark:text-blue-300 hover:bg-blue-50 dark:hover:bg-blue-900/30 font-medium"
                                  onClick={() => setSelectedGenerar(sim)}
                                >
                                  <Download className="w-3.5 h-3.5 mr-1" />
                                  <span className="text-xs">PILA N</span>
                                </Button>
                              </TooltipTrigger>
                              <TooltipContent>Generar archivo plano PILA N</TooltipContent>
                            </Tooltip>
                          </TooltipProvider>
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

      {/* Leyenda */}
      <div className={`flex flex-wrap gap-4 text-xs ${CLS_TEXT_MUTED}`}>
        <span className="flex items-center gap-1">
          <Eye className="w-3.5 h-3.5 text-nomin-accent-copper" />
          Ver desglose → IBC, cotizaciones por subsistema
        </span>
        <span className="flex items-center gap-1">
          <Download className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
          PILA N → Genera archivo plano para operador PILA
        </span>
      </div>

      {/* Modales */}
      <DetalleModal
        simulacion={selectedDetalle}
        onClose={() => setSelectedDetalle(null)}
      />
      <GestionarPagosPILANModal
        simulacion={selectedGenerar}
        onClose={() => setSelectedGenerar(null)}
      />
    </div>
  );
}

export default PlanillasPage;
