import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { Skeleton } from '@/components/ui/skeleton';
import { ScrollArea, ScrollBar } from '@/components/ui/scroll-area';
import { User, FileText, DollarSign } from 'lucide-react';

export const TIPOS_NOVEDAD_PILA = {
  ING: { nombre: 'Ingreso', descripcion: 'Empleado que ingresa durante el periodo', color: 'bg-green-100 text-green-800 border-green-200' },
  RET: { nombre: 'Retiro', descripcion: 'Empleado que se retira durante el periodo', color: 'bg-red-100 text-red-800 border-red-200' },
  VSP: { nombre: 'Var. Salario', descripcion: 'Variación permanente del salario', color: 'bg-nomin-accent-copper/10 text-blue-800 border-nomin-accent-copper/30' },
  IGE: { nombre: 'Inc. General', descripcion: 'Incapacidad por enfermedad general', color: 'bg-yellow-100 text-yellow-800 border-yellow-200' },
  IRP: { nombre: 'Inc. Laboral', descripcion: 'Incapacidad por riesgo profesional', color: 'bg-orange-100 text-orange-800 border-orange-200' },
  LMA: { nombre: 'Lic. Maternidad', descripcion: 'Licencia de maternidad o paternidad', color: 'bg-pink-100 text-pink-800 border-pink-200' },
  VAC: { nombre: 'Vacaciones', descripcion: 'Periodo de vacaciones', color: 'bg-cyan-100 text-cyan-800 border-cyan-200' },
  SLN: { nombre: 'Suspensión', descripcion: 'Suspensión temporal / licencia no remunerada', color: 'bg-gray-100 text-gray-800 border-gray-200' },
} as const;

export type TipoNovedadPila = keyof typeof TIPOS_NOVEDAD_PILA;
export const COLUMNAS_PILA: TipoNovedadPila[] = ['ING', 'RET', 'VSP', 'IGE', 'IRP', 'LMA', 'VAC', 'SLN'];

/** Mapeo de tipos de novedad Django → clave PILA */
export const TIPO_NOVEDAD_MAP: Record<string, TipoNovedadPila> = {
  ingreso: 'ING',
  retiro: 'RET',
  variacion_salario: 'VSP',
  incapacidad_general: 'IGE',
  incapacidad_laboral: 'IRP',
  licencia_maternidad: 'LMA',
  licencia_paternidad: 'LMA',
  vacaciones: 'VAC',
  suspension: 'SLN',
  licencia_no_remunerada: 'SLN',
};

// ============================================================================
// TIPOS
// ============================================================================

export interface PeriodoNomina {
  id: number;
  codigo: string;
  anio: number;
  mes: number;
  tipo_periodo: string;
  estado: string;
}

export interface EmpleadoFila {
  id: number;
  nombre: string;
  documento: string;
  cargo: string;
  salario: number;
  novedades: Partial<Record<TipoNovedadPila, {
    dias: number;
    fecha_inicio?: string;
    fecha_fin?: string;
    valor?: number;
    estado?: string;
    id: number;
  }>>;
  tieneNovedades: boolean;
}

// ============================================================================
// COMPONENTES AUXILIARES
// ============================================================================

export function CeldaNovedad({
  tipo,
  novedad,
  onClick,
}: {
  tipo: TipoNovedadPila;
  novedad?: EmpleadoFila['novedades'][TipoNovedadPila];
  onClick?: () => void;
}) {
  const config = TIPOS_NOVEDAD_PILA[tipo];

  if (!novedad) {
    return (
      <TableCell className="text-center p-1 w-12">
        <div className="w-8 h-8 mx-auto flex items-center justify-center text-muted-foreground/40 text-xs">
          —
        </div>
      </TableCell>
    );
  }

  return (
    <TableCell className="text-center p-1 w-12">
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              onClick={onClick}
              className={`w-8 h-8 mx-auto rounded-md flex items-center justify-center text-xs font-semibold cursor-pointer hover:ring-2 hover:ring-offset-1 hover:ring-primary transition-all border ${config.color}`}
            >
              {novedad.dias}
            </button>
          </TooltipTrigger>
          <TooltipContent side="top" className="max-w-xs">
            <div className="space-y-1 text-xs">
              <p className="font-semibold">{config.nombre}</p>
              <p className="text-muted-foreground">{config.descripcion}</p>
              <p><strong>Días:</strong> {novedad.dias}</p>
              {novedad.fecha_inicio && <p><strong>Desde:</strong> {novedad.fecha_inicio}</p>}
              {novedad.fecha_fin && <p><strong>Hasta:</strong> {novedad.fecha_fin}</p>}
              {novedad.valor && (
                <p><strong>Valor:</strong> {new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(novedad.valor)}</p>
              )}
              {novedad.estado && <p><strong>Estado:</strong> {novedad.estado}</p>}
            </div>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>
    </TableCell>
  );
}

