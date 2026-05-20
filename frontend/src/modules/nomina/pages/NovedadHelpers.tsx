import React, { useEffect, useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { FechaHabilPicker } from '@/modules/configuracion';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Form, FormControl, FormField, FormItem, FormLabel, FormMessage, FormDescription,
} from '@/components/ui/form';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import {
  Command, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList, CommandSeparator,
} from '@/components/ui/command';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { cn } from '@/lib/utils';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { X as XIcon, Calculator, AlertCircle, Clock, Repeat, Zap, Info, FileText, ArrowRight, ChevronsUpDown, Check } from 'lucide-react';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import {
  Accordion, AccordionContent, AccordionItem, AccordionTrigger,
} from '@/components/ui/accordion';
import { EmpleadoSelector } from '../components/EmpleadoSelector';
import { PeriodoSelector } from '../components/PeriodoSelector';
import { gespreconTheme } from '@/lib/theme';
import { novedadService } from '../services/novedadService';
import * as z from 'zod';
import type { Empleado } from '../types/empleado.types';

// ═══════════════════════════════════════════════════════════════════
// TIPOS DE NOVEDAD - Alineados con backend Novedad.TipoNovedad
// ═══════════════════════════════════════════════════════════════════

type TipoNovedadOption = { value: string; label: string };
type TipoNovedadGroup = { label: string; options: TipoNovedadOption[] };

export const TIPOS_NOVEDAD_AGRUPADOS: TipoNovedadGroup[] = [
  {
    label: 'Horas Extras',
    options: [
      { value: 'horas_extras_diurnas', label: 'Horas Extras Diurnas (25%)' },
      { value: 'horas_extras_nocturnas', label: 'Horas Extras Nocturnas (75%)' },
      { value: 'horas_extras_diurnas_festivas', label: 'H.E. Diurnas Dom./Festivas (100%)' },
      { value: 'horas_extras_nocturnas_festivas', label: 'H.E. Nocturnas Dom./Festivas (150%)' },
    ],
  },
  {
    label: 'Recargos',
    options: [
      { value: 'recargo_nocturno', label: 'Recargo Nocturno (35%)' },
      { value: 'recargo_dominical_festivo', label: 'Recargo Dominical/Festivo (75%)' },
      { value: 'recargo_nocturno_festivo', label: 'Recargo Nocturno Festivo (110%)' },
    ],
  },
  {
    label: 'Bonificaciones y Primas',
    options: [
      { value: 'bonificacion', label: 'Bonificación' },
      { value: 'bonificacion_ocasional', label: 'Bonificación Ocasional' },
      { value: 'prima_tecnica', label: 'Prima Técnica' },
    ],
  },
  {
    label: 'Comisiones y Otros Devengados',
    options: [
      { value: 'comision', label: 'Comisión' },
      { value: 'viaticos', label: 'Viáticos' },
      { value: 'gastos_representacion', label: 'Gastos de Representación' },
      { value: 'otro_devengado', label: 'Otro Devengado' },
    ],
  },
  {
    label: 'Incapacidades',
    options: [
      { value: 'incapacidad_enfermedad_general', label: 'Incapacidad Enfermedad General' },
      { value: 'incapacidad_accidente_trabajo', label: 'Incapacidad Accidente de Trabajo' },
      { value: 'incapacidad_enfermedad_laboral', label: 'Incapacidad Enfermedad Laboral' },
    ],
  },
  {
    label: 'Licencias',
    options: [
      { value: 'licencia_remunerada', label: 'Licencia Remunerada' },
      { value: 'licencia_no_remunerada', label: 'Licencia No Remunerada' },
      { value: 'licencia_maternidad', label: 'Licencia de Maternidad' },
      { value: 'licencia_paternidad', label: 'Licencia de Paternidad' },
      { value: 'licencia_luto', label: 'Licencia de Luto' },
      { value: 'suspension', label: 'Suspensión' },
    ],
  },
  {
    label: 'Deducciones - Embargos',
    options: [
      { value: 'embargo_judicial', label: 'Embargo Judicial' },
      { value: 'embargo_alimentos', label: 'Embargo de Alimentos' },
      { value: 'embargo_conyugal', label: 'Embargo Conyugal' },
    ],
  },
  {
    label: 'Deducciones - Libranzas y Préstamos',
    options: [
      { value: 'libranza', label: 'Libranza Bancaria' },
      { value: 'prestamo_empresa', label: 'Préstamo de Empresa' },
      { value: 'anticipo_nomina', label: 'Anticipo de Nómina' },
    ],
  },
  {
    label: 'Deducciones - Aportes Voluntarios',
    options: [
      { value: 'aporte_afc', label: 'Aporte AFC' },
      { value: 'aporte_voluntario_pension', label: 'Aporte Voluntario a Pensión' },
      { value: 'aporte_cooperativa', label: 'Aporte a Cooperativa' },
      { value: 'fondo_empleados', label: 'Fondo de Empleados' },
      { value: 'sindicato', label: 'Cuota Sindical' },
    ],
  },
  {
    label: 'Otros Descuentos',
    options: [
      { value: 'descuento_salud_prepagada', label: 'Medicina Prepagada' },
      { value: 'descuento_plan_complementario', label: 'Plan Complementario de Salud' },
      { value: 'otro_descuento', label: 'Otro Descuento' },
    ],
  },
];

/** Lista plana de todos los tipos para búsqueda rápida */
export const TIPOS_NOVEDAD: TipoNovedadOption[] = TIPOS_NOVEDAD_AGRUPADOS.flatMap(g => g.options);

// ═══════════════════════════════════════════════════════════════════
// FACTORES LEGALES CST Colombia (Arts. 168-183)
// ═══════════════════════════════════════════════════════════════════

/**
 * Factores de cálculo para horas extras y recargos (CST Colombia).
 * - Horas extras: se paga hora completa × factor
 * - Recargos: se paga solo el % adicional (el salario base ya cubre la hora ordinaria)
 */
const FACTORES_CALCULO: Record<string, { factor: number; esRecargo: boolean; label: string }> = {
  horas_extras_diurnas:           { factor: 1.25, esRecargo: false, label: '25% sobre hora ordinaria' },
  horas_extras_nocturnas:         { factor: 1.75, esRecargo: false, label: '75% sobre hora ordinaria' },
  horas_extras_diurnas_festivas:  { factor: 2.00, esRecargo: false, label: '100% sobre hora ordinaria' },
  horas_extras_nocturnas_festivas:{ factor: 2.50, esRecargo: false, label: '150% sobre hora ordinaria' },
  recargo_nocturno:               { factor: 0.35, esRecargo: true,  label: '35% recargo sobre hora ordinaria' },
  recargo_dominical_festivo:      { factor: 0.75, esRecargo: true,  label: '75% recargo dominical/festivo' },
  recargo_nocturno_festivo:       { factor: 1.10, esRecargo: true,  label: '110% recargo nocturno festivo' },
};

const HORAS_MENSUALES = 240; // Jornada legal completa: 48h/semana × 5 semanas

/**
 * Calcula el valor de una hora ordinaria
 * @param salarioBasico Salario mensual del empleado
 */
function calcularValorHora(salarioBasico: number): number {
  return salarioBasico / HORAS_MENSUALES;
}

/**
 * Calcula el valor de horas extras o recargos
 */
function calcularValorHorasExtra(salarioBasico: number, tipo: string, cantidadHoras: number): number {
  const config = FACTORES_CALCULO[tipo];
  if (!config) return 0;
  const valorHora = calcularValorHora(salarioBasico);
  return Math.round(valorHora * config.factor * cantidadHoras);
}

// ═══════════════════════════════════════════════════════════════════
// CLASIFICACIÓN AUTOMÁTICA
// ═══════════════════════════════════════════════════════════════════

