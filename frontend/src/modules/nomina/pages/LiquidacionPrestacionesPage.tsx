import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { FechaHabilPicker } from '@/modules/configuracion';
import {
  liquidacionSchema,
  LiquidacionFormData,
  MOTIVOS_RETIRO,
  SimulacionResultado,
} from './LiquidacionHelpers';
import { Calculator, X as XIcon } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Textarea } from '@/components/ui/textarea';
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Label } from '@/components/ui/label';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { EmpleadoSelector } from '../components/EmpleadoSelector';
import { useSimularLiquidacion, useCrearLiquidacion } from '../hooks/usePrestaciones';
import type { SimulacionPrestacionesResponse, LiquidacionIndividualCreateData } from '../types';
import { formatISODate } from '@/utils/dateUtils';

// ─────────────────────────────────────────────────────────────────────────────
// Opciones de checkboxes por tipo de liquidación
// ─────────────────────────────────────────────────────────────────────────────

const OPCIONES_PERIODO_ACTIVO = [
  { name: 'incluir_prima_vacaciones' as const, label: 'Prima de Vacaciones' },
  { name: 'incluir_bonificacion_servicios' as const, label: 'Bonificación por Servicios' },
  { name: 'incluir_bonificacion_recreacion' as const, label: 'Bonificación de Recreación' },
  { name: 'incluir_vacaciones' as const, label: 'Vacaciones' },
];

const OPCIONES_DEFINITIVA = [
  ...OPCIONES_PERIODO_ACTIVO,
  { name: 'incluir_prima_servicios' as const, label: 'Prima de Servicios (proporcional)' },
  { name: 'incluir_prima_navidad' as const, label: 'Prima de Navidad (proporcional)' },
  { name: 'incluir_cesantias' as const, label: 'Cesantías' },
  { name: 'incluir_intereses_cesantias' as const, label: 'Intereses de Cesantías' },
];

// ─────────────────────────────────────────────────────────────────────────────
// Utilidades
// ─────────────────────────────────────────────────────────────────────────────

const formatCurrency = (value: number) =>
  new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
  }).format(value || 0);

const formatDate = (date: string) =>
  formatISODate(date, {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });

// ─────────────────────────────────────────────────────────────────────────────
// Página principal
// ─────────────────────────────────────────────────────────────────────────────

