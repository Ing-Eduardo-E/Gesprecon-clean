import React, { useState } from 'react';
import * as z from 'zod';
import { Calculator, ChevronDown, ChevronRight, Info } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import type { SimulacionPrestacionesResponse, DesglosePrestacion } from '../types';

// ── Schemas ──────────────────────────────────────────────────────────────────

const baseSchema = z.object({
  empleado_id: z.number().min(1, 'Seleccione un empleado'),
  tipo_liquidacion: z.enum(['por_periodo_activo', 'definitiva']),
  incluir_prima_vacaciones: z.boolean().default(true),
  incluir_bonificacion_servicios: z.boolean().default(true),
  incluir_bonificacion_recreacion: z.boolean().default(true),
  incluir_vacaciones: z.boolean().default(true),
  indemnizar_vacaciones: z.boolean().default(false),
  incluir_prima_servicios: z.boolean().default(true),
  incluir_prima_navidad: z.boolean().default(true),
  incluir_cesantias: z.boolean().default(true),
  incluir_intereses_cesantias: z.boolean().default(true),
  observaciones: z.string().optional(),
});

export const liquidacionSchema = z
  .discriminatedUnion('tipo_liquidacion', [
    baseSchema.extend({
      tipo_liquidacion: z.literal('por_periodo_activo'),
      fecha_corte: z.string().min(1, 'La fecha de corte es requerida'),
      fecha_retiro: z.string().optional(),
      motivo_retiro: z.string().optional(),
    }),
    baseSchema.extend({
      tipo_liquidacion: z.literal('definitiva'),
      fecha_retiro: z.string().min(1, 'La fecha de retiro es requerida'),
      motivo_retiro: z.string().min(1, 'Seleccione el motivo de retiro'),
      fecha_corte: z.string().optional(),
    }),
  ]);

export type LiquidacionFormData = z.infer<typeof liquidacionSchema>;

// ── Constantes ───────────────────────────────────────────────────────────────
export const MOTIVOS_RETIRO = [
  { value: 'RENUNCIA', label: 'Renuncia Voluntaria' },
  { value: 'DESPIDO_JUSTA_CAUSA', label: 'Despido con Justa Causa' },
  { value: 'DESPIDO_SIN_JUSTA_CAUSA', label: 'Despido sin Justa Causa' },
  { value: 'TERMINACION_CONTRATO', label: 'Terminación de Contrato' },
  { value: 'PENSION', label: 'Pensión' },
  { value: 'MUERTE', label: 'Muerte' },
];

// ── SimulacionResultado ──────────────────────────────────────────────────────
interface SimulacionResultadoProps {
  simulacion: SimulacionPrestacionesResponse;
  formatCurrency: (v: number) => string;
  formatDate: (d: string) => string;
}

// ── Metadatos por prestación ─────────────────────────────────────────────────

type PrestacionKey =
  | 'prima_vacaciones' | 'bonificacion_servicios' | 'bonificacion_recreacion'
  | 'vacaciones' | 'prima_servicios' | 'prima_navidad' | 'cesantias' | 'intereses_cesantias'

const LINEAS_PRESTACIONES: { key: PrestacionKey; label: string }[] = [
  { key: 'prima_vacaciones',       label: 'Prima de Vacaciones' },
  { key: 'bonificacion_servicios', label: 'Bonificación por Servicios' },
  { key: 'bonificacion_recreacion',label: 'Bonificación de Recreación' },
  { key: 'vacaciones',             label: 'Vacaciones' },
  { key: 'prima_servicios',        label: 'Prima de Servicios (proporcional)' },
  { key: 'prima_navidad',          label: 'Prima de Navidad (proporcional)' },
  { key: 'cesantias',              label: 'Cesantías' },
  { key: 'intereses_cesantias',    label: 'Intereses de Cesantías' },
]