type CategoriaInfo = {
  categoria: 'devengado' | 'deduccion' | 'ausencia' | 'otro';
  clasificacion_operativa: string;
  requiereCantidadHoras: boolean;
  requiereFechaFin: boolean;
  requireDiagnostico: boolean;
  requiereEmbargo: boolean;
  requiereLibranza: boolean;
  valorAutocalculable: boolean;
  frecuenciaDefault: 'unica' | 'periodica' | 'permanente';
  /**
   * 'flotante' → no se vincula a un periodo específico; el motor la aplica
   *              automáticamente a todos los periodos que se solapan con las fechas.
   * 'periodo'  → debe asignarse a un periodo de nómina abierto.
   */
  modoDefault: 'flotante' | 'periodo';
  /**
   * Indica si este tipo de novedad genera un derecho de recobro:
   * la empresa anticipa el salario y luego recupera esos recursos de la EPS o la ARL.
   * El recobro se registra como ingreso en el módulo presupuestal (Reconocimiento → Recaudo).
   */
  generaRecobro: boolean;
  entidadRecobro: 'eps' | 'arl' | null;
};

const SIN_RECOBRO = { generaRecobro: false, entidadRecobro: null } as const;
const RECOBRO_EPS = { generaRecobro: true, entidadRecobro: 'eps' } as const;
const RECOBRO_ARL = { generaRecobro: true, entidadRecobro: 'arl' } as const;

function getInfoTipo(tipo: string): CategoriaInfo {
  // Horas extras → por periodo (ocurren dentro de un quincena/mes concreto)
  if (tipo.startsWith('horas_extras_')) {
    return { categoria: 'devengado', clasificacion_operativa: 'hora_extra', requiereCantidadHoras: true, requiereFechaFin: false, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: true, frecuenciaDefault: 'unica', modoDefault: 'periodo', ...SIN_RECOBRO };
  }
  // Recargos → por periodo
  if (tipo.startsWith('recargo_')) {
    return { categoria: 'devengado', clasificacion_operativa: 'recargo', requiereCantidadHoras: true, requiereFechaFin: false, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: true, frecuenciaDefault: 'unica', modoDefault: 'periodo', ...SIN_RECOBRO };
  }
  // Bonificaciones y primas → por periodo (pago puntual en un período)
  if (tipo.startsWith('bonificacion') || tipo.startsWith('prima_')) {
    return { categoria: 'devengado', clasificacion_operativa: 'bonificacion', requiereCantidadHoras: false, requiereFechaFin: false, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'unica', modoDefault: 'periodo', ...SIN_RECOBRO };
  }
  // Auxilios (backward compat — ya no aparecen en el formulario) → flotante permanente
  if (tipo.startsWith('auxilio_')) {
    return { categoria: 'devengado', clasificacion_operativa: 'auxilio', requiereCantidadHoras: false, requiereFechaFin: false, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'permanente', modoDefault: 'flotante', ...SIN_RECOBRO };
  }
  // Comisiones y otros devengados → por periodo
  if (['comision', 'viaticos', 'gastos_representacion', 'otro_devengado'].includes(tipo)) {
    return { categoria: 'devengado', clasificacion_operativa: 'comision', requiereCantidadHoras: false, requiereFechaFin: false, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'unica', modoDefault: 'periodo', ...SIN_RECOBRO };
  }
  // Vacaciones → flotante (pueden abarcar varios períodos)
  if (tipo.startsWith('vacaciones')) {
    return { categoria: 'ausencia', clasificacion_operativa: 'vacacion', requiereCantidadHoras: false, requiereFechaFin: true, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'unica', modoDefault: 'flotante', ...SIN_RECOBRO };
  }
  // Incapacidades EPS (enfermedad general, maternidad, paternidad) → recobro EPS
  if (['incapacidad_enfermedad_general', 'incapacidad_maternidad', 'incapacidad_paternidad'].includes(tipo)) {
    return { categoria: 'ausencia', clasificacion_operativa: 'incapacidad', requiereCantidadHoras: false, requiereFechaFin: true, requireDiagnostico: true, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'unica', modoDefault: 'flotante', ...RECOBRO_EPS };
  }
  // Incapacidades ARL (accidente de trabajo, enfermedad laboral) → recobro ARL
  if (['incapacidad_accidente_trabajo', 'incapacidad_enfermedad_laboral'].includes(tipo)) {
    return { categoria: 'ausencia', clasificacion_operativa: 'incapacidad', requiereCantidadHoras: false, requiereFechaFin: true, requireDiagnostico: true, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'unica', modoDefault: 'flotante', ...RECOBRO_ARL };
  }
  // Licencias de maternidad/paternidad → recobro EPS
  if (['licencia_maternidad', 'licencia_paternidad'].includes(tipo)) {
    return { categoria: 'ausencia', clasificacion_operativa: 'licencia', requiereCantidadHoras: false, requiereFechaFin: true, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'unica', modoDefault: 'flotante', ...RECOBRO_EPS };
  }
  // Demás licencias y suspensiones → flotante sin recobro
  if (tipo.startsWith('licencia_') || tipo === 'suspension') {
    return { categoria: 'ausencia', clasificacion_operativa: 'licencia', requiereCantidadHoras: false, requiereFechaFin: true, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'unica', modoDefault: 'flotante', ...SIN_RECOBRO };
  }
  // Embargos → flotante permanente (se descuenta cada mes hasta orden contraria)
  if (tipo.startsWith('embargo_')) {
    return { categoria: 'deduccion', clasificacion_operativa: 'embargo', requiereCantidadHoras: false, requiereFechaFin: false, requireDiagnostico: false, requiereEmbargo: true, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'permanente', modoDefault: 'flotante', ...SIN_RECOBRO };
  }
  // Libranzas y préstamos → flotante periódico (cuotas hasta saldo = 0)
  if (['libranza', 'prestamo_empresa', 'anticipo_nomina'].includes(tipo)) {
    return { categoria: 'deduccion', clasificacion_operativa: 'libranza', requiereCantidadHoras: false, requiereFechaFin: false, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: true, valorAutocalculable: false, frecuenciaDefault: 'periodica', modoDefault: 'flotante', ...SIN_RECOBRO };
  }
  // Aportes voluntarios y sindicato → flotante permanente
  if (['aporte_afc', 'aporte_voluntario_pension', 'aporte_cooperativa', 'fondo_empleados', 'sindicato'].includes(tipo)) {
    return { categoria: 'deduccion', clasificacion_operativa: 'deduccion_voluntaria', requiereCantidadHoras: false, requiereFechaFin: false, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'permanente', modoDefault: 'flotante', ...SIN_RECOBRO };
  }
  // Otros descuentos (prepagada, plan complementario) → flotante permanente
  if (['descuento_salud_prepagada', 'descuento_plan_complementario', 'otro_descuento'].includes(tipo)) {
    return { categoria: 'deduccion', clasificacion_operativa: 'deduccion_voluntaria', requiereCantidadHoras: false, requiereFechaFin: false, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'permanente', modoDefault: 'flotante', ...SIN_RECOBRO };
  }
  // Retroactivos (backward compat — ya se manejan en módulo Retroactivos) → por periodo
  if (tipo.startsWith('retroactivo_')) {
    return { categoria: 'devengado', clasificacion_operativa: 'otro', requiereCantidadHoras: false, requiereFechaFin: false, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'unica', modoDefault: 'periodo', ...SIN_RECOBRO };
  }
  return { categoria: 'otro', clasificacion_operativa: 'otro', requiereCantidadHoras: false, requiereFechaFin: false, requireDiagnostico: false, requiereEmbargo: false, requiereLibranza: false, valorAutocalculable: false, frecuenciaDefault: 'unica', modoDefault: 'periodo', ...SIN_RECOBRO };
}

// ═══════════════════════════════════════════════════════════════════
// SCHEMA ZOD
// ═══════════════════════════════════════════════════════════════════