// ============================================================================
// COMPONENTE PRINCIPAL
// ============================================================================


// ── Utilidades ────────────────────────────────────────────────────────────────
export const formatCurrency = (v: number) =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(v);


// ── MatrizPilaTable ───────────────────────────────────────────────────────────
interface MatrizPilaTableProps {
  periodoSeleccionado: string;
  matrizFiltrada: EmpleadoFila[];
  cargandoMatriz: boolean;
  filtroEmpleado: string;
  onVerDetalle: (emp: string, tipo: TipoNovedadPila, novedad: NonNullable<EmpleadoFila['novedades'][TipoNovedadPila]>) => void;
}

export function MatrizPilaTable({
  periodoSeleccionado,
  matrizFiltrada,
  cargandoMatriz,
  filtroEmpleado,
  onVerDetalle,
}: MatrizPilaTableProps) {
  if (!periodoSeleccionado) return null;
  return (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5 text-nomin-accent-copper" />
              Matriz de Novedades
              {matrizFiltrada.length > 0 && (
                <Badge variant="secondary">{matrizFiltrada.length} empleados</Badge>
              )}
            </CardTitle>
            <CardDescription>
              Cada columna representa un tipo de novedad PILA. El número indica los días afectados.
            </CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            {cargandoMatriz ? (
              <div className="p-6 space-y-2">
                {[1, 2, 3, 4, 5].map((i) => (
                  <Skeleton key={i} className="h-10 w-full" />
                ))}
              </div>
            ) : matrizFiltrada.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-16 text-muted-foreground">
                <User className="h-12 w-12 mb-3 opacity-30" />
                <p className="font-medium">No hay empleados que mostrar</p>
                <p className="text-sm mt-1">
                  {filtroEmpleado ? 'Ajusta los filtros de búsqueda' : 'No se encontraron empleados para este periodo'}
                </p>
              </div>
            ) : (
              <ScrollArea className="w-full">
                <Table>
                  <TableHeader>
                    <TableRow className="bg-muted/50">
                      <TableHead className="min-w-[200px]">Empleado</TableHead>
                      <TableHead className="min-w-[100px]">Cargo</TableHead>
                      <TableHead className="min-w-[100px] text-right">Salario</TableHead>
                      {COLUMNAS_PILA.map((tipo) => (
                        <TableHead key={tipo} className="text-center w-12 text-[10px]">
                          <TooltipProvider>
                            <Tooltip>
                              <TooltipTrigger className="w-full">
                                {tipo}
                              </TooltipTrigger>
                              <TooltipContent side="top">
                                <p className="font-semibold">{TIPOS_NOVEDAD_PILA[tipo].nombre}</p>
                                <p className="text-xs text-muted-foreground">{TIPOS_NOVEDAD_PILA[tipo].descripcion}</p>
                              </TooltipContent>
                            </Tooltip>
                          </TooltipProvider>
                        </TableHead>
                      ))}
                      <TableHead className="text-center">Estado</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {matrizFiltrada.map((emp) => (
                      <TableRow
                        key={emp.id}
                        className={emp.tieneNovedades ? 'bg-nomin-accent-copper/10/30 dark:bg-nomin-accent-copper/10/20' : ''}
                      >
                        <TableCell className="font-medium">
                          <div>
                            <p className="text-sm font-semibold">{emp.nombre}</p>
                            <p className="text-xs text-muted-foreground">{emp.documento}</p>
                          </div>
                        </TableCell>
                        <TableCell className="text-sm text-muted-foreground">
                          {emp.cargo || '—'}
                        </TableCell>
                        <TableCell className="text-right text-sm">
                          {formatCurrency(emp.salario)}
                        </TableCell>
                        {COLUMNAS_PILA.map((tipo) => (
                          <CeldaNovedad
                            key={tipo}
                            tipo={tipo}
                            novedad={emp.novedades[tipo]}
                            onClick={
                              emp.novedades[tipo]
                                ? () => onVerDetalle(emp.nombre, tipo, emp.novedades[tipo]!)
                                : undefined
                            }
                          />
                        ))}
                        <TableCell className="text-center">
                          {emp.tieneNovedades ? (
                            <Badge variant="secondary" className="bg-nomin-accent-copper/10 text-blue-800 text-[10px]">
                              Con novedades
                            </Badge>
                          ) : (
                            <span className="text-xs text-muted-foreground">Normal</span>
                          )}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
                <ScrollBar orientation="horizontal" />
              </ScrollArea>
            )}
          </CardContent>
        </Card>

  );
}

// ============================================================================
// TIPOS PARA GENERACIÓN PILA
// ============================================================================

export type NominaEmpleadoPila = {
  id: number
  empleado_id: number
  empleado_codigo: string
  empleado_nombre: string
  empleado_documento: string
  cargo: string
  dias_trabajados: number
  salario_base: string
  total_devengados: string
  auxilio_transporte: string
  ibc_salud: string
  ibc_pension: string
  ibc_arl: string
  ibc_parafiscales: string
  deduccion_salud: string
  deduccion_pension: string
  aporte_salud_patronal: string
  aporte_pension_patronal: string
  aporte_arl: string
  aporte_caja_compensacion: string
  aporte_sena: string
  aporte_icbf: string
  aporte_esap: string
  aporte_men: string
  deduccion_fsp_solidaridad: string
  deduccion_fsp_subsistencia: string
}

export type ResumenPILA = {
  contenido: string
  codigo: string
  tipo_planilla: string
  total_cotizantes: number
  periodo: string
  resumen: {
    total_ibc_pension: number
    total_ibc_salud: number
    total_cotizacion_pension: number
    total_cotizacion_salud: number
    total_cotizacion_arl: number
    total_cotizacion_ccf: number
    total_cotizacion_sena: number
    total_cotizacion_icbf: number
    total_fsp: number
  }
}


// ============================================================================
// APORTES PREVIEW TABLE
// ============================================================================

interface AportesPreviewTableProps {
  nominas: NominaEmpleadoPila[]
  cargando: boolean
}

export function AportesPreviewTable({ nominas, cargando }: AportesPreviewTableProps) {
  if (cargando) {
    return (
      <Card>
        <CardContent className="p-6 space-y-2">
          {[1, 2, 3, 4, 5].map((i) => (
            <Skeleton key={i} className="h-10 w-full" />
          ))}
        </CardContent>
      </Card>
    )
  }

  if (!nominas.length) {
    return (
      <Card>
        <CardContent className="py-16">
          <div className="flex flex-col items-center justify-center text-muted-foreground">
            <DollarSign className="h-12 w-12 mb-3 opacity-30" />
            <p className="font-medium">No hay liquidaciones para este periodo</p>
            <p className="text-sm mt-1">Calcula la nómina del periodo primero</p>
          </div>
        </CardContent>
      </Card>
    )
  }

  const p = (v: string | number) => parseFloat(String(v)) || 0

  // Totales
  const totales = nominas.reduce(
    (acc, n) => ({
      ibc_pension: acc.ibc_pension + p(n.ibc_pension),
      ibc_salud: acc.ibc_salud + p(n.ibc_salud),
      pension: acc.pension + p(n.deduccion_pension) + p(n.aporte_pension_patronal),
      salud: acc.salud + p(n.deduccion_salud) + p(n.aporte_salud_patronal),
      arl: acc.arl + p(n.aporte_arl),
      ccf: acc.ccf + p(n.aporte_caja_compensacion),
      sena: acc.sena + p(n.aporte_sena),
      icbf: acc.icbf + p(n.aporte_icbf),
      esap: acc.esap + p(n.aporte_esap),
      men: acc.men + p(n.aporte_men),
      fsp: acc.fsp + p(n.deduccion_fsp_solidaridad) + p(n.deduccion_fsp_subsistencia),
    }),
    { ibc_pension: 0, ibc_salud: 0, pension: 0, salud: 0, arl: 0, ccf: 0, sena: 0, icbf: 0, esap: 0, men: 0, fsp: 0 },
  )

  const nombreCompleto = (n: NominaEmpleadoPila) => n.empleado_nombre || `Empleado ${n.empleado_codigo}`

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <DollarSign className="h-5 w-5 text-nomin-accent-copper" />
          Vista Previa de Aportes
          <Badge variant="secondary">{nominas.length} empleados</Badge>
        </CardTitle>
        <CardDescription>
          IBC y cotizaciones que se incluirán en el archivo PILA
        </CardDescription>
      </CardHeader>
      <CardContent className="p-0">
        <ScrollArea className="w-full">
          <Table>
            <TableHeader>
              <TableRow className="bg-muted/50 text-[10px]">
                <TableHead className="min-w-[180px] text-xs">Empleado</TableHead>
                <TableHead className="text-right text-xs">Días</TableHead>
                <TableHead className="text-right text-xs">IBC Pensión</TableHead>
                <TableHead className="text-right text-xs">IBC Salud</TableHead>
                <TableHead className="text-right text-xs">Pensión</TableHead>
                <TableHead className="text-right text-xs">Salud</TableHead>
                <TableHead className="text-right text-xs">ARL</TableHead>
                <TableHead className="text-right text-xs">CCF</TableHead>
                <TableHead className="text-right text-xs">SENA</TableHead>
                <TableHead className="text-right text-xs">ICBF</TableHead>
                <TableHead className="text-right text-xs">ESAP</TableHead>
                <TableHead className="text-right text-xs">Min. Edu.</TableHead>
                <TableHead className="text-right text-xs">FSP</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {nominas.map((n) => (
                <TableRow key={n.id}>
                  <TableCell className="text-xs">
                    <div>
                      <p className="font-medium">{nombreCompleto(n)}</p>
                      <p className="text-muted-foreground">{n.empleado_documento}</p>
                    </div>
                  </TableCell>
                  <TableCell className="text-right text-xs">{n.dias_trabajados}</TableCell>
                  <TableCell className="text-right text-xs">{formatCurrency(p(n.ibc_pension))}</TableCell>
                  <TableCell className="text-right text-xs">{formatCurrency(p(n.ibc_salud))}</TableCell>
                  <TableCell className="text-right text-xs">{formatCurrency(p(n.deduccion_pension) + p(n.aporte_pension_patronal))}</TableCell>
                  <TableCell className="text-right text-xs">{formatCurrency(p(n.deduccion_salud) + p(n.aporte_salud_patronal))}</TableCell>
                  <TableCell className="text-right text-xs">{formatCurrency(p(n.aporte_arl))}</TableCell>
                  <TableCell className="text-right text-xs">{formatCurrency(p(n.aporte_caja_compensacion))}</TableCell>
                  <TableCell className="text-right text-xs">{formatCurrency(p(n.aporte_sena))}</TableCell>
                  <TableCell className="text-right text-xs">{formatCurrency(p(n.aporte_icbf))}</TableCell>
                  <TableCell className="text-right text-xs">{formatCurrency(p(n.aporte_esap))}</TableCell>
                  <TableCell className="text-right text-xs">{formatCurrency(p(n.aporte_men))}</TableCell>
                  <TableCell className="text-right text-xs">{formatCurrency(p(n.deduccion_fsp_solidaridad) + p(n.deduccion_fsp_subsistencia))}</TableCell>
                </TableRow>
              ))}
              {/* Fila de totales */}
              <TableRow className="bg-muted/50 font-bold border-t-2">
                <TableCell className="text-xs">TOTALES</TableCell>
                <TableCell className="text-right text-xs">—</TableCell>
                <TableCell className="text-right text-xs">{formatCurrency(totales.ibc_pension)}</TableCell>
                <TableCell className="text-right text-xs">{formatCurrency(totales.ibc_salud)}</TableCell>
                <TableCell className="text-right text-xs">{formatCurrency(totales.pension)}</TableCell>
                <TableCell className="text-right text-xs">{formatCurrency(totales.salud)}</TableCell>
                <TableCell className="text-right text-xs">{formatCurrency(totales.arl)}</TableCell>
                <TableCell className="text-right text-xs">{formatCurrency(totales.ccf)}</TableCell>
                <TableCell className="text-right text-xs">{formatCurrency(totales.sena)}</TableCell>
                <TableCell className="text-right text-xs">{formatCurrency(totales.icbf)}</TableCell>
                <TableCell className="text-right text-xs">{formatCurrency(totales.fsp)}</TableCell>
              </TableRow>
            </TableBody>
          </Table>
          <ScrollBar orientation="horizontal" />
        </ScrollArea>
      </CardContent>
    </Card>
  )
}