const NOMBRES_COMPONENTES: Record<string, string> = {
  salario_base:                'Asignación básica',
  auxilio_transporte:          'Auxilio de transporte',
  otros_factores_salariales:   'Gastos de representación / otros',
  otros_factores:              'Gastos de representación / otros',
  doceava_bonificacion:        'Doceava de bonificación (1/12)',
  doceava_prima_servicios:     'Doceava de prima servicios (1/12)',
  doceava_prima_vacaciones:    'Doceava de prima vacaciones (1/12)',
  doceava_prima_navidad:       'Doceava de prima navidad (1/12)',
  cesantias_base:              'Cesantías base',
}

// ── Componente de desglose por prestación ────────────────────────────────────

interface FilaDesgloseProp {
  label: string
  valor: number
  desglose: DesglosePrestacion
  formatCurrency: (v: number) => string
}

const FilaDesglose: React.FC<FilaDesgloseProp> = ({ label, valor, desglose, formatCurrency }) => {
  const [abierto, setAbierto] = useState(false)

  const componentesEntries = desglose.componentes
    ? Object.entries(desglose.componentes).filter(([, v]) => v > 0)
    : []

  return (
    <div className="rounded-lg border border-gray-700/50 overflow-hidden">
      {/* Cabecera clickeable */}
      <button
        type="button"
        onClick={() => setAbierto(o => !o)}
        className="w-full flex items-center justify-between px-4 py-3 hover:bg-white/5 transition-colors text-left"
      >
        <div className="flex items-center gap-2">
          {abierto
            ? <ChevronDown className="h-4 w-4 text-primary flex-shrink-0" />
            : <ChevronRight className="h-4 w-4 text-gray-400 flex-shrink-0" />
          }
          <span className="text-sm font-medium">{label}</span>
          <span className="text-xs text-gray-500 hidden sm:inline">— {desglose.norma}</span>
        </div>
        <span className="font-semibold text-primary">{formatCurrency(valor)}</span>
      </button>

      {/* Desglose expandido */}
      {abierto && (
        <div className="border-t border-gray-700/40 bg-black/20 px-4 py-3 space-y-3 text-sm">

          {/* Componentes de la base */}
          {componentesEntries.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
                Base de cálculo
              </p>
              <div className="space-y-1">
                {componentesEntries.map(([k, v]) => (
                  <div key={k} className="flex justify-between text-gray-300">
                    <span>{NOMBRES_COMPONENTES[k] ?? k}</span>
                    <span className="font-mono">{formatCurrency(v)}</span>
                  </div>
                ))}
                {desglose.base_calculo != null && (
                  <div className="flex justify-between font-semibold border-t border-gray-600/50 pt-1 mt-1">
                    <span>Total base</span>
                    <span className="font-mono text-primary">{formatCurrency(desglose.base_calculo)}</span>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Parámetros del cálculo */}
          <div>
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
              Parámetros
            </p>
            <div className="space-y-1 text-gray-300">
              {desglose.dias != null && (
                <div className="flex justify-between">
                  <span>Días del período</span>
                  <span className="font-mono">{desglose.dias} días</span>
                </div>
              )}
              {desglose.tipo_liquidacion && (
                <div className="flex justify-between">
                  <span>Modalidad</span>
                  <span className="font-mono text-right text-xs">{desglose.tipo_liquidacion}</span>
                </div>
              )}
              {desglose.dias_por_anio != null && (
                <div className="flex justify-between">
                  <span>Factor días/año</span>
                  <span className="font-mono">{desglose.dias_por_anio} días</span>
                </div>
              )}
              {desglose.dias_trabajados != null && (
                <div className="flex justify-between">
                  <span>Días trabajados</span>
                  <span className="font-mono">{desglose.dias_trabajados} días</span>
                </div>
              )}
              {desglose.dias_proporcionales != null && (
                <div className="flex justify-between">
                  <span>Días de vacaciones proporcionales</span>
                  <span className="font-mono">{desglose.dias_proporcionales} días</span>
                </div>
              )}
              {desglose.porcentaje != null && (
                <div className="flex justify-between">
                  <span>
                    Porcentaje aplicable
                    {desglose.nivel_salarial === 'alto'
                      ? ' (base superior al umbral → 35%)'
                      : ' (base igual o inferior al umbral → 50%)'}
                  </span>
                  <span className="font-mono">{desglose.porcentaje}%</span>
                </div>
              )}
              {desglose.umbral != null && desglose.umbral > 0 && (
                <div className="flex justify-between text-gray-400">
                  <span>Umbral Dto. 620/2025</span>
                  <span className="font-mono">{formatCurrency(desglose.umbral)}</span>
                </div>
              )}
              {desglose.tasa_anual && (
                <div className="flex justify-between">
                  <span>Tasa de interés anual</span>
                  <span className="font-mono">{desglose.tasa_anual}</span>
                </div>
              )}
              {desglose.cesantias_base != null && (
                <div className="flex justify-between">
                  <span>Cesantías base</span>
                  <span className="font-mono">{formatCurrency(desglose.cesantias_base)}</span>
                </div>
              )}
            </div>
          </div>

          {/* Fórmula */}
          <div className="rounded bg-black/30 px-3 py-2 flex items-start gap-2">
            <Info className="h-3.5 w-3.5 text-primary mt-0.5 flex-shrink-0" />
            <div>
              <span className="text-xs text-gray-400">Fórmula ({desglose.norma}):</span>
              <p className="font-mono text-xs text-primary mt-0.5">{desglose.formula}</p>
            </div>
          </div>

          {/* Resultado */}
          <div className="flex justify-between font-bold border-t border-gray-600/50 pt-2">
            <span>Valor calculado</span>
            <span className="text-primary">{formatCurrency(valor)}</span>
          </div>
        </div>
      )}
    </div>
  )
}

// ── SimulacionResultado ───────────────────────────────────────────────────────

export const SimulacionResultado: React.FC<SimulacionResultadoProps> = ({
  simulacion,
  formatCurrency,
  formatDate,
}) => (
  <Card className="border-2 border-primary">
    <CardHeader>
      <CardTitle className="flex items-center gap-2">
        <Calculator className="h-5 w-5" />
        Resultado de la Simulación
      </CardTitle>
      <p className="text-xs text-gray-400 mt-1">
        Haz clic en cada prestación para ver el desglose del cálculo según la normativa colombiana.
      </p>
    </CardHeader>
    <CardContent className="space-y-2">
      {LINEAS_PRESTACIONES.map(({ key, label }) => {
        const valor = simulacion[key] as number
        if (!valor || valor <= 0) return null
        const desglose = simulacion.desglose?.[key]
        return desglose ? (
          <FilaDesglose
            key={key}
            label={label}
            valor={valor}
            desglose={desglose}
            formatCurrency={formatCurrency}
          />
        ) : (
          <div key={key} className="flex justify-between px-4 py-2 rounded border border-gray-700/30">
            <span className="text-gray-300 text-sm">{label}</span>
            <span className="font-semibold text-primary text-sm">{formatCurrency(valor)}</span>
          </div>
        )
      })}

      {simulacion.deducciones > 0 && (
        <div className="flex justify-between text-red-400 border-t border-gray-700 pt-3 mt-2 px-1">
          <span className="text-sm">Deducciones (retención en fuente):</span>
          <span className="font-semibold text-sm">- {formatCurrency(simulacion.deducciones)}</span>
        </div>
      )}

      <div className="pt-3 border-t border-gray-700 flex justify-between px-1">
        <span className="font-bold text-lg">Neto a pagar:</span>
        <span className="font-bold text-2xl text-primary">
          {formatCurrency(simulacion.total_neto)}
        </span>
      </div>

      <div className="text-xs text-gray-500 space-y-0.5 pt-2 px-1">
        <p>Período: {formatDate(simulacion.fecha_inicio)} — {formatDate(simulacion.fecha_fin)}</p>
        <p>Salario base: {formatCurrency(simulacion.salario_base)}</p>
      </div>
    </CardContent>
  </Card>
);