export const novedadFormSchema = z.object({
  periodo_id: z.number().nullable().optional(),
  empleado_id: z.number().min(1, 'Seleccione un empleado'),
  tipo: z.string().min(1, 'Seleccione el tipo de novedad'),
  fecha_inicio: z.string().min(1, 'La fecha de inicio es requerida'),
  fecha_fin: z.string().optional(),
  cantidad: z.number().min(0).default(0),
  valor: z.number().min(0, 'El valor debe ser mayor o igual a 0').default(0),
  porcentaje: z.number().min(0).max(100).default(0),
  frecuencia: z.string().default('unica'),
  numero_cuotas: z.number().min(1).default(1),
  // Incapacidad
  diagnostico: z.string().optional(),
  codigo_diagnostico: z.string().optional(),
  entidad_pago: z.string().optional(),
  // Embargo
  numero_proceso: z.string().optional(),
  juzgado: z.string().optional(),
  beneficiario_embargo: z.string().optional(),
  // Libranza
  entidad_financiera: z.string().optional(),
  numero_obligacion: z.string().optional(),
  // General
  observaciones: z.string().optional(),
});

export type NovedadFormValues = z.infer<typeof novedadFormSchema>;

// Mantener compatibilidad: alias con el schema anterior
export const baseNovedadSchema = novedadFormSchema;

// ═══════════════════════════════════════════════════════════════════
// COMPONENTE: NovedadFormCard
// ═══════════════════════════════════════════════════════════════════

interface NovedadFormCardProps {
  editingId?: number | null;
  onClose: () => void;
  onSuccess: () => void;
}