const LiquidacionPrestacionesPage: React.FC = () => {
  const navigate = useNavigate();
  const [simulacion, setSimulacion] = useState<SimulacionPrestacionesResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const simularMutation = useSimularLiquidacion();
  const crearMutation = useCrearLiquidacion();

  const form = useForm<LiquidacionFormData>({
    resolver: zodResolver(liquidacionSchema),
    defaultValues: {
      tipo_liquidacion: 'por_periodo_activo',
      incluir_prima_vacaciones: true,
      incluir_bonificacion_servicios: true,
      incluir_bonificacion_recreacion: true,
      incluir_vacaciones: true,
      indemnizar_vacaciones: false,
      incluir_prima_servicios: true,
      incluir_prima_navidad: true,
      incluir_cesantias: true,
      incluir_intereses_cesantias: true,
    },
  });

  const tipoLiquidacion = form.watch('tipo_liquidacion');
  const empleadoId = form.watch('empleado_id');
  const fechaCorte = form.watch('fecha_corte');
  const fechaRetiro = form.watch('fecha_retiro');

  // Auto-simular cuando cambian campos clave
  const autoSimular = useCallback(() => {
    const data = form.getValues();
    const fechaOk = tipoLiquidacion === 'por_periodo_activo'
      ? !!data.fecha_corte
      : !!data.fecha_retiro;

    if (!data.empleado_id || !fechaOk) return;

    const payload: LiquidacionIndividualCreateData = {
      empleado_id: data.empleado_id,
      tipo_liquidacion: data.tipo_liquidacion,
      fecha_corte: data.fecha_corte,
      fecha_retiro: data.fecha_retiro,
      motivo_retiro: data.motivo_retiro,
      incluir_prima_vacaciones: data.incluir_prima_vacaciones,
      incluir_bonificacion_servicios: data.incluir_bonificacion_servicios,
      incluir_bonificacion_recreacion: data.incluir_bonificacion_recreacion,
      incluir_vacaciones: data.incluir_vacaciones,
      indemnizar_vacaciones: data.indemnizar_vacaciones,
      incluir_prima_servicios: data.incluir_prima_servicios,
      incluir_prima_navidad: data.incluir_prima_navidad,
      incluir_cesantias: data.incluir_cesantias,
      incluir_intereses_cesantias: data.incluir_intereses_cesantias,
      observaciones: data.observaciones,
    };

    simularMutation.mutate(payload, {
      onSuccess: (result) => {
        setSimulacion(result);
        setErrorMsg(null);
      },
      onError: (err: Error) => {
        setErrorMsg(err.message || 'Error al simular la liquidación');
      },
    });
  }, [form, tipoLiquidacion, simularMutation]);

  // Simular automáticamente cuando cambia empleado o fecha
  useEffect(() => {
    const timer = setTimeout(autoSimular, 500);
    return () => clearTimeout(timer);
  }, [empleadoId, fechaCorte, fechaRetiro]);

  const handleConfirmar = () => {
    const data = form.getValues();
    const payload: LiquidacionIndividualCreateData = {
      empleado_id: data.empleado_id,
      tipo_liquidacion: data.tipo_liquidacion,
      fecha_corte: data.fecha_corte,
      fecha_retiro: data.fecha_retiro,
      motivo_retiro: data.motivo_retiro,
      incluir_prima_vacaciones: data.incluir_prima_vacaciones,
      incluir_bonificacion_servicios: data.incluir_bonificacion_servicios,
      incluir_bonificacion_recreacion: data.incluir_bonificacion_recreacion,
      incluir_vacaciones: data.incluir_vacaciones,
      indemnizar_vacaciones: data.indemnizar_vacaciones,
      incluir_prima_servicios: data.incluir_prima_servicios,
      incluir_prima_navidad: data.incluir_prima_navidad,
      incluir_cesantias: data.incluir_cesantias,
      incluir_intereses_cesantias: data.incluir_intereses_cesantias,
      observaciones: data.observaciones,
    };

    crearMutation.mutate(payload, {
      onSuccess: () => {
        navigate('/dashboard/nomina/prestaciones');
      },
      onError: (err: Error) => {
        setErrorMsg(err.message || 'Error al crear la liquidación');
      },
    });
  };

  const opcionesCheckbox =
    tipoLiquidacion === 'definitiva' ? OPCIONES_DEFINITIVA : OPCIONES_PERIODO_ACTIVO;

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-primary">Nueva Liquidación de Prestaciones</h1>
          <p className="text-gray-600 mt-1 text-sm">
            Liquide prestaciones individuales por período o por retiro definitivo
          </p>
        </div>
        <Button variant="outline" onClick={() => navigate('/dashboard/nomina/prestaciones')}>
          <XIcon className="h-4 w-4 mr-2" />
          Cancelar
        </Button>
      </div>

      {errorMsg && (
        <Alert variant="destructive">
          <AlertDescription>{errorMsg}</AlertDescription>
        </Alert>
      )}

      <Form {...form}>
        <form className="space-y-6">
          {/* ── Sección 1: Tipo y empleado ──────────────────────────────── */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">1. Tipo de liquidación y empleado</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {/* Tipo */}
              <FormField
                control={form.control}
                name="tipo_liquidacion"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Tipo de liquidación *</FormLabel>
                    <FormControl>
                      <RadioGroup
                        value={field.value}
                        onValueChange={(v) => {
                          field.onChange(v);
                          setSimulacion(null);
                        }}
                        className="flex gap-6"
                      >
                        <div className="flex items-center gap-2">
                          <RadioGroupItem value="por_periodo_activo" id="tipo-periodo" />
                          <Label htmlFor="tipo-periodo">Por Período Activo</Label>
                        </div>
                        <div className="flex items-center gap-2">
                          <RadioGroupItem value="definitiva" id="tipo-definitiva" />
                          <Label htmlFor="tipo-definitiva">Liquidación Definitiva (Retiro)</Label>
                        </div>
                      </RadioGroup>
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              {/* Empleado */}
              <FormField
                control={form.control}
                name="empleado_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Empleado *</FormLabel>
                    <FormControl>
                      <EmpleadoSelector
                        value={field.value}
                        onChange={(empleado) => field.onChange(empleado ? empleado.id : undefined)}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              {/* Fecha según tipo */}
              {tipoLiquidacion === 'por_periodo_activo' && (
                <FormField
                  control={form.control}
                  name="fecha_corte"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Fecha de corte del período *</FormLabel>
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

              {tipoLiquidacion === 'definitiva' && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <FormField
                    control={form.control}
                    name="fecha_retiro"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Fecha de retiro *</FormLabel>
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
                  <FormField
                    control={form.control}
                    name="motivo_retiro"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Motivo de retiro *</FormLabel>
                        <Select onValueChange={field.onChange} value={field.value || ''}>
                          <FormControl>
                            <SelectTrigger>
                              <SelectValue placeholder="Seleccione el motivo" />
                            </SelectTrigger>
                          </FormControl>
                          <SelectContent>
                            {MOTIVOS_RETIRO.map((m) => (
                              <SelectItem key={m.value} value={m.value}>
                                {m.label}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>
              )}
            </CardContent>
          </Card>

          {/* ── Sección 2: Prestaciones a incluir ──────────────────────── */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">2. Prestaciones a incluir</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {opcionesCheckbox.map(({ name, label }) => (
                <FormField
                  key={name}
                  control={form.control}
                  name={name}
                  render={({ field }) => (
                    <FormItem className="flex items-center gap-3">
                      <FormControl>
                        <input
                          type="checkbox"
                          id={name}
                          aria-label={label}
                          checked={!!field.value}
                          onChange={(e) => {
                            field.onChange(e.target.checked);
                            setTimeout(autoSimular, 300);
                          }}
                          className="h-4 w-4 rounded border-gray-300"
                        />
                      </FormControl>
                      <FormLabel htmlFor={name} className="!mt-0 font-normal cursor-pointer">
                        {label}
                        {simularMutation.isPending && (
                          <span className="ml-2 text-xs text-gray-400">calculando...</span>
                        )}
                        {simulacion && !simularMutation.isPending && (() => {
                          const key = name.replace('incluir_', '') as keyof SimulacionPrestacionesResponse;
                          const val = simulacion[key] as number;
                          return val > 0 ? (
                            <span className="ml-2 text-primary font-semibold">
                              {formatCurrency(val)}
                            </span>
                          ) : null;
                        })()}
                      </FormLabel>
                    </FormItem>
                  )}
                />
              ))}

              {/* Tratamiento de vacaciones */}
              <FormField
                control={form.control}
                name="indemnizar_vacaciones"
                render={({ field }) => (
                  <FormItem className="ml-7 mt-2">
                    <FormLabel className="text-sm font-medium">Tratamiento de vacaciones:</FormLabel>
                    <FormControl>
                      <RadioGroup
                        value={field.value ? 'indemnizar' : 'disfrutar'}
                        onValueChange={(v) => { field.onChange(v === 'indemnizar'); setTimeout(autoSimular, 300); }}
                        className="flex gap-4 mt-1"
                      >
                        <div className="flex items-center gap-2">
                          <RadioGroupItem value="disfrutar" id="vac-disfrutar" />
                          <Label htmlFor="vac-disfrutar" className="font-normal">Días disfrutados</Label>
                        </div>
                        <div className="flex items-center gap-2">
                          <RadioGroupItem value="indemnizar" id="vac-indemnizar" />
                          <Label htmlFor="vac-indemnizar" className="font-normal">Indemnización en dinero</Label>
                        </div>
                      </RadioGroup>
                    </FormControl>
                  </FormItem>
                )}
              />
            </CardContent>
          </Card>

          {/* ── Sección 3: Resumen y confirmación ──────────────────────── */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">3. Resumen y confirmación</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {simulacion ? (
                <SimulacionResultado
                  simulacion={simulacion}
                  formatCurrency={formatCurrency}
                  formatDate={formatDate}
                />
              ) : (
                <p className="text-sm text-gray-500 text-center py-4">
                  Complete el empleado y la fecha para ver los valores calculados.
                </p>
              )}

              <FormField
                control={form.control}
                name="observaciones"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Observaciones</FormLabel>
                    <FormControl>
                      <Textarea
                        placeholder="Observaciones adicionales sobre la liquidación..."
                        rows={3}
                        {...field}
                        value={field.value || ''}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className="flex justify-end gap-3">
                <Button
                  type="button"
                  variant="outline"
                  onClick={autoSimular}
                  disabled={simularMutation.isPending}
                >
                  <Calculator className="h-4 w-4 mr-2" />
                  {simularMutation.isPending ? 'Calculando...' : 'Simular'}
                </Button>
                <Button
                  type="button"
                  onClick={handleConfirmar}
                  disabled={!simulacion || crearMutation.isPending}
                  className="bg-primary text-white hover:bg-primary/90"
                >
                  {crearMutation.isPending ? 'Procesando...' : 'Confirmar Liquidación →'}
                </Button>
              </div>
            </CardContent>
          </Card>
        </form>
      </Form>
    </div>
  );
};

export default LiquidacionPrestacionesPage;