export function NovedadFormCard({ editingId, onClose, onSuccess }: NovedadFormCardProps) {
  const [salarioEmpleado, setSalarioEmpleado] = React.useState<number>(0);
  const [isPending, setIsPending] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [tipoPopoverOpen, setTipoPopoverOpen] = useState(false);

  const form = useForm<NovedadFormValues>({
    resolver: zodResolver(novedadFormSchema),
    defaultValues: {
      periodo_id: undefined,
      empleado_id: 0,
      tipo: '',
      fecha_inicio: '',
      fecha_fin: '',
      cantidad: 0,
      valor: 0,
      porcentaje: 0,
      frecuencia: 'unica',
      numero_cuotas: 1,
      diagnostico: '',
      codigo_diagnostico: '',
      entidad_pago: '',
      numero_proceso: '',
      juzgado: '',
      beneficiario_embargo: '',
      entidad_financiera: '',
      numero_obligacion: '',
      observaciones: '',
    },
  });

  const tipoSeleccionado = form.watch('tipo');
  const cantidadHoras = form.watch('cantidad');
  const infoTipo = useMemo(() => getInfoTipo(tipoSeleccionado), [tipoSeleccionado]);
  const factorCalculo = FACTORES_CALCULO[tipoSeleccionado];
  const esFlotante = tipoSeleccionado ? infoTipo.modoDefault === 'flotante' : false;

  // Auto-calcular valor para horas extras y recargos
  useEffect(() => {
    if (infoTipo.valorAutocalculable && salarioEmpleado > 0 && cantidadHoras > 0) {
      const valorCalculado = calcularValorHorasExtra(salarioEmpleado, tipoSeleccionado, cantidadHoras);
      form.setValue('valor', valorCalculado);
    }
  }, [tipoSeleccionado, cantidadHoras, salarioEmpleado, infoTipo.valorAutocalculable, form]);

  // Setear frecuencia por defecto cuando cambia el tipo
  useEffect(() => {
    if (tipoSeleccionado) {
      form.setValue('frecuencia', infoTipo.frecuenciaDefault);
    }
  }, [tipoSeleccionado, infoTipo.frecuenciaDefault, form]);

  // Las novedades flotantes no se vinculan a un periodo — limpiar periodo_id
  useEffect(() => {
    if (esFlotante) {
      form.setValue('periodo_id', null);
    }
  }, [esFlotante, form]);

  const handleEmpleadoChange = (empleado: Empleado | null) => {
    form.setValue('empleado_id', empleado?.id || 0);
    // salario_basico en Empleado, salario_base en EmpleadoListItem
    const salario = empleado?.salario_basico
      ?? (empleado as Record<string, unknown>)?.salario_base as number
      ?? 0;
    setSalarioEmpleado(salario);
  };

  const handleSubmit = async (data: NovedadFormValues) => {
    setIsPending(true);
    setError(null);
    try {
      const info = getInfoTipo(data.tipo);
      const flotante = info.modoDefault === 'flotante';

      // Las novedades por-periodo requieren un periodo seleccionado
      if (!flotante && (!data.periodo_id || data.periodo_id < 1)) {
        setError('Seleccione el periodo de nómina para esta novedad');
        setIsPending(false);
        return;
      }

      const payload = {
        ...data,
        periodo_id: flotante ? null : data.periodo_id,
        categoria: info.categoria,
        clasificacion_operativa: info.clasificacion_operativa,
      };

      if (editingId) {
        await novedadService.actualizar(editingId, payload);
      } else {
        await novedadService.crear(payload);
      }
      onSuccess();
      onClose();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Error al guardar la novedad';
      setError(msg);
    } finally {
      setIsPending(false);
    }
  };

  const valorHoraDisplay = salarioEmpleado > 0
    ? new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 2 }).format(calcularValorHora(salarioEmpleado))
    : null;

  return (
    <div className="space-y-6">
      <Card className="relative">
        <Button
          variant="ghost" size="icon"
          className="absolute right-4 top-4"
          onClick={onClose}
        >
          <XIcon className="h-4 w-4" />
        </Button>

        <CardHeader>
          <CardTitle style={{ color: gespreconTheme.colors.primary }}>
            {editingId ? 'Editar Novedad' : 'Nueva Novedad'}
          </CardTitle>
        </CardHeader>

        <CardContent>
          <Form {...form}>
            <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-6">
              {error && (
                <div className="flex items-center gap-2 p-3 rounded-md bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 text-sm">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  {error}
                </div>
              )}

              {/* ─── SECCIÓN: Periodo y Empleado ─── */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {esFlotante ? (
                  <div className="flex items-start gap-2 p-3 rounded-md bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 text-blue-700 dark:text-blue-300 text-sm col-span-1">
                    <Info className="h-4 w-4 mt-0.5 shrink-0" />
                    <span>
                      <strong>Novedad flotante</strong> — no se asigna a un periodo fijo. El motor la
                      aplicará automáticamente a cada periodo de nómina que se solape con las fechas registradas.
                    </span>
                  </div>
                ) : (
                  <FormField
                    control={form.control}
                    name="periodo_id"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Periodo *</FormLabel>
                        <FormControl>
                          <PeriodoSelector
                            value={field.value ?? undefined}
                            onChange={(val) => field.onChange(val ?? null)}
                            soloAbiertos
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                )}

                <FormField
                  control={form.control}
                  name="empleado_id"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Empleado *</FormLabel>
                      <FormControl>
                        <EmpleadoSelector
                          value={field.value || undefined}
                          onChange={handleEmpleadoChange}
                        />
                      </FormControl>
                      {salarioEmpleado > 0 && (
                        <FormDescription>
                          Salario: {new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 2 }).format(salarioEmpleado)}
                        </FormDescription>
                      )}
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <Separator />

              {/* ─── SECCIÓN: Tipo de Novedad ─── */}
              <FormField
                control={form.control}
                name="tipo"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Tipo de Novedad *</FormLabel>
                    <Popover open={tipoPopoverOpen} onOpenChange={setTipoPopoverOpen}>
                      <PopoverTrigger asChild>
                        <FormControl>
                          <Button
                            variant="outline"
                            role="combobox"
                            aria-expanded={tipoPopoverOpen}
                            className={cn(
                              'w-full justify-between font-normal',
                              !field.value && 'text-muted-foreground',
                            )}
                          >
                            <span className="truncate">
                              {field.value
                                ? TIPOS_NOVEDAD.find((t) => t.value === field.value)?.label
                                : 'Seleccione el tipo de novedad...'}
                            </span>
                            <ChevronsUpDown className="ml-2 h-4 w-4 shrink-0 opacity-50" />
                          </Button>
                        </FormControl>
                      </PopoverTrigger>
                      <PopoverContent className="w-[380px] p-0" align="start">
                        <Command>
                          <CommandInput placeholder="Buscar tipo de novedad..." />
                          <CommandList className="max-h-[320px]">
                            <CommandEmpty>Sin resultados.</CommandEmpty>
                            {TIPOS_NOVEDAD_AGRUPADOS.map((grupo, idx) => (
                              <React.Fragment key={grupo.label}>
                                {idx > 0 && <CommandSeparator />}
                                <CommandGroup heading={grupo.label}>
                                  {grupo.options.map((opt) => (
                                    <CommandItem
                                      key={opt.value}
                                      value={opt.label}
                                      onSelect={() => {
                                        field.onChange(opt.value);
                                        setTipoPopoverOpen(false);
                                      }}
                                    >
                                      <Check className={cn('mr-2 h-4 w-4 shrink-0', field.value === opt.value ? 'opacity-100' : 'opacity-0')} />
                                      {opt.label}
                                    </CommandItem>
                                  ))}
                                </CommandGroup>
                              </React.Fragment>
                            ))}
                          </CommandList>
                        </Command>
                      </PopoverContent>
                    </Popover>
                    {tipoSeleccionado && (
                      <div className="flex gap-2 mt-1">
                        <Badge variant="outline" className="text-xs">
                          {infoTipo.categoria === 'devengado' ? 'Devengado' :
                           infoTipo.categoria === 'deduccion' ? 'Deducción' :
                           infoTipo.categoria === 'ausencia' ? 'Ausencia' : 'Otro'}
                        </Badge>
                        <Badge variant="outline" className={cn('text-xs', infoTipo.modoDefault === 'flotante' ? 'text-violet-600 dark:text-violet-400 border-violet-300 dark:border-violet-700' : 'text-indigo-600 dark:text-indigo-400 border-indigo-300 dark:border-indigo-700')}>
                          {infoTipo.modoDefault === 'flotante' ? 'Flotante' : 'Con período'}
                        </Badge>
                        {infoTipo.valorAutocalculable && (
                          <Badge variant="secondary" className="text-xs">
                            <Calculator className="h-3 w-3 mr-1" />
                            Cálculo automático
                          </Badge>
                        )}
                        {infoTipo.generaRecobro && (
                          <Badge variant="outline" className="text-xs text-amber-700 dark:text-amber-400 border-amber-400 dark:border-amber-600">
                            Recobro {infoTipo.entidadRecobro?.toUpperCase()}
                          </Badge>
                        )}
                      </div>
                    )}
                    <FormMessage />
                  </FormItem>
                )}
              />

              {/* ─── SECCIÓN: Fechas ─── */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="fecha_inicio"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Fecha Inicio *</FormLabel>
                      <FormControl>
                        <FechaHabilPicker
                          value={field.value || ''}
                          onChange={field.onChange}
                          soloHabiles={false}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {infoTipo.requiereFechaFin && (
                  <FormField
                    control={form.control}
                    name="fecha_fin"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Fecha Fin</FormLabel>
                        <FormControl>
                          <FechaHabilPicker
                            value={field.value || ''}
                            onChange={field.onChange}
                            soloHabiles={false}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                )}
              </div>

              {/* ─── SECCIÓN: Horas y Valor (para HE y Recargos) ─── */}
              {infoTipo.requiereCantidadHoras && (
                <>
                  <Separator />
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <FormField
                      control={form.control}
                      name="cantidad"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Cantidad de Horas *</FormLabel>
                          <FormControl>
                            <Input
                              type="number"
                              step="0.5"
                              min="0.5"
                              placeholder="Ej: 8"
                              value={field.value || ''}
                              onChange={(e) => field.onChange(parseFloat(e.target.value) || 0)}
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    {factorCalculo && (
                      <div className="flex flex-col justify-center">
                        <p className="text-xs text-muted-foreground">Factor legal</p>
                        <p className="font-semibold text-lg">{factorCalculo.factor}x</p>
                        <p className="text-xs text-muted-foreground">{factorCalculo.label}</p>
                        {valorHoraDisplay && (
                          <p className="text-xs text-muted-foreground mt-1">
                            Valor hora: {valorHoraDisplay}
                          </p>
                        )}
                      </div>
                    )}

                    <FormField
                      control={form.control}
                      name="valor"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Valor Calculado</FormLabel>
                          <FormControl>
                            <Input
                              type="number"
                              step="1"
                              readOnly={infoTipo.valorAutocalculable && salarioEmpleado > 0}
                              className={infoTipo.valorAutocalculable && salarioEmpleado > 0 ? 'bg-muted' : ''}
                              value={field.value || ''}
                              onChange={(e) => field.onChange(parseFloat(e.target.value) || 0)}
                            />
                          </FormControl>
                          {infoTipo.valorAutocalculable && salarioEmpleado > 0 && (
                            <FormDescription>
                              = {cantidadHoras}h × {valorHoraDisplay} × {factorCalculo?.factor}
                            </FormDescription>
                          )}
                          {infoTipo.valorAutocalculable && salarioEmpleado <= 0 && (
                            <FormDescription className="text-amber-600">
                              Seleccione un empleado para calcular automáticamente
                            </FormDescription>
                          )}
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>
                </>
              )}

              {/* ─── SECCIÓN: Valor Manual (no auto-calculable) ─── */}
              {!infoTipo.requiereCantidadHoras && tipoSeleccionado && (
                <>
                  <Separator />
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <FormField
                      control={form.control}
                      name="valor"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Valor *</FormLabel>
                          <FormControl>
                            <Input
                              type="number"
                              step="1"
                              placeholder="Ingrese el valor"
                              value={field.value || ''}
                              onChange={(e) => field.onChange(parseFloat(e.target.value) || 0)}
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    {/* Porcentaje para embargos y deducciones */}
                    {(infoTipo.requiereEmbargo || infoTipo.clasificacion_operativa === 'deduccion_voluntaria') && (
                      <FormField
                        control={form.control}
                        name="porcentaje"
                        render={({ field }) => (
                          <FormItem>
                            <FormLabel>Porcentaje (%)</FormLabel>
                            <FormControl>
                              <Input
                                type="number"
                                step="0.01"
                                min="0"
                                max="100"
                                placeholder="Ej: 20"
                                value={field.value || ''}
                                onChange={(e) => field.onChange(parseFloat(e.target.value) || 0)}
                              />
                            </FormControl>
                            <FormDescription>
                              Si usa %, el valor se calcula sobre el salario mensual
                            </FormDescription>
                            <FormMessage />
                          </FormItem>
                        )}
                      />
                    )}
                  </div>
                </>
              )}

              {/* ─── SECCIÓN: Frecuencia (libranzas, embargos, deducciones permanentes) ─── */}
              {(['periodica', 'permanente'].includes(infoTipo.frecuenciaDefault) || infoTipo.requiereLibranza) && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <FormField
                    control={form.control}
                    name="frecuencia"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Frecuencia</FormLabel>
                        <Select onValueChange={field.onChange} value={field.value}>
                          <FormControl>
                            <SelectTrigger>
                              <SelectValue />
                            </SelectTrigger>
                          </FormControl>
                          <SelectContent>
                            <SelectItem value="unica">Única (un solo pago)</SelectItem>
                            <SelectItem value="periodica">Periódica (por cuotas)</SelectItem>
                            <SelectItem value="permanente">Permanente (hasta retiro)</SelectItem>
                          </SelectContent>
                        </Select>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  {form.watch('frecuencia') === 'periodica' && (
                    <FormField
                      control={form.control}
                      name="numero_cuotas"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Número de Cuotas</FormLabel>
                          <FormControl>
                            <Input
                              type="number"
                              min="1"
                              value={field.value || ''}
                              onChange={(e) => field.onChange(parseInt(e.target.value) || 1)}
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  )}
                </div>
              )}

              {/* ─── SECCIÓN: Datos de Incapacidad ─── */}
              {infoTipo.requireDiagnostico && (
                <>
                  <Separator />
                  <h4 className="text-sm font-semibold text-muted-foreground">Datos de Incapacidad</h4>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <FormField
                      control={form.control}
                      name="diagnostico"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Diagnóstico</FormLabel>
                          <FormControl>
                            <Input placeholder="Descripción del diagnóstico" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    <FormField
                      control={form.control}
                      name="codigo_diagnostico"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Código CIE-10</FormLabel>
                          <FormControl>
                            <Input placeholder="Ej: J06.9" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    <FormField
                      control={form.control}
                      name="entidad_pago"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Entidad que Paga</FormLabel>
                          <Select onValueChange={field.onChange} value={field.value}>
                            <FormControl>
                              <SelectTrigger>
                                <SelectValue placeholder="Seleccione..." />
                              </SelectTrigger>
                            </FormControl>
                            <SelectContent>
                              <SelectItem value="empleador">Empleador (días 1-2)</SelectItem>
                              <SelectItem value="eps">EPS (día 3 en adelante)</SelectItem>
                              <SelectItem value="arl">ARL (accidente laboral)</SelectItem>
                            </SelectContent>
                          </Select>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>
                </>
              )}

              {/* ─── SECCIÓN: Datos de Embargo ─── */}
              {infoTipo.requiereEmbargo && (
                <>
                  <Separator />
                  <h4 className="text-sm font-semibold text-muted-foreground">Datos del Embargo</h4>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <FormField
                      control={form.control}
                      name="numero_proceso"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>N° Proceso</FormLabel>
                          <FormControl>
                            <Input placeholder="Número del proceso judicial" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    <FormField
                      control={form.control}
                      name="juzgado"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Juzgado</FormLabel>
                          <FormControl>
                            <Input placeholder="Juzgado que ordena" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    <FormField
                      control={form.control}
                      name="beneficiario_embargo"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Beneficiario</FormLabel>
                          <FormControl>
                            <Input placeholder="Nombre del beneficiario" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>
                </>
              )}

              {/* ─── SECCIÓN: Datos de Libranza ─── */}
              {infoTipo.requiereLibranza && (
                <>
                  <Separator />
                  <h4 className="text-sm font-semibold text-muted-foreground">Datos de la Libranza/Préstamo</h4>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <FormField
                      control={form.control}
                      name="entidad_financiera"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Entidad Financiera</FormLabel>
                          <FormControl>
                            <Input placeholder="Nombre del banco o cooperativa" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    <FormField
                      control={form.control}
                      name="numero_obligacion"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>N° de Obligación</FormLabel>
                          <FormControl>
                            <Input placeholder="Número de la obligación financiera" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>
                </>
              )}

              {/* ─── SECCIÓN: Aviso de Recobro EPS/ARL ─── */}
              {infoTipo.generaRecobro && (
                <>
                  <Separator />
                  <div className="flex gap-3 p-3 rounded-md bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-300 text-sm">
                    <Info className="h-4 w-4 shrink-0 mt-0.5" />
                    <div>
                      <p className="font-medium">
                        Esta novedad genera recobro a la {infoTipo.entidadRecobro?.toUpperCase()}
                      </p>
                      <p className="text-xs mt-1 text-amber-700 dark:text-amber-400">
                        La empresa anticipa el salario completo y luego recupera esos recursos de la {infoTipo.entidadRecobro?.toUpperCase()}.
                        Cuando reciba el pago, regístrelo en <strong>Presupuestal → Ingresos</strong> (Reconocimiento → Recaudo).
                      </p>
                    </div>
                  </div>
                </>
              )}

              {/* ─── SECCIÓN: Observaciones ─── */}
              <FormField
                control={form.control}
                name="observaciones"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Observaciones</FormLabel>
                    <FormControl>
                      <Textarea
                        placeholder="Observaciones adicionales..."
                        rows={2}
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              {/* ─── Botones ─── */}
              <div className="flex justify-end gap-2 pt-4">
                <Button type="button" variant="outline" onClick={onClose}>
                  Cancelar
                </Button>
                <Button
                  type="submit"
                  disabled={isPending}
                  style={{ backgroundColor: gespreconTheme.colors.primary, color: 'white' }}
                >
                  {isPending ? 'Guardando...' : 'Guardar Novedad'}
                </Button>
              </div>
            </form>
          </Form>
        </CardContent>
      </Card>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════
// GUÍA DE NOVEDADES — Ficha de orientación por tipo
// ═══════════════════════════════════════════════════════════════════

type ModoRegistro = 'periodo' | 'flotante' | 'ambos';
type FrecuenciaGuia = 'unica' | 'periodica' | 'permanente';

interface EntradaGuia {
  tipo: string;
  nombre: string;
  cuando: string;
  nota?: string;
  /** Documentos de soporte exigidos para registrar la novedad */
  documentos: string;
  /** Efecto directo en la colilla de pago */
  efecto: string;
  frecuencia: FrecuenciaGuia;
  modo: ModoRegistro;
}

interface CategoriaGuia {
  id: string;
  titulo: string;
  descripcion: string;
  color: string;
  entradas: EntradaGuia[];
}

const GUIA_CATEGORIAS: CategoriaGuia[] = [
  {
    id: 'horas-extras',
    titulo: 'Horas Extras y Recargos',
    descripcion: 'Compensación por trabajo fuera de la jornada ordinaria o en días especiales.',
    color: 'bg-amber-50 dark:bg-amber-950/30 border-amber-200 dark:border-amber-800',
    entradas: [
      {
        tipo: 'hora_extra_diurna', nombre: 'H. Extra Diurna (HED +25%)',
        cuando: 'Al trabajar horas adicionales entre 6:00 a.m. y 10:00 p.m. en días ordinarios.',
        documentos: 'Planilla de horas extras aprobada por el jefe inmediato + registro de asistencia o marcación biométrica.',
        efecto: 'Aumenta devengado. Constituye salario → sí afecta base prestacional.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'hora_extra_nocturna', nombre: 'H. Extra Nocturna (HEN +75%)',
        cuando: 'Al trabajar horas adicionales entre 10:00 p.m. y 6:00 a.m.',
        documentos: 'Planilla de horas extras aprobada por el jefe inmediato + registro de asistencia nocturno.',
        efecto: 'Aumenta devengado. Constituye salario → sí afecta base prestacional.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'hora_extra_dominical_diurna', nombre: 'H. Extra Dom/Fest Diurna (HEDD +100%)',
        cuando: 'Al trabajar horas adicionales en domingo o festivo durante el día.',
        documentos: 'Planilla de HE aprobada + registro de asistencia + justificación del servicio dominical.',
        efecto: 'Aumenta devengado. Constituye salario → sí afecta base prestacional.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'hora_extra_dominical_nocturna', nombre: 'H. Extra Dom/Fest Nocturna (HEDN +150%)',
        cuando: 'Al trabajar horas adicionales en domingo o festivo durante la noche.',
        documentos: 'Planilla de HE aprobada + registro de asistencia nocturno + justificación del servicio.',
        efecto: 'Aumenta devengado. Constituye salario → sí afecta base prestacional.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'recargo_nocturno', nombre: 'Recargo Nocturno (RN +35%)',
        cuando: 'Al trabajar dentro de la jornada normal pero en horario nocturno (10pm–6am), sin exceder la jornada.',
        documentos: 'Registro de turno nocturno firmado por el jefe de área.',
        efecto: 'Aumenta devengado (solo el porcentaje adicional; el salario base ya cubre la hora ordinaria). Constituye salario.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'recargo_dominical_festivo', nombre: 'Recargo Dom/Fest (RDF +75%)',
        cuando: 'Al trabajar en domingo o festivo dentro de la jornada ordinaria.',
        documentos: 'Registro de turno dominical/festivo firmado + justificación del servicio.',
        efecto: 'Aumenta devengado (solo el recargo). Constituye salario.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'recargo_nocturno_dominical', nombre: 'Recargo Nocturno Dom/Fest (RND +110%)',
        cuando: 'Al trabajar de noche en domingo o festivo dentro de la jornada ordinaria.',
        documentos: 'Registro de turno nocturno dominical firmado + justificación del servicio.',
        efecto: 'Aumenta devengado (solo el recargo). Constituye salario.',
        frecuencia: 'unica', modo: 'periodo',
      },
    ],
  },
  {
    id: 'bonificaciones',
    titulo: 'Bonificaciones y Primas',
    descripcion: 'Pagos adicionales reconocidos por el empleador, salariales o no salariales.',
    color: 'bg-green-50 dark:bg-green-950/30 border-green-200 dark:border-green-800',
    entradas: [
      {
        tipo: 'bonificacion', nombre: 'Bonificación',
        cuando: 'Reconocimiento salarial adicional pactado en contrato o convención colectiva.',
        documentos: 'Cláusula contractual o acta de convención colectiva + acto administrativo de reconocimiento.',
        efecto: 'Aumenta devengado. Constituye salario → sí afecta base de prestaciones sociales.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'bonificacion_ocasional', nombre: 'Bonificación Ocasional',
        cuando: 'Pago esporádico no constitutivo de salario (Ley 50/1990 Art. 128). No se incluye en base prestacional.',
        documentos: 'Acto administrativo indicando explícitamente el carácter no salarial del pago + aprobación del nominador.',
        efecto: 'Aumenta devengado. NO constituye salario → no afecta base prestacional ni PILA.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'prima_tecnica', nombre: 'Prima Técnica',
        cuando: 'Prima por nivel técnico, especialización o grado del cargo, reconocida en reglamento interno o decreto.',
        documentos: 'Resolución o acto administrativo de reconocimiento + certificado de estudios o especialización si aplica.',
        efecto: 'Aumenta devengado. Generalmente constituye salario según reglamento; verificar norma que la crea.',
        frecuencia: 'unica', modo: 'periodo',
      },
    ],
  },
  {
    id: 'comisiones',
    titulo: 'Comisiones y Otros Devengados',
    descripcion: 'Ingresos adicionales por desempeño, desplazamientos o conceptos no clasificados.',
    color: 'bg-purple-50 dark:bg-purple-950/30 border-purple-200 dark:border-purple-800',
    entradas: [
      {
        tipo: 'comision', nombre: 'Comisión',
        cuando: 'Al cumplir metas o condiciones de comisión pactadas en el contrato.',
        documentos: 'Liquidación de comisión firmada con soporte de metas alcanzadas + cláusula contractual.',
        efecto: 'Aumenta devengado. Constituye salario → afecta base prestacional.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'viaticos', nombre: 'Viáticos',
        cuando: 'Al desplazarse fuera de la sede por motivos laborales (alojamiento, alimentación, transporte).',
        documentos: 'Comisión oficial o resolución de comisión + informe de viaje + facturas de soporte de los gastos.',
        efecto: 'Aumenta devengado. NO constituye salario cuando son de manutención y transporte (Art. 130 CST) → no afecta base prestacional.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'gastos_representacion', nombre: 'Gastos de Representación',
        cuando: 'Cuando el cargo implica representación institucional con gastos reconocidos normativamente.',
        documentos: 'Resolución que los reconoce + comprobantes de gastos efectuados.',
        efecto: 'Aumenta devengado. NO constituye salario (Art. 130 CST) → no afecta base prestacional.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'otro_devengado', nombre: 'Otro Devengado',
        cuando: 'Cualquier pago adicional que no encaje en las categorías anteriores.',
        documentos: 'Soporte contractual o acto administrativo que justifique el pago.',
        efecto: 'Aumenta devengado. Verificar si constituye o no salario según la naturaleza del concepto.',
        frecuencia: 'unica', modo: 'periodo',
      },
    ],
  },
  {
    id: 'incapacidades',
    titulo: 'Incapacidades',
    descripcion: 'Ausencias por enfermedad o accidente. Usar modo flotante si cruzan más de un período de nómina.',
    color: 'bg-orange-50 dark:bg-orange-950/30 border-orange-200 dark:border-orange-800',
    entradas: [
      {
        tipo: 'incapacidad_enfermedad_general', nombre: 'Incapacidad E. General (IEG)',
        cuando: 'Cuando el médico expide incapacidad por enfermedad no laboral.',
        nota: 'Si cruza dos períodos de nómina, crear una sola novedad flotante con las fechas completas; el motor calculará los días de cada período.',
        documentos: 'Certificado de incapacidad médica original expedido por la EPS o médico tratante, con código diagnóstico CIE-10.',
        efecto: 'Días 1–2: empleador reconoce al 66.67% del IBC. Días 3–90: EPS paga al 66.67%. Días 91–180: EPS paga al 50%. No descuenta días trabajados del sueldo.',
        frecuencia: 'unica', modo: 'flotante',
      },
      {
        tipo: 'incapacidad_accidente_trabajo', nombre: 'Incapacidad Accidente de Trabajo (IAT)',
        cuando: 'Desde el día 1 del accidente de trabajo. La ARL asume desde el primer día.',
        nota: 'Usar modo flotante si la incapacidad cruza períodos de nómina.',
        documentos: 'FURAT (Formato Único de Reporte de Accidente de Trabajo) + certificado de incapacidad expedido por la ARL.',
        efecto: 'ARL paga al 100% del IBC desde el día 1. El empleador anticipa y recobra a la ARL. No descuenta sueldo.',
        frecuencia: 'unica', modo: 'flotante',
      },
      {
        tipo: 'incapacidad_enfermedad_laboral', nombre: 'Incapacidad Enfermedad Laboral (IEL)',
        cuando: 'Enfermedad causada o agravada por condiciones de trabajo, calificada por la ARL.',
        nota: 'Usar modo flotante si cruza períodos.',
        documentos: 'Diagnóstico de enfermedad laboral por médico laboral + calificación de la ARL + certificado de incapacidad.',
        efecto: 'ARL paga al 100% del IBC. Similar tratamiento al accidente de trabajo. No descuenta sueldo.',
        frecuencia: 'unica', modo: 'flotante',
      },
    ],
  },
  {
    id: 'licencias',
    titulo: 'Licencias y Suspensiones',
    descripcion: 'Ausencias autorizadas o disciplinarias. Usar modo flotante si cruzan períodos.',
    color: 'bg-cyan-50 dark:bg-cyan-950/30 border-cyan-200 dark:border-cyan-800',
    entradas: [
      {
        tipo: 'licencia_maternidad', nombre: 'Licencia de Maternidad',
        cuando: 'Al nacimiento, adopción o parto de hijo. Duración: 18 semanas (Ley 1822/2017). Paga la EPS al 100%.',
        documentos: 'Certificado médico de embarazo o fecha probable de parto + registro civil de nacimiento o acta de adopción.',
        efecto: 'EPS paga 18 semanas al 100% del IBC. El empleador anticipa el salario y recobra a la EPS. No descuenta sueldo.',
        frecuencia: 'unica', modo: 'flotante',
      },
      {
        tipo: 'incapacidad_maternidad', nombre: 'Incapacidad por Maternidad',
        cuando: 'Cuando la EPS procesa la licencia de maternidad como incapacidad (según su sistema interno).',
        documentos: 'Mismos documentos de la licencia de maternidad. La EPS emite un certificado de incapacidad en lugar de licencia.',
        efecto: 'Igual que licencia de maternidad: EPS reembolsa al empleador el 100% del IBC por 18 semanas.',
        frecuencia: 'unica', modo: 'flotante',
      },
      {
        tipo: 'licencia_paternidad', nombre: 'Licencia de Paternidad',
        cuando: 'Al nacimiento o adopción del hijo. Duración: 2 semanas (Ley 2114/2021). Paga la EPS.',
        documentos: 'Registro civil de nacimiento del hijo o acta de adopción + afiliación a EPS vigente al momento del nacimiento.',
        efecto: 'EPS paga 2 semanas al 100% del IBC. El empleador anticipa y recobra. No descuenta sueldo.',
        frecuencia: 'unica', modo: 'flotante',
      },
      {
        tipo: 'incapacidad_paternidad', nombre: 'Incapacidad por Paternidad',
        cuando: 'Cuando la EPS procesa la licencia de paternidad como incapacidad.',
        documentos: 'Mismos documentos de la licencia de paternidad. La EPS emite certificado de incapacidad.',
        efecto: 'Igual que licencia de paternidad: EPS reembolsa al empleador el 100% del IBC por 2 semanas.',
        frecuencia: 'unica', modo: 'flotante',
      },
      {
        tipo: 'licencia_remunerada', nombre: 'Licencia Remunerada',
        cuando: 'Permiso con goce de sueldo autorizado por la entidad (calamidad doméstica, diligencias personales, etc.). Art. 57-6 CST.',
        documentos: 'Solicitud escrita del empleado + resolución o memorando de autorización del nominador o jefe inmediato.',
        efecto: 'No descuenta sueldo. El empleador asume el costo. Los días cuentan para prestaciones sociales.',
        frecuencia: 'unica', modo: 'flotante',
      },
      {
        tipo: 'licencia_no_remunerada', nombre: 'Licencia No Remunerada',
        cuando: 'Permiso sin goce de sueldo solicitado por el empleado y autorizado por la entidad.',
        documentos: 'Solicitud escrita del empleado + resolución o autorización del nominador. Notificación a seguridad social.',
        efecto: 'Descuenta los días del devengado. No cotiza a seguridad social durante los días de licencia.',
        frecuencia: 'unica', modo: 'flotante',
      },
      {
        tipo: 'licencia_luto', nombre: 'Licencia de Luto',
        cuando: 'Al fallecimiento de familiar hasta 2° de consanguinidad o 1° de afinidad. Duración: 5 días hábiles (Ley 1280/2009).',
        documentos: 'Registro civil de defunción + documento que acredite el parentesco (registro civil de nacimiento, matrimonio, etc.).',
        efecto: '5 días hábiles remunerados por el empleador. No descuenta sueldo. Días cuentan para prestaciones.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'suspension', nombre: 'Suspensión Disciplinaria',
        cuando: 'Sanción disciplinaria en firme impuesta al empleado mediante acto administrativo ejecutoriado.',
        documentos: 'Acto administrativo de sanción ejecutoriado + constancia de notificación al empleado.',
        efecto: 'Descuenta los días suspendidos del devengado. No cotiza a seguridad social esos días.',
        frecuencia: 'unica', modo: 'periodo',
      },
    ],
  },
  {
    id: 'deducciones-flotantes',
    titulo: 'Deducciones Recurrentes',
    descripcion: 'Descuentos que se aplican cada período mientras la obligación esté vigente. Registrar SIN período asignado (modo flotante, frecuencia permanente).',
    color: 'bg-red-50 dark:bg-red-950/30 border-red-200 dark:border-red-800',
    entradas: [
      {
        tipo: 'libranza', nombre: 'Libranza',
        cuando: 'Crédito con banco, cooperativa o fondo descontado directamente por nómina. Vigente hasta cancelar el saldo.',
        documentos: 'Contrato de libranza firmado entre el empleado y la entidad financiera + autorización de descuento por nómina.',
        efecto: 'Descuenta del neto cada período. No puede dejar al empleado con menos del salario mínimo vigente.',
        frecuencia: 'permanente', modo: 'flotante',
      },
      {
        tipo: 'embargo_judicial', nombre: 'Embargo Judicial',
        cuando: 'Por orden de un juzgado civil o laboral. Vigente mientras el juez no levante o modifique la medida.',
        documentos: 'Auto de embargo con número de proceso y juzgado + oficio de notificación al empleador como tercero embargado.',
        efecto: 'Descuenta del neto. Límite: 1/5 del salario neto mensual (Art. 154 CPL). El excedente es inembargable.',
        frecuencia: 'permanente', modo: 'flotante',
      },
      {
        tipo: 'embargo_alimentos', nombre: 'Embargo por Alimentos',
        cuando: 'Por cuota alimentaria ordenada judicialmente a favor de cónyuge, compañero(a) o hijos.',
        documentos: 'Providencia judicial con cuota alimentaria fijada + oficio de notificación al empleador.',
        efecto: 'Descuenta del neto. Límite: hasta el 50% del salario neto (Ley 1098/2006 Art. 129). Prevalece sobre otros embargos.',
        frecuencia: 'permanente', modo: 'flotante',
      },
      {
        tipo: 'embargo_conyugal', nombre: 'Embargo Conyugal',
        cuando: 'Por cuota de manutención conyugal ordenada por un juzgado de familia.',
        documentos: 'Providencia judicial con monto de la cuota + oficio de notificación al empleador.',
        efecto: 'Descuenta del neto. Aplican los mismos límites del embargo judicial estándar.',
        frecuencia: 'permanente', modo: 'flotante',
      },
      {
        tipo: 'sindicato', nombre: 'Cuota Sindical',
        cuando: 'El empleado es afiliado a un sindicato y autoriza el descuento de la cuota mensual.',
        documentos: 'Autorización escrita del empleado + tabla de cuotas del sindicato + certificación de afiliación.',
        efecto: 'Descuenta del neto. No constituye ingreso laboral. El empleador lo transfiere directamente al sindicato.',
        frecuencia: 'permanente', modo: 'flotante',
      },
      {
        tipo: 'afc', nombre: 'Ahorro AFC',
        cuando: 'El empleado realiza aportes voluntarios a una cuenta AFC (Ahorro para el Fomento de la Construcción) para vivienda.',
        documentos: 'Solicitud del empleado con número de cuenta AFC + NIT de la entidad financiera + autorización de descuento.',
        efecto: 'Descuenta del neto. Exento de retención en la fuente hasta el 30% del ingreso laboral (Ley 1607/2012 Art. 126-4).',
        frecuencia: 'permanente', modo: 'flotante',
      },
      {
        tipo: 'pension_voluntaria', nombre: 'Pensión Voluntaria',
        cuando: 'El empleado realiza aportes adicionales al fondo de pensiones obligatorio o a un fondo de pensiones voluntario.',
        documentos: 'Solicitud del empleado + datos del fondo de pensiones voluntarias + autorización de descuento.',
        efecto: 'Descuenta del neto. Exento de retención hasta el 30% del ingreso, junto con AFC (Art. 126-1 E.T.).',
        frecuencia: 'permanente', modo: 'flotante',
      },
      {
        tipo: 'cooperativa', nombre: 'Cuota Cooperativa',
        cuando: 'El empleado tiene un crédito o ahorro en una cooperativa y autoriza el descuento por nómina.',
        documentos: 'Autorización escrita del empleado + contrato de crédito o ahorro con la cooperativa.',
        efecto: 'Descuenta del neto. Sin límite legal específico; debe respetar el mínimo vital del empleado.',
        frecuencia: 'permanente', modo: 'flotante',
      },
      {
        tipo: 'fondo_empleados', nombre: 'Fondo de Empleados',
        cuando: 'El empleado tiene un crédito o ahorro en el fondo de empleados de la entidad.',
        documentos: 'Autorización escrita del empleado + liquidación del crédito o tabla de ahorro del fondo.',
        efecto: 'Descuenta del neto. Sin límite legal específico; debe respetar el mínimo vital del empleado.',
        frecuencia: 'permanente', modo: 'flotante',
      },
      {
        tipo: 'medicina_prepagada', nombre: 'Medicina Prepagada',
        cuando: 'El empleado tiene un plan de medicina prepagada y autoriza el descuento de la cuota mensual por nómina.',
        documentos: 'Contrato o certificación de afiliación a la entidad de medicina prepagada + autorización escrita del empleado.',
        efecto: 'Descuenta del neto. Puede ser deducible de renta hasta el 16% del ingreso neto (Art. 387 E.T.).',
        frecuencia: 'permanente', modo: 'flotante',
      },
      {
        tipo: 'plan_complementario', nombre: 'Plan Complementario de Salud',
        cuando: 'El empleado tiene un plan complementario (odontología, óptica, etc.) y autoriza el descuento.',
        documentos: 'Contrato del plan complementario + autorización escrita del empleado.',
        efecto: 'Descuenta del neto. Tratamiento fiscal similar a la medicina prepagada (Art. 387 E.T.).',
        frecuencia: 'permanente', modo: 'flotante',
      },
    ],
  },
  {
    id: 'deducciones-puntuales',
    titulo: 'Deducciones Puntuales',
    descripcion: 'Descuentos de un solo período, generalmente por préstamos o anticipos del empleador.',
    color: 'bg-pink-50 dark:bg-pink-950/30 border-pink-200 dark:border-pink-800',
    entradas: [
      {
        tipo: 'prestamo_empresa', nombre: 'Préstamo de la Empresa',
        cuando: 'Cuota de un préstamo otorgado directamente por el empleador al empleado.',
        documentos: 'Contrato de préstamo firmado por ambas partes + tabla de amortización con cuotas y saldos.',
        efecto: 'Descuenta del neto cada cuota. No puede reducir el pago por debajo del salario mínimo vigente.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'anticipo_nomina', nombre: 'Anticipo de Nómina',
        cuando: 'Para descontar un anticipo de sueldo entregado al empleado antes del cierre del período.',
        documentos: 'Solicitud escrita del empleado + comprobante de entrega del anticipo aprobado por talento humano.',
        efecto: 'Descuenta del neto del período. El empleado ya recibió ese dinero; se descuenta en la liquidación.',
        frecuencia: 'unica', modo: 'periodo',
      },
      {
        tipo: 'otro_descuento', nombre: 'Otro Descuento',
        cuando: 'Descuento autorizado por escrito por el empleado que no encaja en las categorías anteriores.',
        documentos: 'Autorización escrita y firmada del empleado (Art. 59 CST prohíbe descuentos sin autorización expresa).',
        efecto: 'Descuenta del neto. No puede reducir el pago por debajo del salario mínimo vigente.',
        frecuencia: 'unica', modo: 'periodo',
      },
    ],
  },
];

const FRECUENCIA_BADGE: Record<FrecuenciaGuia, { label: string; className: string; icon: React.ReactNode }> = {
  unica:     { label: 'Única',      className: 'bg-gray-100  dark:bg-gray-800    text-gray-700  dark:text-gray-300  border-gray-300  dark:border-gray-600',  icon: <Zap   className="h-3 w-3" /> },
  periodica: { label: 'Periódica',  className: 'bg-blue-100  dark:bg-blue-900/50 text-blue-700  dark:text-blue-300  border-blue-300  dark:border-blue-700',  icon: <Clock className="h-3 w-3" /> },
  permanente:{ label: 'Permanente', className: 'bg-green-100 dark:bg-green-900/50 text-green-700 dark:text-green-300 border-green-300 dark:border-green-700', icon: <Repeat className="h-3 w-3" /> },
};

const MODO_BADGE: Record<ModoRegistro, { label: string; className: string }> = {
  periodo: { label: 'Con período',          className: 'bg-indigo-100 dark:bg-indigo-900/50 text-indigo-700 dark:text-indigo-300 border-indigo-300 dark:border-indigo-700' },
  flotante:{ label: 'Flotante',             className: 'bg-violet-100 dark:bg-violet-900/50 text-violet-700 dark:text-violet-300 border-violet-300 dark:border-violet-700' },
  ambos:   { label: 'Con período o flotante', className: 'bg-teal-100  dark:bg-teal-900/50  text-teal-700   dark:text-teal-300   border-teal-300   dark:border-teal-700'   },
};

interface GuiaNovedadesProps {
  open: boolean;
  onClose: () => void;
}

export function GuiaNovedades({ open, onClose }: GuiaNovedadesProps) {
  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) onClose(); }}>
      <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="text-xl font-bold text-foreground">
            Guía de Novedades de Nómina
          </DialogTitle>
          <p className="text-sm text-muted-foreground mt-1">
            Referencia rápida sobre cuándo registrar cada tipo de novedad, su frecuencia recomendada
            y si debe asignarse a un período o registrarse como novedad flotante.
          </p>
        </DialogHeader>

        {/* Leyenda */}
        <div className="flex flex-wrap gap-3 py-3 border-y border-border">
          <span className="text-xs font-semibold text-muted-foreground self-center">Frecuencia:</span>
          {(Object.entries(FRECUENCIA_BADGE) as [FrecuenciaGuia, typeof FRECUENCIA_BADGE[FrecuenciaGuia]][]).map(([key, { label, className, icon }]) => (
            <Badge key={key} variant="outline" className={`gap-1 text-xs ${className}`}>
              {icon}{label}
            </Badge>
          ))}
          <span className="text-xs font-semibold text-muted-foreground self-center ml-2">Registro:</span>
          {(Object.entries(MODO_BADGE) as [ModoRegistro, typeof MODO_BADGE[ModoRegistro]][]).map(([key, { label, className }]) => (
            <Badge key={key} variant="outline" className={`text-xs ${className}`}>
              {label}
            </Badge>
          ))}
        </div>

        <Accordion type="multiple" className="space-y-2" defaultValue={['horas-extras', 'deducciones-flotantes']}>
          {GUIA_CATEGORIAS.map((cat) => (
            <AccordionItem
              key={cat.id}
              value={cat.id}
              className={`rounded-lg border px-4 ${cat.color}`}
            >
              <AccordionTrigger className="hover:no-underline py-3">
                <div className="text-left">
                  <div className="font-semibold text-foreground text-sm">{cat.titulo}</div>
                  <div className="text-xs text-muted-foreground font-normal mt-0.5">{cat.descripcion}</div>
                </div>
              </AccordionTrigger>
              <AccordionContent className="pb-3">
                <div className="space-y-3">
                  {cat.entradas.map((entrada) => {
                    const frec = FRECUENCIA_BADGE[entrada.frecuencia];
                    const modo = MODO_BADGE[entrada.modo];
                    return (
                      <div key={entrada.tipo} className="bg-card rounded-md border border-border p-3 space-y-2">
                        {/* Encabezado: nombre + badges */}
                        <div className="flex items-start justify-between gap-2">
                          <span className="text-sm font-semibold text-card-foreground">{entrada.nombre}</span>
                          <div className="flex gap-1 shrink-0">
                            <Badge variant="outline" className={`gap-1 text-xs ${frec.className}`}>
                              {frec.icon}{frec.label}
                            </Badge>
                            <Badge variant="outline" className={`text-xs ${modo.className}`}>
                              {modo.label}
                            </Badge>
                          </div>
                        </div>
                        {/* Cuándo registrar */}
                        <p className="text-xs text-muted-foreground leading-relaxed">{entrada.cuando}</p>
                        {/* Documentos de soporte */}
                        <div className="flex gap-1.5 items-start text-xs">
                          <FileText className="h-3.5 w-3.5 shrink-0 mt-0.5 text-blue-500 dark:text-blue-400" />
                          <span className="text-muted-foreground">
                            <span className="font-medium text-foreground">Soportes: </span>
                            {entrada.documentos}
                          </span>
                        </div>
                        {/* Efecto en colilla */}
                        <div className="flex gap-1.5 items-start text-xs">
                          <ArrowRight className="h-3.5 w-3.5 shrink-0 mt-0.5 text-emerald-500 dark:text-emerald-400" />
                          <span className="text-muted-foreground">
                            <span className="font-medium text-foreground">Efecto: </span>
                            {entrada.efecto}
                          </span>
                        </div>
                        {/* Nota especial */}
                        {entrada.nota && (
                          <div className="flex gap-1.5 items-start text-xs text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 rounded px-2 py-1.5 border border-amber-200 dark:border-amber-800">
                            <Info className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                            <span>{entrada.nota}</span>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>

        <div className="pt-2 text-center">
          <p className="text-xs text-muted-foreground">
            Las novedades flotantes se registran sin período asignado — el motor de cálculo las
            aplica automáticamente a cada período que se solape con sus fechas de vigencia.
          </p>
        </div>
      </DialogContent>
    </Dialog>
  );
}

